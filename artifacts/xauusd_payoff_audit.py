"""Read the frozen gold windows and calculate an offline scheduled-exit ceiling."""

from collections import Counter
import csv
from datetime import date
from decimal import Decimal as D
from fractions import Fraction
from itertools import groupby
import json
import os
from pathlib import Path
import sys

import numpy as np

from gbpusd_dollar_confirmation_preflight import HERE, PROFILE, digest, save_receipt, utc
from gbpusd_dollar_confirmation_replay import Order, StellarLiteRisk
from gbpusd_sofr_dispersion_replay import profile

ARCHIVE = HERE.parent / 'multiasset400'
sys.path.insert(0, str(ARCHIVE))
from collect import clock, screen, tape


SPEC = HERE / 'xauusd-1000-1400-payoff-spec.txt'
RESULT = HERE / 'xauusd-1000-1400-payoff-audit.json'
NEWS = HERE / 'stellar-news.csv'
MANIFEST = ARCHIVE / 'SOURCES.json'
CACHE = (Path(os.environ['APPDATA']) / 'MetaQuotes/Terminal/D0E8209F77C8CF37AD8BF550E51FF075'
         / 'bases/MetaQuotes-Demo/ticks/XAUUSD')
CONTRACT_EXPORT = (Path.home() / 'Downloads/TRILLZZ_TRUE_OPUS_CLEAN_START_20261120/TRILLZZ_TRUE_OPUS_100'
                   / 'external_data/mt5_demo/terminal_runs/multi5_TRILLZZ_spec_export_MetaQuotes-Demo_1795728802.csv')
START, SPLIT, END = date(2025, 5, 1), date(2026, 2, 1), date(2026, 11, 1)
ENTRY, EXIT = 600, 840
FEE, STOP = D('0.000018'), D('3')


def q(value):
    return D(str(round(float(value), 2)))


def inspect(day, tick, news, bounds, rules, contract, minimum):
    entry, server_entry = clock(day, ENTRY)
    end, server_end = clock(day, EXIT)
    before, after = entry - 900000, end + 900000
    j = int(np.searchsorted(news, before))
    if before < bounds[0] or after >= bounds[1]:
        return {'status': 'missing_news_coverage'}
    if j < len(news) and news[j] <= after:
        return {'status': 'news_excluded'}
    if tick is None:
        return {'status': 'missing_tape'}
    times, bid, ask = tick
    prior = int(np.searchsorted(times, server_entry)) - 1
    if prior < 0 or times[prior] < server_entry - 5000:
        return {'status': 'missing_prior_quote'}
    fills = []
    for delay in (250, 1000):
        a, b = map(int, np.searchsorted(times, (server_entry + delay, server_end + delay)))
        if b >= len(times) or times[a] > server_entry + 5000 or times[b] > server_end + 5000:
            return {'status': f'endpoint_missing_{delay}ms'}
        if q(ask[a]) - q(bid[a]) > D('0.75'):
            return {'status': 'entry_spread_over_0_75'}
        fills.append((a, b))
    a, b = fills[-1]
    if np.diff(times[fills[0][0]:b + 1]).max() > 120000:
        return {'status': 'quote_gap_over_120s'}

    slip = max(D('0.05'), D('0.7') * (q(ask[a]) - q(bid[a])))
    policy = StellarLiteRisk(rules, 'phase1')
    policy.observe(utc(entry), policy.initial)
    prior_ask = q(ask[prior])
    mark_peak = q(np.max((ask[a:b + 1] + bid[a:b + 1]))) / 2
    estimated_slip = max(D('0.05'), D('0.7') * (prior_ask - q(bid[prior])))
    estimated_fill = prior_ask + estimated_slip
    reserve = (STOP * D('1.12') + 2 * estimated_slip + 2 * estimated_fill * FEE) * contract
    request = policy.pre_order(Order(estimated_fill * contract, reserve, True, minimum, minimum))
    if request['decision'] != 'ALLOW':
        return {'status': 'submission_' + request['reason']}
    server_offset = server_entry - entry
    policy.observe(utc(times[a] - server_offset), policy.initial)
    possibilities = []
    for side, open_quote, close_quote in ((1, ask[a], bid[b]), (-1, bid[a], ask[b])):
        fill, leave = q(open_quote) + side * slip, q(close_quote) - side * slip
        reserve = (STOP * D('1.12') + 2 * slip + 2 * fill * FEE) * contract
        check = policy.pre_order(Order(fill * contract, reserve, True, minimum, minimum, D(request['lots'])))
        if check['decision'] != 'ALLOW':
            continue
        lots = D(check['lots'])
        notional = mark_peak * contract * lots
        if notional > policy.amount('max_gross_notional_usd'):
            continue
        net = ((leave - fill) * side - (fill + leave) * FEE) * contract * lots
        possibilities.append((net, lots, fill * contract * lots, notional))
    if not possibilities:
        return {'status': 'no_fill_under_caps'}
    best, lots, notional, max_notional = max(possibilities)
    return {'status': 'executable', 'best_direction_net_usd': str(best), 'lots': str(lots),
            'gross_entry_usd': str(notional), 'max_marked_notional_usd': str(max_notional),
            'entry_utc': utc(times[a] - server_offset), 'exit_utc': utc(times[b] - server_offset)}


def main():
    if RESULT.exists():
        raise FileExistsError('This frozen audit already has an outcome')
    rules = profile()
    with CONTRACT_EXPORT.open(newline='', encoding='utf-8-sig') as file:
        meta = {r['field']: r['value'] for r in csv.DictReader(file) if r['symbol'] == 'XAUUSD'}
    contract, minimum, step = (D(meta[k]) for k in ('contract_size', 'min_volume', 'volume_step'))
    if (contract, minimum, step) != (100, D('0.01'), D('0.01')):
        raise ValueError('Contract specification differs from the freeze')
    freeze = digest(SPEC)
    known = {row['file']: row['sha256'] for row in json.loads(MANIFEST.read_text())['files']
             if row['symbol'] == 'XAUUSD' and 'sha256' in row}
    news, bounds = screen.sealed_news(NEWS)
    rows, sources = {'May 2025–Jan 2026': [], 'Feb–Oct 2026': []}, []
    for (year, month), days in groupby(screen.days(START, END), key=lambda day: (day.year, day.month)):
        dates = list(days)
        intervals = {day: (clock(day, ENTRY)[1] - 5000, clock(day, EXIT)[1] + 5001) for day in dates}
        path = CACHE / f'{year}{month:02}.tkc'
        by_date, source = tape(path, 'XAUUSD', intervals)
        if source['sha256'] != known.get(path.name):
            raise ValueError(f'Archive differs from original manifest: {path.name}')
        sources.append(source)
        block = 'May 2025–Jan 2026' if dates[0] < SPLIT else 'Feb–Oct 2026'
        for day in dates:
            rows[block].append({'date': day.isoformat(),
                                **inspect(day, by_date.get(day), news, bounds, rules, contract, minimum)})
        print(path.name, flush=True)

    stats, rates = {}, {}
    for block, dates in rows.items():
        eligible = [r for r in dates if r['status'] == 'executable']
        gains = [D(r['best_direction_net_usd']) for r in eligible]
        rates[block] = Fraction(len(gains), len(dates))
        wins = [gain for gain in gains if gain > 0]
        stats[block] = {'weekdays': len(dates), 'executable': len(gains), 'positive_dates_with_foresight': len(wins),
                        'best_net_per_opportunity_usd': str(sum(wins, D(0)) / len(gains)) if gains else None,
                        'best_net_in_block_usd': str(sum(wins, D(0))),
                        'lots': sorted({r['lots'] for r in eligible}),
                        'counts': dict(Counter(r['status'] for r in dates))}
    slower = min(rates, key=rates.get)
    projected = int(180 * rates[slower])
    target = D(rules['phase_targets_usd']['phase1'])
    for info in stats.values():
        ceiling = D(info['best_net_per_opportunity_usd'] or 0) * projected
        info['best_net_at_slower_pace_usd'] = str(ceiling)
        info['payoff_pass'] = ceiling >= target
    report = {'slower_block': slower, 'opportunities_in_180_weekdays': projected,
              'hurdle_usd_per_opportunity': str(target / projected) if projected else None,
              'both_blocks_payoff_pass': all(info['payoff_pass'] for info in stats.values()),
              'blocks': stats, 'rows': rows, 'quote_sources': sources,
              'inputs_sha256': {p.name: digest(p) for p in (MANIFEST, NEWS, PROFILE, CONTRACT_EXPORT)},
              'spec_sha256': freeze, 'directional_replay_run': False, 'holdout_opened': False, 'live_trading': False}
    profile()
    save_receipt(RESULT, report)
    print(json.dumps({k: v for k, v in report.items() if k not in ('rows', 'quote_sources', 'inputs_sha256')}, indent=2))


if __name__ == '__main__':
    main()
