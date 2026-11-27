"""Audit one previously archived EUR/USD window without assigning trade direction."""

from collections import Counter
from datetime import date, datetime, time
from decimal import Decimal
from fractions import Fraction
import gzip
import json
import sys
from zoneinfo import ZoneInfo

import numpy as np

from fx_development_clock_coverage import HERE, WORK
from gbpusd_dollar_confirmation_preflight import MODES, PROFILE, digest, save_receipt
from gbpusd_dollar_confirmation_replay import COMMISSION, Order, StellarLiteRisk, utc
from gbpusd_sofr_dispersion_replay import profile

sys.path.insert(0, str(HERE.parent / 'research20'))
from screen import load_month, sealed_news


LONDON = ZoneInfo('Europe/London')
WINDOWS = HERE.parent / 'distinct200/EURUSD-WINDOWS.jsonl.gz'
MANIFEST = WINDOWS.with_name('SOURCES.json')
NEWS = HERE / 'stellar-news.csv'
RESULT = HERE / 'eurusd-1500-1630-payoff-audit.json'
BLOCKS = {'Jul–Dec 2025': (2025, range(7, 13)), 'Feb–Oct 2026': (2026, range(2, 11))}
SAVED_PROFILE = '15/90/18/36'
PLANNED = 1800 + MODES['stress'][1] + COMMISSION + 200  # 18 pips and stressed reserve, in microprice units.


def inspect_day(day, tape, news, bounds, rules):
    entry, end = (int(datetime.combine(day, value, LONDON).timestamp()) * 1000
                  for value in (time(15), time(16, 30)))
    # Preserve the saved window's EUR/USD news exclusion.
    before, after = entry - 900000, end + 900000
    j = int(np.searchsorted(news, before))
    if before < bounds[0] or after >= bounds[1]:
        return {'status': 'missing_news_coverage'}
    if j < len(news) and news[j] <= after:
        return {'status': 'news_excluded'}

    prior = int(np.searchsorted(tape.t, entry)) - 1
    if prior < 0 or tape.t[prior] < entry - 5000:
        return {'status': 'missing_prior_quote'}
    fills = {}
    for mode, (delay, _) in MODES.items():
        a, b = map(int, np.searchsorted(tape.t, (entry + delay, end + delay)))
        if b >= len(tape.t) or tape.t[a] > entry + 5000 or tape.t[b] > end + 5000:
            return {'status': f'{mode}_endpoint_missing'}
        if tape.ask[a] - tape.bid[a] > 200:
            return {'status': f'{mode}_spread_over_2_pips'}
        fills[mode] = (a, b)
    a, b = fills['stress']
    left = fills['base'][0]
    if np.diff(tape.t[left:b + 1]).max() > 120000:
        return {'status': 'quote_gap_over_120s'}

    _, slip = MODES['stress']
    # Size both possible directions at opening equity. Each date starts flat.
    policy = StellarLiteRisk(rules, 'phase1')
    policy.observe(utc(entry), policy.initial)
    requested = policy.pre_order(Order(Decimal(int(tape.ask[prior]) + slip) / 10, Decimal(PLANNED) / 10, True))
    if requested['decision'] != 'ALLOW':
        return {'status': 'submission_blocked', 'reason': requested['reason']}
    policy.observe(utc(tape.t[a]), policy.initial)
    bid_in, ask_in, bid_out, ask_out = map(int, (tape.bid[a], tape.ask[a], tape.bid[b], tape.ask[b]))
    possible = []
    for side, open_quote, close_quote in ((1, ask_in, bid_out), (-1, bid_in, ask_out)):
        fill = open_quote + side * slip
        checked = policy.pre_order(Order(Decimal(fill) / 10, Decimal(PLANNED) / 10, True,
                                         requested_lots=Decimal(requested['lots'])))
        if checked['decision'] != 'ALLOW':
            return {'status': 'fill_blocked', 'reason': checked['reason']}
        lots = Decimal(checked['lots'])
        net_micro = (close_quote - fill) * side - slip - COMMISSION
        possible.append((Decimal(net_micro) * lots / 10, lots))

    return {'status': 'executable', 'entry_utc': utc(tape.t[a]), 'exit_utc': utc(tape.t[b]),
            'absolute_midpoint_pips': abs((bid_out + ask_out) - (bid_in + ask_in)) / 200,
            'stress_cost_pips': (ask_in - bid_in + ask_out - bid_out) / 200 + (2 * slip + COMMISSION) / 100,
            'lots': [str(lots) for _, lots in possible],
            'best_direction_net_usd': str(max(net for net, _ in possible))}


def main():
    if RESULT.exists():
        raise FileExistsError('This one-window audit already has a receipt')
    rules = profile()
    known = {item['archive']: item for item in json.loads(MANIFEST.read_text()) if item['pair'] == 'EURUSD'}
    with gzip.open(WINDOWS, 'rt', encoding='utf-8') as file:
        saved = {row['date']: 'stress' in row['trades'].get(SAVED_PROFILE, {})
                 for row in map(json.loads, file)}
    news, bounds = sealed_news(NEWS)
    block_rows, sources = {}, []
    for block, (year, months) in BLOCKS.items():
        rows = block_rows[block] = []
        for month in months:
            prefix = f'{year}-{month:02}-'
            name = f'EURUSD_{year}{month:02}.zip'
            path = WORK / 'go-x20/work/quotes' / name
            if digest(path) != known[name]['sha256']:
                raise ValueError(f'Archive changed: {name}')
            tape, record = load_month(path, year, month)
            if record['sha256'] != known[name]['sha256']:
                raise ValueError(f'Archive changed during read: {name}')
            sources.append(record)
            for label in sorted(day for day in saved if day.startswith(prefix)):
                rows.append({'date': label, 'old_window_present': saved[label],
                             **inspect_day(date.fromisoformat(label), tape, news, bounds, rules)})
            print(name, flush=True)
    if len(saved) != sum(map(len, block_rows.values())):
        raise ValueError('Unexpected dates in the saved development calendar')

    stats, frequency = {}, {}
    for block, rows in block_rows.items():
        usable = [r for r in rows if r['status'] == 'executable']
        gains = [Decimal(r['best_direction_net_usd']) for r in usable]
        if not gains:
            raise ValueError(f'No executable dates in {block}')
        count = len(gains)
        frequency[block] = Fraction(count, len(rows))
        best_net = sum(gains)
        skip_net = sum(max(gain, Decimal(0)) for gain in gains)
        stats[block] = {'weekdays': len(rows), 'legacy_stress_window_count': sum(r['old_window_present'] for r in rows),
                        'executable': count, 'positive_best_direction_dates': sum(g > 0 for g in gains),
                        'mean_abs_midpoint_pips': sum(r['absolute_midpoint_pips'] for r in usable) / count,
                        'mean_stress_cost_pips': sum(r['stress_cost_pips'] for r in usable) / count,
                        'lots_seen': sorted({lots for r in usable for lots in r['lots']}),
                        'best_net_trade_every_date_usd': str(best_net / count),
                        'best_net_with_perfect_skips_per_executable_date_usd': str(skip_net / count),
                        'best_net_with_perfect_skips_in_block_usd': str(skip_net),
                        'best_net_with_perfect_skips_per_180_weekdays_at_block_pace_usd': str(
                            skip_net * 180 / len(rows)),
                        'exclusions': dict(Counter(r['status'] for r in rows if r['status'] != 'executable'))}
    slower = min(frequency, key=frequency.get)
    projected = int(180 * frequency[slower])
    target = Decimal(rules['phase_targets_usd']['phase1'])
    for row in stats.values():
        payoff = Decimal(row['best_net_with_perfect_skips_per_executable_date_usd']) * projected
        row['best_net_at_slower_180_weekday_pace_usd'] = str(payoff)
        row['payoff_pass'] = payoff >= target
    report = {'window_london': '15:00–16:30', 'reference_saved_profile': SAVED_PROFILE,
              'slower_block': slower, 'projected_dates_in_180_weekdays': projected,
              'hurdle_usd_per_executable_date': str(target / projected),
              'both_blocks_payoff_pass': all(row['payoff_pass'] for row in stats.values()),
              'blocks': stats, 'rows': block_rows, 'quote_sources': sources,
              'input_sha256': {path.name: digest(path) for path in (WINDOWS, MANIFEST, NEWS, PROFILE)},
              'account_method': 'Unconstrained perfect direction and skips, with flat-account pre-order and fill sizing.',
              'directional_replay_run': False, 'holdout_opened': False, 'live_trading': False}
    profile()
    save_receipt(RESULT, report)
    print(json.dumps({k: v for k, v in report.items() if k not in ('rows', 'quote_sources', 'input_sha256')}, indent=2))


if __name__ == '__main__':
    main()
