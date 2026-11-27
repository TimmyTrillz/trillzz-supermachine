"""Screen one frozen GBP/USD triangle rule before any stressed result is computed."""

from collections import Counter
from datetime import datetime, time
from pathlib import Path
from zoneinfo import ZoneInfo
import json

import numpy as np

from fx_development_clock_coverage import dates
from gbpusd_dollar_confirmation_preflight import BLOCKS, HERE, MAP, PROFILE, digest, feed, save_receipt, utc
from gbpusd_dollar_confirmation_replay import PLANNED, STOP, STRESS_EXIT, D, Order, StellarLiteRisk, simulate
from gbpusd_sofr_dispersion_replay import profile
from phase1_target_gate import evaluate_target, run_screened_research


SPEC = HERE / 'gbpusd-triangle-dislocation-v1-spec.txt'
RESULT = HERE / 'gbpusd-triangle-dislocation-v1-result.json'
SPEC_HASH = 'c927b2f4f8c47d27c8d5b72f6b887a427242a661fc4d0f189b2a094367f2604d'
NY = ZoneInfo('America/New_York')
PAIRS = ('GBPUSD', 'GBPJPY', 'USDJPY')
DELAY = 1000
STOP_DISTANCE = 600_000


def first_signal(tapes, day):
    start = int(datetime.combine(day, time(9, 30), NY).timestamp()) * 1000
    clocks = np.arange(start, start + 1_800_000, 1000, dtype=np.int64)
    indices = [np.searchsorted(tape.t, clocks, side='left') - 1 for tape in tapes]
    times = np.stack([tape.t[np.maximum(0, i)] for tape, i in zip(tapes, indices)])
    valid = (np.min(indices, axis=0) >= 0) & (np.max(clocks - times, axis=0) <= 1000)
    valid &= np.ptp(times, axis=0) <= 500
    bid, ask = [np.stack([getattr(tape, name)[np.maximum(0, i)].astype(np.int64)
                          for tape, i in zip(tapes, indices)]) for name in ('bid', 'ask')]
    buy = (ask[0] + 20) * ask[2] <= bid[1] * 1_000_000
    sell = (bid[0] - 20) * bid[2] >= ask[1] * 1_000_000
    side = np.where(valid, buy.astype(np.int8) - sell.astype(np.int8), 0)
    events = np.flatnonzero((side[1:] != 0) & (side[1:] == side[:-1]))
    if not len(events):
        return None, int(valid.sum())
    j = int(events[0]) + 1
    event = {'candidate': int(side[j]), 'benchmark': -int(side[j]),
             'decision_utc': utc(clocks[j]), 'trigger_clock_ms': int(clocks[j]),
             'trigger_quotes_utc': {pair: utc(times[i, j]) for i, pair in enumerate(PAIRS)}}
    return event, int(valid.sum())


def book_midpoint(tape, event, rules):
    side = event['candidate']
    start = event['trigger_clock_ms']
    end = start + STOP_DISTANCE
    a, b = map(int, np.searchsorted(tape.t, (start + DELAY, end + DELAY)))
    if b <= a or b == len(tape.t) or tape.t[a] > start + 5000 or tape.t[b] > end + 5000:
        return 'missing_endpoint', None, None
    if np.diff(tape.t[a:b + 1]).max() > 120_000:
        return 'quote_gap', None, None

    last = int(np.searchsorted(tape.t, start, side='left')) - 1
    policy = StellarLiteRisk(rules, 'phase1')
    policy.observe(utc(start), policy.initial)
    planned = D(PLANNED) / 10
    submission = policy.pre_order(Order(D(int(tape.ask[last]) + STRESS_EXIT) / 10, planned, True))
    if submission['decision'] != 'ALLOW':
        return 'preorder_rejection', None, None
    entry = int(tape.ask[a] if side == 1 else tape.bid[a]) + side * STRESS_EXIT
    policy.observe(utc(tape.t[a]), policy.initial)
    fill = policy.pre_order(Order(D(entry) / 10, planned, True, requested_lots=D(submission['lots'])))
    if fill['decision'] != 'ALLOW':
        return 'fill_sizing_rejection', None, None

    stop = entry - side * STOP
    liquidation = tape.bid if side == 1 else tape.ask
    touches = np.flatnonzero(((liquidation[a:b + 1] - stop) * side <= 0) & (tape.t[a:b + 1] < end))
    exit_at = int(np.searchsorted(tape.t, tape.t[a + touches[0]] + DELAY)) if len(touches) else b
    if exit_at > b:
        raise ValueError('Stop execution exceeded its fixed liquidation window')
    move_twice = int(tape.bid[exit_at]) + int(tape.ask[exit_at]) - int(tape.bid[a]) - int(tape.ask[a])
    pnl = D(side * move_twice) * D(fill['lots']) / 20
    event.update(fill_utc=utc(tape.t[a]), exit_utc=utc(tape.t[exit_at]), lots=fill['lots'],
                 exit_reason='protective_stop' if len(touches) else 'time', midpoint_pnl_usd=str(pnl))
    fills = {'entry': start, 'end': end, 'previous_ask': int(tape.ask[last]), 'indexes': {'stress': (0, b - a)}}
    fills.update({key: getattr(tape, key)[a:b + 1].copy() for key in ('t', 'bid', 'ask')})
    return 'booked', pnl, fills


def prepare(rules):
    archives = {src['name']: src['sha256'] for src in json.loads(MAP.read_text())['sources']}
    rows, windows, provenance = [], {}, []
    for month in range(1, 11):
        tapes = []
        for pair in PAIRS:
            tape, record = feed.load_month(pair, 2026, month)
            if record['sha256'] != archives[record['archive']]:
                raise ValueError('Development quote archive differs from the frozen coverage map')
            tapes.append(tape)
            provenance.append(record)
        for day in dates(2026, month, month):
            event, valid_clocks = first_signal(tapes, day)
            row = {'date': str(day), 'synchronized_clocks': valid_clocks, 'status': 'no_signal'}
            if event is not None:
                row.update(event)
                status, pnl, market = book_midpoint(tapes[0], row, rules)
                row['status'] = status
                if market is not None:
                    windows[str(day)] = market
            rows.append(row)
        print(f'Midpoint preparation 2026-{month:02}', flush=True)
    return rows, windows, provenance


def score_stress(block_rows, windows, rules):
    reports, stress_blocks = {}, {}
    for block, day_rows in block_rows.items():
        booked = [row for row in day_rows if row['status'] == 'booked']
        a, b = (simulate(booked, windows, arm, 'stress', rules) for arm in ('candidate', 'benchmark'))
        by_date_a, by_date_b = ({trade['date']: trade['net_usd'] for trade in outcome['trades']} for outcome in (a, b))
        shared = by_date_a.keys() & by_date_b.keys()
        paired = [round(by_date_a[day] - by_date_b[day], 3) for day in shared]
        top = sorted((x for x in paired if x > 0), reverse=True)[:3]
        reports[block] = {'candidate': a, 'benchmark': b, 'matched_trades': len(shared),
                          'paired_uplift_usd': round(sum(paired), 3),
                          'paired_uplift_ex_best_three_usd': round(sum(paired) - sum(top), 3)}
        stress_blocks[block] = (len(day_rows), by_date_a.values())
    return {'periods': reports, 'target_gate': evaluate_target(stress_blocks)}


def run():
    if RESULT.exists():
        raise FileExistsError('This frozen signal already has an outcome')
    if digest(SPEC) != SPEC_HASH:
        raise ValueError('Frozen specification changed')
    rules = profile()
    rows, windows, provenance = prepare(rules)
    block_rows = {block: [row for row in rows if first <= int(row['date'][5:7]) <= last]
                  for block, (first, last) in BLOCKS.items()}
    blocks = {block: (len(items), [row['midpoint_pnl_usd'] for row in items if row['status'] == 'booked'])
              for block, items in block_rows.items()}
    outcome = run_screened_research(blocks, lambda: score_stress(block_rows, windows, rules))
    outcome.update(spec_sha256=SPEC_HASH, profile_sha256=digest(PROFILE), archive_provenance=provenance,
                   holdout_opened=False, live_trading=False, days=rows,
                   coverage={block: dict(Counter(row['status'] for row in items)) for block, items in block_rows.items()})
    save_receipt(RESULT, outcome)
    print(json.dumps({k: outcome[k] for k in ('decision', 'coverage', 'midpoint_gate')}), flush=True)


if __name__ == '__main__':
    run()
