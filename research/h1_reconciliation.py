"""Compare frozen native and handoff H1 ledgers without publishing trade rows."""
import argparse
from collections import Counter
from datetime import datetime, time, timedelta
from decimal import Decimal as D
from hashlib import sha256
import json
from pathlib import Path

from research.h1_local_hours import PIP, SYMBOLS, YEARS, pinned, read_bars


def check(condition, message):
    if not condition:
        raise ValueError(message)


def normalized(row):
    return {key: datetime.fromisoformat(value).isoformat()
            if key in ('entry', 'exit', 'first_protection_breach') and value else value
            for key, value in row.items()}


def reconcile(native, independent, bars, hashes, source_audit):
    check(native['archive_sha256'] == independent['source_sha256'] == source_audit['archive_sha256'],
          'source hashes differ')
    check(native['member_hashes'] == hashes, 'native member hashes differ')
    inventory = {}
    for symbol in SYMBOLS:
        for year in YEARS:
            key = f'{symbol}/H1/{year}.json.gz'
            points = [bar for ts, bar in bars[symbol].items() if ts.year == year]
            expected = independent['member_inventory'][key]
            inspected = source_audit['members'][key]
            check(len(points) == expected['bars'] == inspected['rows'] and
                  hashes[key] == expected['sha256'] == inspected['gz_sha256'],
                  f'member count or digest mismatch: {key}')
            check(all(b.bid_open < b.ask_open and b.bid_close < b.ask_close for b in points),
                  f'invalid spread: {key}')
            inventory[key] = dict(bars=len(points), sha256=hashes[key])
    check(set(native['scenarios']) == set(independent['scenarios']) and len(native['scenarios']) == 8,
          'scenario set differs')
    scenarios = {}
    for name, actual in native['scenarios'].items():
        reference = independent['scenarios'][name]
        check(len(actual['trades']) == len(reference['trades']), f'trade count differs: {name}')
        for index, (trade, other) in enumerate(zip(actual['trades'], reference['trades'])):
            check(normalized(trade) == normalized(other), f'trade row differs: {name} row {index + 1}')
        check(actual['rejected'] == reference['rejected'], f'rejection counts differ: {name}')
        check(normalized(actual['metrics']) == normalized(reference['metrics']), f'metrics differ: {name}')
        for year, metrics in actual['annual'].items():
            check(all(value == reference['annual'][year][key] for key, value in metrics.items()),
                  f'annual metrics differ: {name} {year}')
        check(len(actual['trades']) + sum(actual['rejected'].values()) ==
              actual['metrics']['scheduled_signals'], f'signal counts do not reconcile: {name}')
        accepted = Counter()
        peak_equity = equity = D(5000)
        previous_exit = ''
        max_notional = D(0)
        losses_by_day = Counter()
        slip = 2 if name.startswith('True/') else 1
        commission = D('.20') if slip == 2 else D('.10')
        for trade in actual['trades']:
            symbol, side = trade['symbol'], trade['side']
            check(previous_exit < trade['entry'] < trade['exit'], f'exposure overlap: {name}')
            previous_exit = trade['exit']
            accepted[symbol] += 1
            entry_time = datetime.fromisoformat(trade['entry'])
            entry = bars[symbol][entry_time]
            day = entry_time.date() - timedelta(days=entry_time.time() < time(17))
            check(D(trade['entry_spread_pips']) == (entry.ask_open - entry.bid_open) / PIP[symbol],
                  f'entry spread mismatch: {name}')
            price = (entry.ask_open if side == 1 else entry.bid_open) + side * slip * PIP[symbol]
            notional = max(price, entry.ask_open) * 1000 if symbol == 'AUDUSD' else D(1000)
            check(notional <= 1000 and D(trade['reserve_usd']) <= min(D('12.50'), equity * D('.0025'), equity - 4850, 50 - losses_by_day[day]),
                  f'entry exceeded risk ceiling: {name}')
            max_notional = max(max_notional, notional)
            losses_by_day[day] += max(D(0), -D(trade['pnl_usd']))
            equity += D(trade['pnl_usd'])
            check(equity == D(trade['equity_usd']), f'equity mismatch: {name}')
            peak_equity = max(equity, peak_equity)
        check(accepted == reference['trades_by_symbol'], f'accepted symbols differ: {name}')
        scenarios[name] = dict(metrics=normalized(actual['metrics']), annual=actual['annual'],
                               rejected=actual['rejected'], accepted_by_symbol=dict(accepted),
                               maximum_accepted_notional_usd=max_notional,
                               modeled_commission_usd=commission * len(actual['trades']),
                               peak_closed_equity_usd=peak_equity,
                               final_close=datetime.fromisoformat(previous_exit).isoformat() if previous_exit else None)
    return dict(status='reject_under_provisional_costs' if native['development_screen'] == 'reject'
                else 'native_screen_pass_provisional', source_members=inventory,
                source_row_count=sum(row['bars'] for row in inventory.values()), scenarios=scenarios)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('handoff', type=Path)
    parser.add_argument('native', type=Path)
    args = parser.parse_args()
    inputs = {name: (args.handoff / name).read_bytes() for name in (
        'independent_8_scenario_results.json', 'source_audit.json',
        'h1_source_derived_calendar_DEV_ONLY.json', 'h1_terms_PROVISIONAL_NOT_BROKER.json')}
    native_raw = args.native.read_bytes()
    native = json.loads(native_raw)
    calendar = inputs['h1_source_derived_calendar_DEV_ONLY.json']
    check(native['clock_calendar_sha256'] == sha256(calendar).hexdigest(),
          'calendar differs from native run')
    check(native['terms_sha256'] == sha256(inputs['h1_terms_PROVISIONAL_NOT_BROKER.json']).hexdigest(),
          'terms differ from native run')
    bars, hashes = read_bars(pinned(args.archive, native['archive_sha256']),
                             json.loads(calendar)['expected_hours'])
    result = reconcile(native, json.loads(inputs['independent_8_scenario_results.json']),
                       bars, hashes, json.loads(inputs['source_audit.json']))
    result['input_sha256'] = {name: sha256(data).hexdigest() for name, data in inputs.items()}
    result['native_sha256'] = sha256(native_raw).hexdigest()
    result['archive_sha256'] = native['archive_sha256']
    result['prereg_sha256'] = native['prereg_sha256']
    print(json.dumps(result, default=str, sort_keys=True, indent=2))


if __name__ == '__main__':
    main()
