"""Preflight and conditionally replay one frozen GBP/USD repo-dispersion rule."""

from bisect import bisect_left
from collections import Counter
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
import json

import numpy as np

from fx_development_clock_coverage import dates
from gbpusd_dollar_confirmation_preflight import (
    BLOCKS, ENTRY, EXIT, HERE, KIT, MAP, MODES, PROFILE, START, digest, feed,
    save_receipt, stamp, utc,
)
from gbpusd_dollar_confirmation_replay import simulate
from phase1_target_gate import evaluate_target
from zoneinfo import ZoneInfo


STEM = 'gbpusd-sofr-dispersion-v1'
SPEC, SOURCE, PREFLIGHT, RESULTS = (HERE / f'{STEM}-{suffix}' for suffix in
                                      ('spec.txt', 'source.json', 'preflight.json', 'results.json'))
SPEC_HASH = '8f88d77f60d21647bac996f2da20f115ebbe3c83a899df8dbe0e269b2e16044d'
SOURCE_HASH = '5d3a1891c822c0402c816e0b6bae6cc0b7a03cd9fcc9f5093c9ba55fc975892a'
NY = ZoneInfo('America/New_York')
UTC = timezone.utc
SOURCE_URL = 'https://markets.newyorkfed.org/api/rates/secured/sofr/search.json?startDate=12/01/2025&endDate=10/30/2026'


def profile():
    flags = json.loads((KIT / 'config/autopilot.json').read_text())
    if any(flags[key] for key in ('enabled', 'live_trading', 'broker_access', 'demo_orders', 'paid_data')):
        raise ValueError('Offline flags must remain disabled')
    rules = json.loads(PROFILE.read_text())['fundednext_profile']
    if (rules['initial_balance_usd'], rules['gross_notional_entry_buffer_usd'],
            rules['phase_targets_usd']['phase1']) != (5000, 100, 400):
        raise ValueError('Profile or target differs from the frozen replay')
    return rules


def load_observations():
    rows = sorted(json.loads(SOURCE.read_text(), parse_float=Decimal)['refRates'],
                  key=lambda row: row['effectiveDate'])
    days = [date.fromisoformat(row['effectiveDate']) for row in rows]
    if len(set(days)) != len(days) or days[0] != date(2025, 12, 1) or days[-1] != date(2026, 10, 30):
        raise ValueError('Incomplete or duplicated SOFR effective dates')
    observations = []
    for row, effective, next_effective in zip(rows, days, days[1:]):
        if row['type'] != 'SOFR':
            raise ValueError('Unexpected rate series')
        low = row['percentPercentile25']
        high = row['percentPercentile75']
        dispersion = None
        if not row['revisionIndicator'] and low is not None and high is not None and high >= low:
            dispersion = (high - low) * 100
        observations.append((effective, datetime.combine(next_effective, time(15), NY), dispersion))
    return observations


def signal(day, last_day, observations, availability):
    now = datetime.combine(day, time(9, 30), NY)
    previous_decision = datetime.combine(last_day, time(9, 30), NY)
    i = bisect_left(availability, now) - 1
    if i < 1:
        return {'status': 'insufficient_rate_history'}
    old, current = observations[i - 1], observations[i]
    if current[1] <= previous_decision or (day - current[0]).days > 5:
        return {'status': 'no_fresh_rate_observation'}
    if old[2] is None or current[2] is None:
        return {'status': 'flagged_or_missing_percentiles'}
    change = current[2] - old[2]
    return {'effective_date': str(current[0]), 'prior_effective_date': str(old[0]),
            'available_by_utc': current[1].astimezone(UTC).isoformat(),
            'prior_available_by_utc': old[1].astimezone(UTC).isoformat(),
            'dispersion_change_bp': str(change), 'candidate': -1 if change >= 1 else 1 if change <= -1 else 0,
            'status': 'eligible_signal' if abs(change) >= 1 else 'no_material_dispersion_change'}


def executable_window(tape, day, row):
    start, entry, end = (stamp(day, label) for label in (START, ENTRY, EXIT))
    anchors = np.searchsorted(tape.t, (start, entry)) - 1
    if anchors[0] < 0 or np.any(np.array([start, entry]) - tape.t[anchors] > 5000):
        return dict(row, status='stale_benchmark_anchor'), None
    first_anchor, prior = map(int, anchors)
    move = int(tape.bid[prior] + tape.ask[prior] - tape.bid[first_anchor] - tape.ask[first_anchor])
    if not move:
        return dict(row, status='benchmark_tie'), None
    orders = {}
    for mode, (delay, _) in MODES.items():
        a, b = map(int, np.searchsorted(tape.t, (entry + delay, end + delay)))
        if any(index == len(tape.t) or tape.t[index] > when + 5000 for index, when in ((a, entry), (b, end))):
            return dict(row, status=f'{mode}_endpoint_missing'), None
        orders[mode] = (a, b)
    left = min(a for a, _ in orders.values())
    right = max(b for _, b in orders.values())
    if np.diff(tape.t[left:right + 1]).max() > 120000:
        return dict(row, status='path_gap'), None
    segment = slice(left, right + 1)
    window = {key: getattr(tape, key)[segment].copy() for key in ('t', 'bid', 'ask')}
    window.update(entry=entry, end=end, previous_ask=int(tape.ask[prior]),
                  indexes={key: (a - left, b - left) for key, (a, b) in orders.items()})
    return dict(row, status='executable', benchmark=1 if move > 0 else -1,
                entry_clock_utc=utc(entry), exit_clock_utc=utc(end),
                stress_endpoint_utc=[utc(tape.t[position]) for position in orders['stress']]), window


def preflight():
    observations = load_observations()
    availability = [row[1] for row in observations]
    prior_day = date(2025, 12, 31)
    expected_archives = {row['name']: row['sha256'] for row in json.loads(MAP.read_text())['sources']}
    rows, windows, sources = [], {}, []
    for month in range(1, 11):
        tape, archive = feed.load_month('GBPUSD', 2026, month)
        if archive['sha256'] != expected_archives[archive['archive']]:
            raise ValueError('FX data differs from the development coverage map')
        sources.append(archive)
        for day in dates(2026, month, month):
            row = {'date': str(day), **signal(day, prior_day, observations, availability)}
            prior_day = day
            if row['status'] == 'eligible_signal':
                row, window = executable_window(tape, day, row)
                if window is not None:
                    windows[str(day)] = window
            rows.append(row)
        print(f'Preflight 2026-{month:02}', flush=True)

    summaries = {}
    for block, (first, last) in BLOCKS.items():
        block_rows = [r for r in rows if first <= int(r['date'][5:7]) <= last]
        matched = [r for r in block_rows if r['status'] == 'executable']
        counts = Counter(r['candidate'] for r in matched)
        distinct = len({r['effective_date'] for r in matched})
        different = sum(r['candidate'] != r['benchmark'] for r in matched)
        gates = {'35_unique_executable': min(len(matched), distinct) >= 35,
                 '10_each_direction': min(counts[-1], counts[1]) >= 10, '12_disagreements': different >= 12}
        summaries[block] = {'weekdays': len(block_rows), 'executable': len(matched),
                            'distinct_observations': distinct, 'longs': counts[1], 'shorts': counts[-1],
                            'different_directions': different, 'status_counts': dict(Counter(r['status'] for r in block_rows)),
                            'gates': gates}
    passed = all(all(row['gates'].values()) for row in summaries.values())
    return {'decision': 'PASS' if passed else 'BLOCKED', 'spec_sha256': SPEC_HASH, 'source_sha256': SOURCE_HASH,
            'source_url': SOURCE_URL, 'profile_sha256': digest(PROFILE), 'sources': sources, 'periods': summaries,
            'days': rows, 'returns_read': False, 'holdout_opened': False, 'live_trading': False}, windows


def replay(pre, windows, rules):
    totals, gate_inputs = {}, {}
    for block, (first, last) in BLOCKS.items():
        rows = [r for r in pre['days'] if r['status'] == 'executable' and first <= int(r['date'][5:7]) <= last]
        a, b = (simulate(rows, windows, arm, 'stress', rules) for arm in ('candidate', 'benchmark'))
        by_date_a, by_date_b = ({r['date']: r['net_usd'] for r in arm['trades']} for arm in (a, b))
        shared = by_date_a.keys() & by_date_b.keys()
        contributions = sorted(((round(by_date_a[d] - by_date_b[d], 3), d) for d in shared), reverse=True)
        largest = [(amount, day) for amount, day in contributions if amount > 0][:3]
        uplift = round(sum(amount for amount, _ in contributions), 3)
        trimmed_uplift = round(uplift - sum(amount for amount, _ in largest), 3)
        totals[block] = {'candidate': a, 'benchmark': b, 'paired_booked_trades': len(shared),
                         'unpaired_candidate_dates': sorted(by_date_a.keys() - shared),
                         'unpaired_benchmark_dates': sorted(by_date_b.keys() - shared),
                         'paired_uplift_usd': uplift, 'paired_uplift_ex_largest_three_usd': trimmed_uplift,
                         'largest_paired_contributions': largest,
                         'gates': {'positive_paired_uplift': uplift > 0 and trimmed_uplift > 0,
                                   'candidate_risk': not a['breaches'] and not a['late_stop_fills']}}
        gate_inputs[block] = (pre['periods'][block]['weekdays'], by_date_a.values())
    target = evaluate_target(gate_inputs, target_usd=rules['phase_targets_usd']['phase1'])
    passed = target['passed'] and all(all(b['gates'].values()) for b in totals.values())
    return {'decision': 'DEVELOPMENT_PASS' if passed else 'NO CANDIDATE', 'periods': totals,
            'target_gate': target, 'preflight_sha256': digest(PREFLIGHT), 'profile_sha256': digest(PROFILE),
            'live_trading': False, 'holdout_opened': False}


if __name__ == '__main__':
    if PREFLIGHT.exists() or RESULTS.exists():
        raise FileExistsError('Frozen attempt already started. Use saved receipts.')
    if digest(SPEC) != SPEC_HASH or digest(SOURCE) != SOURCE_HASH:
        raise ValueError('Frozen files changed')
    rules = profile()
    report, market = preflight()
    save_receipt(PREFLIGHT, report)
    print(json.dumps({'decision': report['decision'], 'periods': report['periods']}), flush=True)
    if report['decision'] == 'PASS':
        result = replay(report, market, rules)
        save_receipt(RESULTS, result)
        print(result['decision'], flush=True)
