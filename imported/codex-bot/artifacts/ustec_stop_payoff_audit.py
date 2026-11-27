"""Direction-free audit of an archived Nasdaq window with a causal protective stop."""

from collections import Counter
from datetime import date
from decimal import Decimal as D
from fractions import Fraction
from itertools import groupby
import json

import numpy as np

from xauusd_payoff_audit import CACHE, HERE, MANIFEST, NEWS, PROFILE, Order, StellarLiteRisk, clock, digest
from xauusd_payoff_audit import profile, q, save_receipt, screen, tape, utc


SPEC = HERE / 'ustec-1030-1430-stop-payoff-spec.txt'
RESULT = HERE / 'ustec-1030-1430-stop-payoff-audit.json'
CALENDAR = HERE.parent / 'cash-open-study/nyse-closures.csv'
EARLY = {'2025-07-03', '2025-11-28', '2025-12-24'}
START, SPLIT, END = date(2025, 5, 1), date(2026, 2, 1), date(2026, 11, 1)
ENTRY, EXIT, CONTRACT = 630, 870, 10


def stop_distance(day, ticks):
    times, bid, ask = ticks
    edges = np.array([clock(day, minute)[1] for minute in range(ENTRY - 120, ENTRY + 1, 15)])
    idx = np.searchsorted(times, edges)
    ranges = []
    for start, end, a, b in zip(edges, edges[1:], idx, idx[1:]):
        if b - a < 6 or times[a] - start > 60000 or end - times[b - 1] > 60000:
            return None
        if np.diff(times[a:b]).max() > 180000:
            return None
        mid = (bid[a:b] + ask[a:b]) / 2
        ranges.append(float(np.ptp(mid)))
    return max(D(18), D('1.35') * D(str(round(float(np.median(ranges)), 6))))


def residual(ask, bid):
    return max(D('0.30'), D('0.7') * (q(ask) - q(bid)))


def price_side(side, times, bid, ask, a, b, end, policy, submitted, stop, slip, offset):
    fill = q(ask[a] if side == 1 else bid[a]) + side * slip
    order = Order(fill * CONTRACT, (stop * D('1.12') + 2 * slip) * CONTRACT,
                  True, requested_lots=D(submitted['lots']))
    sized = policy.pre_order(order)
    if sized['decision'] != 'ALLOW':
        return {'status': sized['reason']}
    qty = D(sized['lots']) * CONTRACT
    marks = bid if side == 1 else ask
    strikes = np.flatnonzero(((marks[a:b+1] - float(fill)) * side <= -float(stop) + 1e-9)
                             & (times[a:b+1] < end))
    trigger = a + int(strikes[0]) if len(strikes) else None
    out = int(np.searchsorted(times, times[trigger] + 1000)) if trigger is not None else b
    leave = q(marks[out]) - side * slip
    net = (leave - fill) * side * qty
    p = slice(a, out + 1)
    floating = ((marks[p] - float(fill)) * side - float(slip)) * float(qty)
    gross = (bid[p] + ask[p]) * float(qty) / 2
    planned = D(sized['stressed_stop_loss_usd'])
    remaining = np.maximum(0, (marks[p] - float(fill)) * side + float(stop + slip)) * float(qty)
    aggregate = np.maximum(float(planned), np.maximum(0, -floating) + remaining)
    worst = max(D(str(-float(floating.min()))), -net)
    failures = [key for key in ('internal_daily_loss_usd', 'internal_total_loss_usd',
                                'firm_daily_loss_usd', 'firm_total_loss_usd') if worst >= policy.amount(key)]
    if gross.max() > float(policy.amount('max_gross_notional_usd')) + 1e-9:
        failures.append('gross_notional')
    if aggregate.max() > float(policy.open_cap) + 1e-9:
        failures.append('aggregate_risk')
    return {'status': 'breach' if failures else 'executable', 'breaches': failures, 'net_usd': str(net),
            'lots': sized['lots'], 'gross_entry_usd': sized['gross_notional_usd'],
            'entry_utc': utc(times[a]-offset), 'exit_utc': utc(times[out]-offset),
            'exit_reason': 'protective_stop' if trigger is not None else 'time'}


def inspect(day, ticks, rules, holidays, news, bounds):
    if str(day) in holidays:
        return {'status': 'exchange_closed'}
    entry, at = clock(day, ENTRY)
    end, until = clock(day, EXIT)
    lower, upper = entry - 900000, end + 900000
    j = np.searchsorted(news, lower)
    if lower < bounds[0] or upper >= bounds[1] or (j < len(news) and news[j] <= upper):
        return {'status': 'news_unavailable_or_excluded'}
    if ticks is None:
        return {'status': 'no_tape'}
    stop = stop_distance(day, ticks)
    if stop is None:
        return {'status': 'incomplete_formation'}
    times, bid, ask = ticks
    a, b = map(int, np.searchsorted(times, (at + 1000, until + 1000)))
    prior = int(np.searchsorted(times, at)) - 1
    if (prior < 0 or times[prior] < at - 5000 or b >= len(times)
            or times[a] > at + 5000 or times[b] > until + 5000):
        return {'status': 'missing_prior_or_endpoint'}
    if np.diff(times[a:b+1]).max() > 120000:
        return {'status': 'quote_gap'}
    if q(ask[a]) - q(bid[a]) > stop / 4:
        return {'status': 'spread_filter'}
    policy = StellarLiteRisk(rules, 'phase1')
    policy.observe(utc(entry), policy.initial)
    prior_slip = residual(ask[prior], bid[prior])
    estimate = (q(ask[prior]) + prior_slip) * CONTRACT
    submitted = policy.pre_order(Order(estimate, (stop * D('1.12') + 2 * prior_slip) * CONTRACT, True))
    if submitted['decision'] != 'ALLOW':
        return {'status': submitted['reason']}
    offset = at - entry
    policy.observe(utc(times[a] - offset), policy.initial)
    slip = residual(ask[a], bid[a])
    arms = [price_side(side, times, bid, ask, a, b, until, policy, submitted, stop, slip, offset)
            for side in (1, -1)]
    valid = [arm for arm in arms if arm['status'] == 'executable']
    if not valid:
        return {'status': 'no_eligible_side', 'sides': arms}
    best = max(valid, key=lambda arm: D(arm['net_usd']))
    net = max(D(0), D(best['net_usd']))
    return {'status': 'executable', 'stop_points': str(stop), 'best_net_usd': str(net), 'sides': arms,
            'skip': not net, 'fits_at_point_one': any(D(arm['lots']) >= D('0.10') for arm in valid)}


def main():
    if RESULT.exists():
        raise FileExistsError('This frozen audit already has a receipt')
    spec_hash = digest(SPEC)
    rules = profile()
    for name in ('xauusd-equity-open-v1', 'xauusd-dollar-repricing-v1'):
        if json.loads((HERE / f'{name}-closure.json').read_text(encoding='utf-8'))['status'] != 'closed':
            raise ValueError('Retired gold rule requires closure')
    known = {r['file']: r for r in json.loads(MANIFEST.read_text(encoding='utf-8'))['files'] if r['symbol'] == 'USTEC'}
    holidays = {line.split(',', 1)[0] for line in CALENDAR.read_text(encoding='utf-8-sig').splitlines()[1:]} | EARLY
    news, bounds = screen.sealed_news(NEWS)
    rows, sources = {'May 2025–Jan 2026': [], 'Feb–Oct 2026': []}, []
    for (year, month), selected in groupby(screen.days(START, END), key=lambda day: (day.year, day.month)):
        days = list(selected)
        path = CACHE.parent / 'USTEC' / f'{year}{month:02}.tkc'
        prior = known[path.name]
        found = {}
        if not prior.get('missing'):
            intervals = {d: (clock(d, ENTRY-120)[1], clock(d, EXIT)[1]+5001) for d in days if str(d) not in holidays}
            found, source = tape(path, 'USTEC', intervals)
            if source['sha256'] != prior['sha256']:
                raise ValueError(f'Frozen USTEC cache changed: {path.name}')
            sources.append(source)
        else:
            sources.append(prior)
        block = 'May 2025–Jan 2026' if days[0] < SPLIT else 'Feb–Oct 2026'
        rows[block].extend({'date': str(day), **inspect(day, found.get(day), rules, holidays, news, bounds)}
                           for day in days)
        print(path.name, flush=True)
    stats, rates = {}, {}
    for block, days in rows.items():
        eligible = [r for r in days if r['status'] == 'executable']
        count = len(eligible)
        net = sum(D(r['best_net_usd']) for r in eligible)
        rates[block] = Fraction(count, len(days))
        stats[block] = {'weekdays': len(days), 'executable': count, 'oracle_skips': sum(r['skip'] for r in eligible),
                        'best_net_per_opportunity': str(net / count) if count else None,
                        'fits_point_one_minimum': sum(r['fits_at_point_one'] for r in eligible),
                        'counts': dict(Counter(r['status'] for r in days))}
    slower = min(rates, key=rates.get)
    n = int(180 * rates[slower])
    for row in stats.values():
        net = D(row['best_net_per_opportunity'] or 0) * n
        row['best_net_at_slower_pace_usd'] = str(net)
        row['passed'] = net >= 400
    report = {'blocks': stats, 'slower_block': slower, 'opportunities_in_180_weekdays': n,
              'hurdle_usd_per_opportunity': str(D(400) / n) if n else None,
              'both_passed': all(row['passed'] for row in stats.values()), 'dates': rows, 'sources': sources,
              'spec_sha256': spec_hash, 'inputs_sha256': {p.name:digest(p) for p in (MANIFEST, NEWS, PROFILE, CALENDAR)},
              'directional_replay_run': False, 'holdout_opened': False, 'live_trading': False}
    profile()
    save_receipt(RESULT, report)
    print(json.dumps({key: value for key, value in report.items() if key not in ('dates', 'sources')}, indent=2))


if __name__ == '__main__':
    main()
