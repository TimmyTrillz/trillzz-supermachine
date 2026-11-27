"""Run the frozen Nasdaq currency-signal research stage once."""

from datetime import date, timedelta
from decimal import Decimal as D
from itertools import groupby
import json
import random

import numpy as np

from phase1_target_gate import evaluate_midpoint_target
from ustec_stop_payoff_audit import CONTRACT, ENTRY, EXIT, RESULT as PAYOFF, SPLIT, START, stop_distance
from xauusd_equity_open_replay import compare, simulate
from xauusd_payoff_audit import CACHE, HERE, PROFILE, clock, digest, profile, save_receipt, screen, tape, utc


SPEC = HERE / 'ustec-yen-v1-spec.txt'
INPUTS = HERE / 'ustec-yen-input-preflight.json'
RESULT = HERE / 'ustec-yen-v1-result.json'
CLOSURE = HERE / 'ustec-yen-v1-closure.json'
HASHES = {INPUTS: '2673810884c7f4083210fc201f475e9d0625256fedda26ef37c581dda3cbd475',
          PAYOFF: '089566c6632ba05bc42abb9a6e2e238074869ffc0564857815168a0c70baf05d'}
COST_FIELDS = ('quote_half_spreads_usd', 'modeled_residual_slippage_usd', 'modeled_commission_usd')


def load_windows(payoff, blocks):
    expected = {row['file']: row['sha256'] for row in payoff['sources'] if not row.get('missing')}
    audited = {row['date']: row for block in payoff['dates'].values() for row in block
               if row['status'] == 'executable'}
    selected = sorted(date.fromisoformat(row['date']) for rows in blocks.values() for row in rows)
    windows, stops = {}, {}
    for (year, month), days in groupby(selected, key=lambda day: (day.year, day.month)):
        intervals = {day: (clock(day, ENTRY - 120)[1], clock(day, EXIT)[1] + 5001) for day in days}
        path = CACHE.parent / 'USTEC' / f'{year}{month:02}.tkc'
        raw, evidence = tape(path, 'USTEC', intervals)
        if evidence['sha256'] != expected[path.name] or raw.keys() != intervals.keys():
            raise ValueError(f'Frozen quote archive or coverage changed: {path.name}')
        for day, quotes in raw.items():
            label = str(day)
            entry, at = clock(day, ENTRY)
            end, until = clock(day, EXIT)
            offset = at - entry
            t, bid, ask = quotes
            a, b = map(int, np.searchsorted(t, (at + 1000, until + 1000)))
            prior = int(np.searchsorted(t, at)) - 1
            stop = D(audited[label]['stop_points'])
            expected_entries = {s['entry_utc'] for s in audited[label]['sides'] if s['status'] == 'executable'}
            if stop != stop_distance(day, quotes) or expected_entries != {utc(t[a] - offset)}:
                raise ValueError(f'Frozen stop or entry changed: {label}')
            if (prior < 0 or t[prior] < at - 5000 or b >= len(t) or t[a] > at + 5000
                    or t[b] > until + 5000 or np.diff(t[a:b + 1]).max() > 120000):
                raise ValueError(f'Frozen execution window changed: {label}')
            windows[label] = (entry, end, t[prior:b + 1] - offset, bid[prior:b + 1].copy(),
                              ask[prior:b + 1].copy(), 0, a - prior, b - prior)
            stops[label] = stop
        print(path.name, flush=True)
    return windows, stops


def costs(account):
    return {field: str(sum((D(row[field]) for row in account['trades']), D(0))) for field in COST_FIELDS}


def fixed_windows(blocks, windows, rules, execution):
    control = random.Random(20261127)
    outcomes = {}
    for (name, rows), first in zip(blocks.items(), (START, SPLIT)):
        last = list(screen.days(first, first + timedelta(days=280)))[179]
        sample = [row for row in rows if row['date'] <= str(last)]
        candidate = simulate(sample, windows, rules, **execution)

        def hit(account):
            return (not account['breaches'] and D(account['net_usd']) >= 400
                    and sum(D(row['pnl_usd']) != 0 for row in account['trades'])
                    >= rules['qualifying_days_assumption'])

        hits = 0
        for _ in range(199):
            shuffled = [dict(row, gold_side=control.choice((-1, 1))) for row in sample]
            hits += hit(simulate(shuffled, windows, rules, **execution))
        outcomes[name] = {'end_date': str(last), 'candidate_hit_400': hit(candidate),
                          'candidate': candidate, 'no_edge_hits': hits, 'no_edge_trials': 199}
    return outcomes


def main():
    if CLOSURE.exists():
        raise RuntimeError('The frozen Nasdaq USD/JPY rule is closed')
    if RESULT.exists():
        raise FileExistsError('This frozen rule already has a saved result')
    for path, expected in HASHES.items():
        if digest(path) != expected:
            raise ValueError(f'Frozen preflight changed: {path.name}')
    inputs, payoff = (json.loads(p.read_text(encoding='utf-8')) for p in (INPUTS, PAYOFF))
    if (inputs['nasdaq_audit_sha256'] != HASHES[PAYOFF] or not inputs['both_have_35_signals_and_payoff']
            or digest(PROFILE) != payoff['inputs_sha256'][PROFILE.name]):
        raise ValueError('Frozen preflight or risk profile changed')
    rules = profile()
    blocks = {block: [{'date': r['date'], 'gold_side': r['side']} for r in rows if r['status'] == 'signal']
              for block, rows in inputs['dates'].items()}
    counts = {name: row['weekdays'] for name, row in inputs['blocks'].items()}
    dates = [r['date'] for rows in blocks.values() for r in rows]
    if ([len(rows) for rows in blocks.values()] != [79, 73] or len(set(dates)) != 152
            or any(not '2025-05-01' <= day <= '2026-10-30' for day in dates)):
        raise ValueError('Frozen development dates changed')
    initial = D(inputs['hurdle_usd'])
    print(f'Frozen midpoint hurdle: ${initial:.2f} per trade', flush=True)
    windows, stops = load_windows(payoff, blocks)
    execution = {'stop_distances': stops, 'contract': CONTRACT, 'fee': D(0), 'slip_floor': D('0.30'),
                 'minimum': D('0.01'), 'step': D('0.01')}
    midpoint = {name: simulate(rows, windows, rules, midpoint=True, **execution) for name, rows in blocks.items()}
    inputs_to_gate = {name: (counts[name], [r['pnl_usd'] for r in account['trades']])
                      for name, account in midpoint.items()}
    gate = evaluate_midpoint_target(inputs_to_gate)
    actual = gate['required_net_per_trade_usd']
    if actual is not None and D(actual) < initial:
        raise ValueError('Booking cannot lower the frozen hurdle')
    stressed = fixed = None
    advance = False
    if gate['passed']:
        stressed = compare(blocks, counts, windows, rules, **execution)
        for v in stressed['blocks'].values():
            v['candidate_costs'] = costs(v['candidate'])
            v['benchmark_costs'] = costs(v['benchmark'])
        advance = all(v['common_dates'] and not v['candidate']['breaches']
                      and all(D(v[k]) > 0 for k in ('candidate_ex_top_five_usd', 'same_date_uplift_usd',
                                                    'same_date_uplift_ex_top_five_usd'))
                      for v in stressed['blocks'].values())
        fixed = fixed_windows(blocks, windows, rules, execution)
    result = {'decision': 'MIDPOINT_GATE_PASSED' if gate['passed'] else 'BLOCKED_MIDPOINT_TARGET',
              'initial_hurdle_usd': str(initial), 'booking_raised_hurdle': actual is None or D(actual) > initial,
              'sizing': {'verified_account_minimum_and_step': False, 'minimum_lot': '0.01', 'lot_step': '0.01',
                         'contract_units': CONTRACT, 'buffered_cap_usd': 4900},
              'deployment_eligible': False, 'advance_to_portfolio_research': advance,
              'midpoint_gate': gate, 'midpoint_accounts': midpoint,
              'costs_at_midpoint_fill_timestamps_not_charged': {name: costs(a) for name, a in midpoint.items()},
              'stressed': stressed, 'fixed_window_no_edge': fixed,
              'inputs_sha256': {p.name: h for p, h in {**HASHES, SPEC: digest(SPEC)}.items()},
              'live_trading': False, 'holdout_opened': False}
    profile()
    save_receipt(RESULT, result)
    print(json.dumps({k: result[k] for k in ('decision', 'midpoint_gate', 'booking_raised_hurdle',
                                             'costs_at_midpoint_fill_timestamps_not_charged')}, indent=2))


if __name__ == '__main__':
    main()
