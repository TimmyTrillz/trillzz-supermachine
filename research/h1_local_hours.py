"""Pinned, clock-evidenced H1 development replay. No broker connectivity."""
import argparse
from collections import Counter
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta, time
from decimal import Decimal as D
import gzip
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from zoneinfo import ZoneInfo

from research.audusd_d1 import metrics
from research.durable_loss import DurableLossStore

SPEC = Path(__file__).with_name('h1_local_hours_preregistration.json')
HOUR = timedelta(hours=1)
SYMBOLS = ('AUDUSD', 'USDJPY', 'USDCHF')
YEARS = range(2017, 2021)
PIP = dict(AUDUSD=D('.0001'), USDJPY=D('.01'), USDCHF=D('.0001'))


@dataclass(frozen=True)
class Bar:
    ts: datetime
    bid_open: D
    bid_low: D
    bid_close: D
    ask_open: D
    ask_high: D
    ask_close: D


def pinned(path, expected):
    raw = Path(path).read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError('input checksum mismatch')
    return raw


def read_bars(raw, expected_hours):
    members = {f'{symbol}/H1/{year}.json.gz': (symbol, year)
               for symbol in SYMBOLS for year in YEARS}
    bars = {symbol: {} for symbol in SYMBOLS}
    member_hashes = {}
    with ZipFile(BytesIO(raw)) as archive:
        if sorted(archive.namelist()) != sorted([*members, 'manifest.json']):
            raise ValueError('expected exactly 12 H1 development members and a manifest')
        manifest = json.loads(archive.read('manifest.json'))
        if (manifest['source'] != 'https://evtradelabs.com/data' or not manifest['license'].strip()
                or manifest['failed']):
            raise ValueError('source manifest is incomplete')
        declared = {item['key']: (item['symbol'], item['year']) for item in manifest['files']
                    if item['tf'] == 'H1'}
        if declared != members or len(manifest['files']) != 12:
            raise ValueError('source manifest member mismatch')
        for name, (symbol, year) in members.items():
            member = archive.read(name)
            member_hashes[name] = sha256(member).hexdigest()
            records = json.loads(gzip.decompress(member), parse_float=D)
            last = None
            if not records:
                raise ValueError(f'empty H1 member: {name}')
            for row in records:
                key = row['ts']
                if type(key) is not int or key % 3600 or (last is not None and key <= last):
                    raise ValueError(f'non-chronological or off-grid timestamp: {name}')
                ts = datetime.fromtimestamp(key, UTC)
                if ts.year != year:
                    raise ValueError(f'out-of-scope year: {name}')
                last = key
                o, h, low, c, ao, ah, al, ac = (D(row[k]) for k in
                                               ('o', 'h', 'l', 'c', 'ao', 'ah', 'al', 'ac'))
                if (not all(p.is_finite() and p > 0 for p in (o,h,low,c,ao,ah,al,ac))
                        or not (low <= min(o,c) <= max(o,c) <= h and al <= min(ao,ac) <= max(ao,ac) <= ah)):
                    raise ValueError(f'invalid side OHLC: {name}')
                bars[symbol][ts] = Bar(ts, o, low, c, ao, ah, ac)
    for symbol, points in bars.items():
        if [int(ts.timestamp()) for ts in points] != expected_hours[symbol]:
            raise ValueError(f'input hours disagree with archived session calendar: {symbol}')
    return bars, member_hashes


def risk_day(ts, zone, reset):
    wall = ts.astimezone(zone)
    return wall.date() - timedelta(days=wall.time() < reset)


def usd_pnl(symbol, quote_pnl, bid, ask):
    if symbol == 'AUDUSD':
        return quote_pnl
    if bid <= 0 or ask <= bid:
        raise ValueError('missing valid USD conversion quote')
    return quote_pnl / (ask if quote_pnl >= 0 else bid)


def reserve_usd(symbol, entry, direction, bid, slip, commission):
    pip = PIP[symbol]
    # For USD-base pairs, stress the conversion bid downward as well as the stop.
    stressed_bid = min(bid, entry + (-40 if direction == 1 else 0) * pip) - (20 + slip) * pip
    loss = (40 + 20 + slip) * pip * 1000
    if symbol != 'AUDUSD':
        if stressed_bid <= 0:
            raise ValueError('invalid stressed conversion')
        loss /= stressed_bid
    return loss + commission


def exit_trade(symbol, future, direction, trigger, slip, adverse):
    pip = PIP[symbol]
    for bar in future:
        if not (bar.bid_open < bar.ask_open and bar.bid_close < bar.ask_close):
            raise ValueError('invalid positive spread while exposure is open')
        side_open = bar.bid_open if direction == 1 else bar.ask_open
        extreme = bar.bid_low if direction == 1 else bar.ask_high
        if direction * (extreme - trigger) <= 0:
            stop = extreme if adverse else (min(side_open, trigger) if direction == 1 else max(side_open, trigger))
            # The sampled adverse price may occur before the hourly close; use a
            # conservative conversion envelope rather than synchronized liquidity.
            low_bid = bar.bid_low
            high_ask = bar.ask_high
            return stop - direction * slip * pip, bar.ts + HOUR, low_bid, high_ask, 'stop_hour'
    last = future[-1]
    close = last.bid_close if direction == 1 else last.ask_close
    return close - direction * slip * pip, last.ts + HOUR, last.bid_close, last.ask_close, 'window_close'


def run(bars, terms, spec, *, stress, adverse, reversal):
    zone = ZoneInfo(terms['risk_timezone'])
    reset = time.fromisoformat(terms['reset_local'])
    if reset.tzinfo is not None:
        raise ValueError('expected local reset time')
    matrix = []
    for rank, symbol in enumerate(SYMBOLS):
        local_zone, direction = spec['sides'][symbol]
        local_zone = ZoneInfo(local_zone)
        for ts in bars[symbol]:
            local = ts.astimezone(local_zone)
            if local.weekday() < 5 and local.hour == 9 and local.minute == 0:
                matrix.append((ts, rank, symbol, -direction if reversal else direction))
    trades, rejected = [], Counter()
    slip = 2 if stress else 1
    next_entry_after = None
    with TemporaryDirectory() as directory:
        store = DurableLossStore.initialize(Path(directory) / 'risk.sqlite', 'H1')
        for ts, _, symbol, direction in sorted(matrix):
            if next_entry_after is not None and ts <= next_entry_after:
                rejected['overlap'] += 1
                continue
            day = risk_day(ts, zone, reset)
            if risk_day(ts + 3 * HOUR, zone, reset) != day:
                rejected['broker_reset_window'] += 1
                continue
            bar = bars[symbol][ts]
            if bar.bid_open >= bar.ask_open:
                rejected['invalid_entry_spread'] += 1
                continue
            pip = PIP[symbol]
            price = (bar.ask_open if direction == 1 else bar.bid_open) + direction * slip * pip
            trigger = price - direction * 40 * pip
            opposite = bar.bid_open if direction == 1 else bar.ask_open
            if direction * (opposite - trigger) <= 0:
                rejected['stop_at_open'] += 1
                continue
            commission = D(terms['round_trip_commission_usd_per_1000'][symbol]) * (2 if stress else 1)
            reserve = reserve_usd(symbol, price, direction, bar.bid_open, slip, commission)
            notional = max(price, bar.ask_open) * 1000 if symbol == 'AUDUSD' else D(1000)
            with store.mutation() as account:
                if account.halted:
                    rejected['halted'] += 1
                    continue
                try:
                    margin = D(terms['margin_usd_per_1000'][symbol])
                    if margin > account.equity:
                        rejected['margin'] += 1
                        continue
                    account.admit(day, reserve, notional)
                except ValueError:
                    rejected['risk_budget'] += 1
                    continue
                try:
                    future = [bars[symbol][ts + i * HOUR] for i in range(3)]
                except KeyError as exc:
                    raise ValueError(f'missing held H1 bar: {symbol} {ts}') from exc
                price_out, next_entry_after, bid, ask, reason = exit_trade(
                    symbol, future, direction, trigger, slip, adverse)
                pnl = usd_pnl(symbol, direction * (price_out - price) * 1000, bid, ask) - commission
                flags = account.settle(pnl, day)
                trades.append(dict(entry=ts, exit=next_entry_after, symbol=symbol, side=direction,
                                   reserve_usd=reserve, pnl_usd=pnl, equity_usd=account.equity,
                                   entry_spread_pips=(bar.ask_open-bar.bid_open)/pip,
                                   execution=reason, breach=flags))
    summary = metrics(trades)
    summary['win_rate'] = (D(sum(t['pnl_usd'] > 0 for t in trades)) / len(trades) if trades else None)
    summary['hit_target'] = any(t['equity_usd'] >= 5400 for t in trades)
    summary['breached_floor'] = any(t['equity_usd'] < 4850 for t in trades)
    summary['target_before_floor'] = next(
        ('target' if t['equity_usd'] >= 5400 else 'floor' for t in trades
         if t['equity_usd'] >= 5400 or t['equity_usd'] < 4850), 'neither')
    summary['first_protection_breach'] = next((t['exit'] for t in trades if t['breach']), None)
    summary['scheduled_signals'] = len(matrix)
    return dict(metrics=summary, annual={str(y): metrics([t for t in trades if t['entry'].year == y])
                                         for y in YEARS}, rejected=dict(rejected), trades=trades)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('archive', 'archive_sha256', 'clock_calendar', 'clock_calendar_sha256',
                 'terms', 'terms_sha256'):
        parser.add_argument(name)
    args = parser.parse_args()
    spec = json.loads(SPEC.read_bytes())
    coverage = json.loads(pinned(args.clock_calendar, args.clock_calendar_sha256))
    terms = json.loads(pinned(args.terms, args.terms_sha256))
    if (coverage['source'] != 'EV Trading Labs' or coverage['timestamp_convention'] != 'UTC hour open'
            or not coverage['provenance'].strip()):
        raise ValueError('independently evidenced EV clock and hour coverage required')
    if terms['account_currency'] != 'USD' or not terms['provenance'].strip() or any(
        terms['minimum_base_units'][symbol] != 1000
        or not (D(0) <= D(terms['round_trip_commission_usd_per_1000'][symbol]) < D('Infinity'))
        or not (D(0) < D(terms['margin_usd_per_1000'][symbol]) < D('Infinity'))
        for symbol in SYMBOLS
    ):
        raise ValueError('documented USD account, minimum base units and commission required')
    bars, hashes = read_bars(pinned(args.archive, args.archive_sha256), coverage['expected_hours'])
    scenarios = {f'{stress}/{adverse}/{reversal}': run(bars, terms, spec, stress=stress,
                  adverse=adverse, reversal=reversal)
                 for stress in (False, True) for adverse in (False, True) for reversal in (False, True)}
    ordinary = scenarios['False/True/False']
    early = metrics([t for t in ordinary['trades'] if t['entry'].year <= 2019])
    late = ordinary['annual']['2020']
    stressed = scenarios['True/True/False']
    passes = all((m['expectancy_usd'] or D(0)) > 0 for m in (early, late, stressed['metrics']))
    passes &= not any(s['metrics']['first_protection_breach'] for s in (ordinary, stressed))
    print(json.dumps(dict(development_screen='pass' if passes else 'reject', scenarios=scenarios, member_hashes=hashes, archive_sha256=args.archive_sha256,
                          clock_calendar_sha256=args.clock_calendar_sha256, terms_sha256=args.terms_sha256,
                          prereg_sha256=sha256(SPEC.read_bytes()).hexdigest()),
                     default=str, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
