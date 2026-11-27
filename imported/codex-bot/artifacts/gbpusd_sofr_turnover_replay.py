"""Count booked repo-turnover opportunities before scoring any holding returns."""

import argparse
from bisect import bisect_left
from collections import Counter
from datetime import date, datetime, time
from decimal import Decimal as D
from fractions import Fraction
import json
from statistics import median

import numpy as np

from fx_development_clock_coverage import dates
from gbpusd_dollar_confirmation_preflight import BLOCKS, HERE, MAP, PROFILE, digest, feed, save_receipt, utc
from gbpusd_dollar_confirmation_replay import PLANNED, STOP, STRESS_EXIT, Order, StellarLiteRisk
from gbpusd_sofr_dispersion_replay import (
    NY, SOURCE, SOURCE_HASH, UTC, executable_window, profile,
)
from gbpusd_triangle_dislocation_replay import score_stress
from phase1_target_gate import run_screened_research


STEM = 'gbpusd-sofr-turnover-v1'
SPEC = HERE / f'{STEM}-spec.txt'
PREFLIGHT = HERE / f'{STEM}-preflight.json'
RESULT = HERE / f'{STEM}-result.json'
SPEC_HASH = '344c3dc84ec5db095ca3c5047f17ec6ef9273cd3365b081e6347ad77f273ec24'


def load_volume():
    rows = sorted(json.loads(SOURCE.read_text(), parse_float=D)['refRates'], key=lambda r: r['effectiveDate'])
    days = [date.fromisoformat(row['effectiveDate']) for row in rows]
    if len(set(days)) != len(days) or (days[0], days[-1]) != (date(2025, 12, 1), date(2026, 10, 30)):
        raise ValueError('Unexpected effective-date coverage')
    values = []
    for row, day, next_day in zip(rows, days, days[1:]):
        if row['type'] != 'SOFR':
            raise ValueError('Unexpected source series')
        value = row['volumeInBillions']
        usable = not row['revisionIndicator'] and value is not None and value > 0
        values.append((day, datetime.combine(next_day, time(15), NY), D(value) if usable else None))
    return values


def classify(day, previous_day, observations, availability):
    decision = datetime.combine(day, time(9, 30), NY)
    prior_decision = datetime.combine(previous_day, time(9, 30), NY)
    i = bisect_left(availability, decision) - 1
    if i < 0:
        return {'status': 'missing_volume_history'}
    effective, available, volume = observations[i]
    if available <= prior_decision or (day - effective).days > 5:
        return {'status': 'no_fresh_observation'}
    if volume is None:
        return {'status': 'invalid_or_flagged_volume'}
    lookback = [(d, value) for d, _, value in observations[:i]
                if d.weekday() == effective.weekday() and value is not None][-8:]
    if len(lookback) < 8:
        return {'status': 'incomplete_same_weekday_lookback'}
    reference = median(value for _, value in lookback)
    side = -1 if volume * 100 <= reference * 97 else 1 if volume * 100 >= reference * 103 else 0
    return {'status': 'signal' if side else 'within_volume_band', 'effective_date': effective.isoformat(),
            'available_by_utc': available.astimezone(UTC).isoformat(), 'volume_bn': str(volume),
            'reference_volume_bn': str(reference), 'reference_effective_dates': [str(d) for d, _ in lookback],
            'candidate': side}


def opening_balance_booking(row, window, rules):
    policy = StellarLiteRisk(rules, 'phase1')
    planned = D(PLANNED) / 10
    policy.observe(utc(window['entry']), policy.initial)
    submitted = policy.pre_order(Order(D(window['previous_ask'] + STRESS_EXIT) / 10, planned, True))
    if submitted['decision'] != 'ALLOW':
        return dict(row, status='preorder_rejected')
    a, _ = window['indexes']['stress']
    side = row['candidate']
    entry = int(window['ask'][a] if side == 1 else window['bid'][a]) + side * STRESS_EXIT
    policy.observe(utc(window['t'][a]), policy.initial)
    filled = policy.pre_order(Order(D(entry) / 10, planned, True, requested_lots=D(submitted['lots'])))
    if filled['decision'] != 'ALLOW':
        return dict(row, status='fill_sizing_rejected')
    return dict(row, status='booked', lots=filled['lots'], modeled_entry_micro=entry)


def prepare(rules):
    observations = load_volume()
    availability = [row[1] for row in observations]
    expected = {x['name']: x['sha256'] for x in json.loads(MAP.read_text())['sources']}
    rows, windows, provenance = [], {}, []
    previous = date(2025, 12, 31)
    for month in range(1, 11):
        tape, record = feed.load_month('GBPUSD', 2026, month)
        if record['sha256'] != expected[record['archive']]:
            raise ValueError('Data differs from the development coverage map')
        provenance.append(record)
        for day in dates(2026, month, month):
            row = {'date': str(day), **classify(day, previous, observations, availability)}
            previous = day
            if row['status'] == 'signal':
                row, window = executable_window(tape, day, row)
                if window is not None:
                    row = opening_balance_booking(row, window, rules)
                    if row['status'] == 'booked':
                        windows[str(day)] = window
            rows.append(row)
        print(f'Opportunity preflight 2026-{month:02}', flush=True)
    groups = {name: [row for row in rows if lo <= int(row['date'][5:7]) <= hi]
              for name, (lo, hi) in BLOCKS.items()}
    periods = {}
    for block, items in groups.items():
        booked = [row for row in items if row['status'] == 'booked']
        counts = Counter(row['candidate'] for row in booked)
        unique = len({row['effective_date'] for row in booked})
        if unique != len(booked):
            raise ValueError('Reused effective date')
        periods[block] = {'weekdays': len(items), 'booked': unique, 'longs': counts[1], 'shorts': counts[-1],
                          'passed': unique >= 35 and min(counts[-1], counts[1]) >= 10,
                          'counts': dict(Counter(row['status'] for row in items))}
    if len({row['effective_date'] for row in rows if row['status'] == 'booked'}) != sum(p['booked'] for p in periods.values()):
        raise ValueError('Reused effective date across periods')
    frequencies = {key: Fraction(p['booked'], p['weekdays']) for key, p in periods.items()}
    slower = min(frequencies, key=frequencies.get)
    projected = int(180 * frequencies[slower])
    report = {'decision': 'FREQUENCY_PASS' if all(p['passed'] for p in periods.values()) else 'BLOCKED_FREQUENCY',
              'slower_block': slower, 'projected_booked_trades': projected,
              'required_net_per_trade_usd': str(D(400) / projected) if projected else None,
              'periods': periods, 'days': rows, 'archives': provenance, 'spec_sha256': SPEC_HASH,
              'inputs_sha256': SOURCE_HASH, 'profile_sha256': digest(PROFILE), 'returns_calculated': False,
              'holdout_opened': False, 'live_trading': False}
    return report, groups, windows


def midpoint(row, window):
    a, end = window['indexes']['stress']
    t, bid, ask = (window[k] for k in ('t', 'bid', 'ask'))
    side = row['candidate']
    stop = row['modeled_entry_micro'] - side * STOP
    marks = bid if side == 1 else ask
    hits = np.flatnonzero(((marks[a:end + 1] - stop) * side <= 0) & (t[a:end + 1] < window['end']))
    b = int(np.searchsorted(t, t[a + int(hits[0])] + 1000)) if len(hits) else end
    if b > end:
        raise ValueError('Stop fill exceeded scheduled exit')
    difference = int(bid[b]) + int(ask[b]) - int(bid[a]) - int(ask[a])
    return {'date': row['date'], 'entry_utc': utc(t[a]), 'exit_utc': utc(t[b]),
            'midpoint_pnl_usd': str(D(difference * side) * D(row['lots']) / 20)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--score', action='store_true', help='Score only after the frozen preflight has passed')
    args = parser.parse_args()
    if RESULT.exists() or (not args.score and PREFLIGHT.exists()):
        raise FileExistsError('This frozen stage already has a saved receipt')
    if digest(SPEC) != SPEC_HASH or digest(SOURCE) != SOURCE_HASH:
        raise ValueError('Frozen specification or source changed')
    rules = profile()
    if args.score:
        original = json.loads(PREFLIGHT.read_text(encoding='utf-8'))
        if original['decision'] != 'FREQUENCY_PASS':
            raise ValueError('Frequency did not pass. Return stage is closed.')
    report, groups, windows = prepare(rules)
    if not args.score:
        save_receipt(PREFLIGHT, report)
        print(json.dumps({k: report[k] for k in ('decision', 'slower_block', 'projected_booked_trades',
                                                'required_net_per_trade_usd', 'periods')}), flush=True)
        return
    if report != original:
        raise ValueError('Reconstructed preflight differs from the saved receipt')
    ledger = {block: [midpoint(row, windows[row['date']]) for row in rows if row['status'] == 'booked']
              for block, rows in groups.items()}
    blocks = {block: (len(groups[block]), [row['midpoint_pnl_usd'] for row in ledger[block]]) for block in groups}
    outcome = run_screened_research(blocks, lambda: score_stress(groups, windows, rules))
    outcome.update(midpoint_fills=ledger, preflight_sha256=digest(PREFLIGHT), holdout_opened=False, live_trading=False)
    save_receipt(RESULT, outcome)
    print(json.dumps({key: outcome[key] for key in ('decision', 'midpoint_gate')}), flush=True)


if __name__ == '__main__':
    main()
