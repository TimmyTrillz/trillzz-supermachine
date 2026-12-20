"""Audit ledger arithmetic and package reproducibility evidence for the frozen study."""
import argparse
from collections import defaultdict
from datetime import datetime, time, timedelta
from decimal import Decimal as D, ROUND_CEILING, ROUND_FLOOR
import hashlib
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile
from zoneinfo import ZoneInfo

from backtest_offline import json_value


FREEZE = 'c58275829ceb3016e2bbf8de2d3af47cfaba4197'
INPUTS = ('base.json', 'rates.csv', 'credit.csv', 'bis.zip')
NEW_YORK = ZoneInfo('America/New_York')


def fingerprint(path):
    with path.open('rb') as source:
        return {'sha256': hashlib.file_digest(source, 'sha256').hexdigest(),
                'bytes': path.stat().st_size}


def expected_fill(quote, buy, tick, slip):
    raw, rounding, sign = ('ask', ROUND_CEILING, 1) if buy else ('bid', ROUND_FLOOR, -1)
    return ((D(quote[raw]) / tick).to_integral_value(rounding=rounding) + sign * slip) * tick


def expected_nights(entry, exit_at):
    day = entry.astimezone(NEW_YORK).date()
    nights = 0
    while day <= exit_at.astimezone(NEW_YORK).date():
        if day.weekday() < 5 and entry < datetime.combine(day, time(17), NEW_YORK) <= exit_at:
            nights += 3 if day.weekday() == 2 else 1
        day += timedelta(days=1)
    return nights


def verify_run(run, stress, config, decisions, *, fixed):
    money = peak = low = D(5000)
    drawdown = D(0)
    previous_exit = ''
    by_session = defaultdict(lambda: D(0))
    earlier = D(0)
    quick_profit = wins = D(0)
    for trade in run['trades']:
        entry, exit_quote, signal = trade['entry_quote'], trade['exit_quote'], trade['signal']
        symbol = signal['symbol']
        key = (signal['time'], signal['strategy'], symbol, signal['action'], D(signal['stop']))
        if key not in decisions:
            raise ValueError(f"fill missing from reproduced decision schedule: {key}")
        if not previous_exit <= entry['time'] <= exit_quote['time']:
            raise ValueError("these fills overlap or are out of order")
        previous_exit = exit_quote['time']
        lots = D(trade['lots'])
        market = config['markets'][symbol]
        multiplier = 2 if stress else 1
        units = D(market['contract']['units_per_lot'])
        tick = D(market['contract']['tick_size'])
        slip = market['costs']['slip_ticks'] * multiplier
        commission = D(market['costs']['commission_per_side_per_lot']) * multiplier
        buy = signal['action'] == 'buy'
        if (expected_fill(entry, buy, tick, slip) != D(trade['entry_price'])
            or expected_fill(exit_quote, not buy, tick, slip) != D(trade['exit_price'])):
            raise ValueError("bid/ask and modeled slippage differ from ledger fills")
        notional = lots * units * (D(1) if symbol.startswith('USD') else D(entry['ask']))
        if notional > (1000 if fixed else 4000):
            raise ValueError("entry exceeds modeled notional")
        change = D(trade['exit_price']) - D(trade['entry_price'])
        change = change if signal['action'] == 'buy' else -change
        if symbol.startswith('USD'):
            change /= D(exit_quote['ask' if change >= 0 else 'bid'])
        entry_at = datetime.fromisoformat(entry['time'])
        exit_at = datetime.fromisoformat(exit_quote['time'])
        financing = expected_nights(entry_at, exit_at) * 2 * commission * lots
        if financing != D(trade['modeled_financing']):
            raise ValueError("modeled rollover differs from ledger")
        net = (change * units - 2 * commission) * lots - financing
        if abs(net - D(trade['net_pnl'])) > D('1e-20'):
            raise ValueError("trade P&L differs from ledger")
        money += net
        peak, low = max(peak, money), min(low, money)
        drawdown = max(drawdown, peak - money)
        by_session[exit_quote['time'][:10]] += net
        if entry['time'][:10] < '2023-10-01':
            earlier += net
        if net > 0:
            seconds = (exit_at - entry_at).total_seconds()
            wins += net
            if seconds <= 30:
                quick_profit += net
    if abs(money - D(run['ending_realized_equity'])) > D('1e-19'):
        raise ValueError("terminal equity differs from ledger")
    best = sorted((net for net in by_session.values() if net > 0), reverse=True)[:3]
    return dict(trades=len(run['trades']), exit_sessions=len(by_session), realized_peak=peak,
                realized_low=low, final_equity=money, closed_trade_drawdown=drawdown,
                net_after_removing_best_three_utc_exit_sessions=money - 5000 - sum(best),
                best_sessions_removed=len(best), net_earlier=earlier,
                net_later=money - 5000 - earlier, quick_strike_profit_share=quick_profit / wins if wins else None,
                unclosed_position=run['open_position'], phase_one_screen=run['phase_one_hit'],
                phase_two_screen=run['phase_two_hit'])


def encode(value):
    return json.dumps(value, default=json_value, indent=2) + '\n'


def package(data, output):
    result = json.loads((data / 'results.json').read_bytes())
    causal = json.loads((data / 'causality.json').read_bytes())
    if result['source_sha256'] != causal['source_sha256']:
        raise ValueError("the prefix auditor did not use the frozen run's quote files")
    decisions = {(s['time'], s['strategy'], s['symbol'], s['action'], D(s['stop']))
                 for s in causal['schedule'] if s['action'] != 'close'}
    config = json.loads((data / 'base.json').read_bytes())
    reports = {}
    for strategy, sizes in result['runs'].items():
        reports[strategy] = {}
        for size, profiles in sizes.items():
            reports[strategy][size] = {
                profile: verify_run(run, profile == 'stress', config, decisions,
                                    fixed=size == 'fixed') for profile, run in profiles.items()
            }
    manifest = {
        'freeze_commit': FREEZE,
        'eligibility': 'Provisional only. Fixed $1,000 cap is the approved research baseline.',
        'date_range_utc': ['2021-10-01', '2026-09-30'],
        'quotes': {f'{symbol}.csv': {'sha256': digest,
                                    'bytes': (data / f'{symbol}.csv').stat().st_size}
                   for symbol, digest in result['source_sha256'].items()},
        'raw_quote_source': 'https://www.histdata.com/download-free-forex-historical-data/',
        'sources': {'bis': 'https://data.bis.org/topics/CBPOL/data',
                    'credit': 'https://fred.stlouisfed.org/series/BAA10Y'},
        'bundled_inputs': {file: fingerprint(data / file) for file in INPUTS},
        'ledger': fingerprint(data / 'results.json'),
        'causality': fingerprint(data / 'causality.json'),
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.with_suffix('.manifest.json').write_text(encode(manifest), encoding='utf-8')
    output.with_suffix('.metrics.json').write_text(encode(reports), encoding='utf-8')
    with ZipFile(output, 'w', compression=ZIP_DEFLATED) as archive:
        archive.writestr('manifest.json', encode(manifest))
        archive.writestr('metrics.json', encode(reports))
        for file in (*INPUTS, 'results.json', 'causality.json', 'prepare.py',
                     'extract_rates.py', 'fetch.ps1'):
            archive.write(data / file, arcname=file)
    with ZipFile(output) as archive:
        if archive.testzip() is not None:
            raise ValueError("the evidence archive failed CRC validation")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('data', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    package(args.data, args.output)
