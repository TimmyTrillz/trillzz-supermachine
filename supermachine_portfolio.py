"""Screen and replay the registered SUPERMACHINE hypotheses on HistData quotes."""
import argparse
from collections import defaultdict
from datetime import UTC, date, datetime, time, timedelta
from functools import lru_cache
from hashlib import file_digest
import heapq
from io import BytesIO
import json
from pathlib import Path
import re
from statistics import median
from zipfile import ZipFile

from audited_replay import AuditedReplay
from backtest_offline import json_value, replay_settings
from decimal import ROUND_CEILING, ROUND_FLOOR
from execution_offline import D, Quote, market_price
from itertools import groupby, repeat
from nzd_weekly_trend import rollovers
from portfolio_replay import NamedSignal


PAIRS = ('USDCHF', 'USDJPY', 'USDCAD')
CHANNEL_PAIRS = ('USDMXN', 'USDZAR', 'USDNOK')
NAMES = ('continuation', 'dislocation')
DEV = ('202110',)
COMPARISON = ('202607', '202608', '202609')
MARKS = (b'0659', b'1009')  # HistData's fixed UTC-05:00 clock
ENTRY = b' 101000100'
LAST_ENTRY = b' 101030000'
CLOSE = b' 140000100'


class Archives:
    def __init__(self, directory):
        self.paths = {}
        self.hashes = {}
        for subdir in ('five-year', 'four-year', 'four-year/late-zar-25', 'four-year/late-zar-26',
                       'multi-year', 'long-study', 'weekend-gap', 'london-pilot'):
            for path in sorted((directory / subdir).glob('histdata-*.zip')):
                self.paths.setdefault(path.name, path)

    def read(self, symbol, month):
        name = f'histdata-{symbol.lower()}-{month}.zip'
        path = self.paths[name]
        with path.open('rb') as raw:
            digest = file_digest(raw, 'sha256').hexdigest()
        if self.hashes.setdefault(name, digest) != digest:
            raise ValueError(f"archive changed: {name}")
        with ZipFile(path) as archive:
            return archive.read(f'DAT_ASCII_{symbol}_T_{month}.csv')


def quote_rows(data, prefix):
    pattern = re.compile(rb'(?m)^(' + prefix + rb'[0-9]+),([0-9.]+),([0-9.]+),')
    for match in pattern.finditer(data):
        stamp, bid, ask = match.groups()
        bid, ask = D(bid.decode()), D(ask.decode())
        if D(0) < bid < ask:
            yield stamp, bid, ask


def features(data):
    pairs = [{}, {}]
    for stamp, bid, ask in quote_rows(data, rb'[0-9]{8} (?:0659|1009)'):
        mid = (bid + ask) / 2
        if ask - bid <= mid * D('.0003'):
            marks = pairs[MARKS.index(stamp[9:13])]
            old = marks.get(stamp[:8])
            if old is None or stamp >= old[0]:
                marks[stamp[:8]] = stamp, bid, ask
    return pairs


def audited_features(data):
    observed = features(data)
    for index, minute in enumerate(MARKS):
        # Remove every quote at or beyond this decision's cutoff. Older rows
        # outside its one-minute freshness window are irrelevant to the mark.
        prefix = b''.join(match[0] for match in re.finditer(
            rb'(?m)^[0-9]{8} ' + minute + rb'[0-9]{5},[^\r\n]+\r?\n', data))
        if features(prefix)[index] != observed[index]:
            raise ValueError("decision marks changed after quote truncation")
    return observed


def choices(moves):
    orders = {}
    if min(moves.values()) >= D('.001') or max(moves.values()) <= D('-.001'):
        symbol = min(moves, key=lambda pair: (-abs(moves[pair]), pair))
        orders['continuation'] = symbol, 'buy' if moves[symbol] > 0 else 'sell'
    middle = median(moves.values())
    stretched = {sym: move - middle for sym, move in moves.items()
                 if abs(move - middle) >= D('.0025') and move * (move - middle) > 0}
    if stretched:
        symbol = min(stretched, key=lambda pair: (-abs(stretched[pair]), pair))
        orders['dislocation'] = symbol, 'sell' if stretched[symbol] > 0 else 'buy'
    return orders


def signal_days(archives, months):
    dates = set()
    decisions = {}
    for month in months:
        features_by_pair = {symbol: audited_features(archives.read(symbol, month)) for symbol in PAIRS}
        common = set.intersection(*(set(mark) for windows in features_by_pair.values()
                                    for mark in windows))
        for stamp in sorted(common):
            day = date.fromisoformat(stamp.decode())
            if day.weekday() >= 5:
                continue
            dates.add(day)
            moves = {}
            for symbol, (start, end) in features_by_pair.items():
                a, b = start[stamp], end[stamp]
                if not (a[0] < stamp + b' 070000000' and b[0] < stamp + ENTRY):
                    raise ValueError("feature timestamp is outside the causal prefix")
                moves[symbol] = (b[1] + b[2]) / (a[1] + a[2]) - 1
            decisions[day] = [(name, symbol, side, *features_by_pair[symbol][1][stamp][1:])
                              for name, (symbol, side) in choices(moves).items()]
    return dates, decisions


@lru_cache(maxsize=150)
def utc_mark(day):
    return datetime.combine(date.fromisoformat(day.decode()), time(5), UTC)


def at(stamp):
    h, m, s, ms = (int(stamp[a:b]) for a, b in ((9, 11), (11, 13), (13, 15), (15, 18)))
    return utc_mark(stamp[:8]) + timedelta(hours=h, minutes=m, seconds=s, milliseconds=ms)


def day_quotes(data, day):
    stamp = day.strftime('%Y%m%d').encode()
    start = stamp + b' 100900000'
    stop = stamp + CLOSE
    rows = sorted((row for row in quote_rows(data, stamp + rb' (?:10|11|12|13|14|15|16|17|18)[0-9]{2}')
                   if row[0] >= start), key=lambda q: q[0])
    for index, row in enumerate(rows):
        if row[0] >= stop:
            return rows[:index + 1]
    raise ValueError(f"{day} has no positive-spread exit quote")


def settings(config, stress=False, symbols=PAIRS):
    markets = {}
    for symbol in symbols:
        market = dict(config['markets'][symbol], symbol=symbol, account_currency='USD')
        if stress:
            costs = market['costs']
            market['costs'] = dict(costs, slip_ticks=2 * costs['slip_ticks'],
                                   commission_per_side_per_lot=str(2 * D(costs['commission_per_side_per_lot'])))
        markets[symbol] = replay_settings(json.dumps(market).encode())
    return markets


def channel_plans(archives, months, *, development):
    raw_marks = {pair: {} for pair in CHANNEL_PAIRS}
    for month in months:
        for pair in CHANNEL_PAIRS:
            raw_marks[pair].update(audited_features(archives.read(pair, month))[1])
    first = date(int(months[0][:4]), int(months[0][4:]), 1)
    last_month = date(int(months[-1][:4]), int(months[-1][4:]), 28)
    end = (last_month + timedelta(days=4)).replace(day=1)
    dates = [first + timedelta(days=i) for i in range((end - first).days)
             if (first + timedelta(days=i)).weekday() < 5]
    future = []
    for i in range(7):
        day = end + timedelta(days=i)
        if day.weekday() < 5:
            future.append(day)
    plans = []
    for index in range(4, len(dates) if development else len(dates) - 2):
        day = dates[index]
        key = day.strftime('%Y%m%d').encode()
        choices = []
        for pair, marks in raw_marks.items():
            history = [marks.get(d.strftime('%Y%m%d').encode()) for d in dates[index - 4:index]]
            if key not in marks or any(mark is None for mark in history):
                continue
            mids = [(bid + ask) / 2 for _, bid, ask in history]
            _, bid, ask = marks[key]
            current = (bid + ask) / 2
            upper, lower = max(mids), min(mids)
            up, down = current / upper - 1, 1 - current / lower
            if up >= D('.002'):
                choices.append((up, pair, 'buy', bid, ask))
            elif down >= D('.002'):
                choices.append((down, pair, 'sell', bid, ask))
        if choices:
            score, pair, side, bid, ask = min(choices, key=lambda item: (-item[0], item[1]))
            exit_at = (dates + future)[index + 2]
            plans.append(dict(date=day, exit_date=exit_at, symbol=pair, side=side,
                              displacement=score, bid=bid, ask=ask))
    return dates, plans


def channel_capacity(archives, config):
    months = ('202110', '202111')
    dates, plans = channel_plans(archives, months, development=True)
    markets = settings(config, stress=True, symbols=CHANNEL_PAIRS)
    windows = {}
    by_month = defaultdict(list)
    for index, plan in enumerate(plans):
        start, end = plan['date'], plan['exit_date']
        low = start.strftime('%Y%m%d').encode() + ENTRY
        high = end.strftime('%Y%m%d').encode() + b' 103500000'
        windows[index] = []
        for month in {start.strftime('%Y%m'), end.strftime('%Y%m')}:
            by_month[plan['symbol'], month].append((index, low, high))
    for (symbol, month), items in by_month.items():
        data = archives.read(symbol, month)
        wanted = set()
        for _, low, high in items:
            a, b = date.fromisoformat(low[:8].decode()), date.fromisoformat(high[:8].decode())
            wanted.update((a + timedelta(days=i)).strftime('%Y%m%d').encode()
                          for i in range((b - a).days + 1))
        pattern = rb'(?:' + b'|'.join(sorted(wanted)) + rb') '
        for row in quote_rows(data, pattern):
            for index, low, high in items:
                if low <= row[0] <= high:
                    windows[index].append(row)
    details = []
    incomplete = 0
    for index, plan in enumerate(plans):
        rows = windows.pop(index)
        start, end = plan['date'].strftime('%Y%m%d').encode(), plan['exit_date'].strftime('%Y%m%d').encode()
        covered = (any(row[0] <= start + LAST_ENTRY for row in rows)
                   and any(row[0] >= end + b' 103000100' for row in rows))
        bound = opportunity(rows, plan['symbol'], plan['side'], markets, plan['date']) if covered else None
        incomplete += not covered
        details.append({**plan, 'date': plan['date'].isoformat(), 'exit_date': plan['exit_date'].isoformat(),
                        'optimistic_net': bound})
    bound = sum((d['optimistic_net'] or D(0) for d in details), D(0)) * 252 / len(dates)
    return dict(decision_weekdays=len(dates), signals=len(plans), incomplete_windows=incomplete,
                favorable_stress_usd_252=bound, pass_screen=not incomplete and len(plans) >= 8 and bound >= 400,
                windows=details, archive_sha256=dict(archives.hashes))


def opportunity(rows, symbol, side, markets, day):
    _, contract, costs, lots, *_ = markets[symbol]
    stamp = day.strftime('%Y%m%d').encode()
    opened = [row for row in rows if stamp + ENTRY <= row[0] <= stamp + LAST_ENTRY]
    held = [row for row in rows if row[0] >= stamp + ENTRY]
    if not opened:
        return D(0)
    buy = side == 'buy'
    entry_quote = min(opened, key=lambda row: row[2]) if buy else max(opened, key=lambda row: row[1])
    exit_quote = max(held, key=lambda row: row[1]) if buy else min(held, key=lambda row: row[2])
    opening = market_price(Quote(at(entry_quote[0]), *entry_quote[1:]), side, contract, costs)
    closing = market_price(Quote(at(exit_quote[0]), *exit_quote[1:]), 'sell' if buy else 'buy',
                           contract, costs)
    move = closing - opening if buy else opening - closing
    return max(D(0), lots * (max(D(0), move) * contract.units_per_lot / min(r[1] for r in held)
                            - costs.commission_per_side_per_lot * 2))


def reversal_capacity(archives, markets, screen):
    by_month = defaultdict(list)
    windows = {}
    dates = screen['dates']
    for signal in screen['orders']:
        day = signal['date']
        nxt = dates[dates.index(day) + 1]
        start, end = date.fromisoformat(day), date.fromisoformat(nxt)
        key = signal['symbol'], start, signal['side']
        low = start.strftime('%Y%m%d').encode() + ENTRY
        high = end.strftime('%Y%m%d').encode() + b' 103500000'
        windows[key] = []
        for month in {start.strftime('%Y%m'), end.strftime('%Y%m')}:
            by_month[signal['symbol'], month].append((key, low, high))
    for (symbol, month), selected in by_month.items():
        data = archives.read(symbol, month)
        for key, low, high in selected:
            start, end = (date.fromisoformat(value[:8].decode()) for value in (low, high))
            days = [(start + timedelta(days=i)).strftime('%Y%m%d').encode()
                    for i in range((end - start).days + 1)
                    if (start + timedelta(days=i)).strftime('%Y%m') == month]
            prefix = rb'(?:' + b'|'.join(days) + rb') '
            windows[key].extend(row for row in quote_rows(data, prefix) if low <= row[0] <= high)
    results = []
    for (symbol, day, side), rows in windows.items():
        results.append(dict(symbol=symbol, date=day.isoformat(), side=side,
                            optimistic_net=opportunity(rows, symbol, side, markets, day)))
    bound = sum((r['optimistic_net'] for r in results), D(0)) * 252 / screen['dates_checked']
    return dict(windows=results, favorable_stress_usd_252=bound, pass_screen=bound >= 400,
                archive_sha256=dict(archives.hashes), lot_grid='illustrative 0.01 lot')


def develop(archives, markets):
    dates, decisions = signal_days(archives, DEV)
    outputs = defaultdict(list)
    for symbol in PAIRS:
        data = archives.read(symbol, DEV[0])
        for day, selected in decisions.items():
            for name, pair, side, *_ in selected:
                if pair == symbol:
                    rows = day_quotes(data, day)
                    outputs[name].append(opportunity(rows, pair, side, markets, day))
    report = {}
    for name in NAMES:
        bound = sum(outputs[name], D(0)) * 252 / len(dates)
        report[name] = dict(signals=len(outputs[name]), favorable_stress_usd_252=bound,
                            pass_screen=len(outputs[name]) >= 5 and bound >= 400)
    return dict(observed_dates=len(dates), candidates=report, archive_sha256=dict(archives.hashes))


def signals_for(decisions, names, markets):
    signals = []
    for day, selected in decisions.items():
        for name, symbol, side, bid, ask in selected:
            if name not in names:
                continue
            tick = markets[symbol][1].tick_size
            mid = (bid + ask) / 2
            raw = ask - mid * D('.0035') if side == 'buy' else bid + mid * D('.0035')
            rounding = ROUND_FLOOR if side == 'buy' else ROUND_CEILING
            stop = (raw / tick).to_integral_value(rounding=rounding) * tick
            signals.extend((NamedSignal(datetime.combine(day, time(15, 10), UTC), side, stop, name, symbol),
                            NamedSignal(datetime.combine(day, time(19), UTC), 'close', None, name, symbol)))
    return sorted(signals, key=lambda s: (s.time, NAMES.index(s.strategy)))


class ResearchReplay(AuditedReplay):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.pause_days = set()
        self.provider_daily_breach_days = set()

    def track_equity(self, equity):
        super().track_equity(equity)
        if self.daily_paused:
            self.pause_days.add(self.day)
        if self.day_open_balance - equity > self.daily_budget:
            self.provider_daily_breach_days.add(self.day)


def incurred_financing(symbol, side, start, end, rate):
    if end.hour < 20 and start.date() == end.date():
        return D(0)
    return rate * rollovers(start, end)


class ChannelReplay(ResearchReplay):
    def __init__(self, *args, closes, **kwargs):
        super().__init__(*args, **kwargs)
        self.closes = closes

    def receive(self, signal):
        if signal.action == 'close' and self.position is not None:
            if self.closes[self.position.signal.time.date()] != signal.time:
                return
        super().receive(signal)


def ledger_metrics(replay):
    ledger = replay.result()
    by_day = defaultdict(lambda: D(0))
    equity = peak = D(5000)
    for trade in ledger['trades']:
        equity += trade['net_pnl']
        peak = max(peak, equity)
        by_day[trade['exit_quote']['time'].date()] += trade['net_pnl']
    ledger['net_without_top_three'] = ledger['realized_net_pnl'] - sum(
        sorted((value for value in by_day.values() if value > 0), reverse=True)[:3])
    ledger['peak_realized_profit'] = peak - 5000
    ledger['equity_floor_breached'] = ledger['equity_low'] < D(4850)
    ledger['daily_pause_days'] = len(replay.pause_days)
    ledger['observed_provider_daily_breach_days'] = len(replay.provider_daily_breach_days)
    ledger['observed_provider_equity_breach'] = ledger['equity_low'] < D(4600)
    return ledger


def channel_signals(plans, markets, closes):
    signals = []
    for plan in plans:
        symbol, side, day = plan['symbol'], plan['side'], plan['date']
        tick = markets[symbol][1].tick_size
        bid, ask = plan['bid'], plan['ask']
        distance = (bid + ask) / 2 * D('.006')
        raw = ask - distance if side == 'buy' else bid + distance
        rounding = ROUND_FLOOR if side == 'buy' else ROUND_CEILING
        stop = (raw / tick).to_integral_value(rounding=rounding) * tick
        signals.extend((NamedSignal(datetime.combine(day, time(15, 10), UTC), side, stop, 'channel', symbol),
                        NamedSignal(closes[day], 'close', None, 'channel', symbol)))
    return sorted(signals, key=lambda signal: signal.time)


def raw_session_rows(data, days):
    dates = {day.strftime('%Y%m%d').encode() for day in days}
    for raw_day, rows in groupby(BytesIO(data), key=lambda raw: raw[:8]):
        if raw_day not in dates:
            continue
        ordered = sorted(rows, key=lambda raw: raw[:18])
        yield from ordered


def channel_compare(archives, config):
    dates, plans = channel_plans(archives, COMPARISON, development=False)
    closes = {plan['date']: datetime.combine(plan['exit_date'], time(15, 30), UTC) for plan in plans}
    replays = {}
    for stress in (False, True):
        markets = settings(config, stress, CHANNEL_PAIRS)
        rate = D(16 if stress else 8)
        replays['stress' if stress else 'baseline'] = ChannelReplay(
            channel_signals(plans, markets, closes), markets, names=['channel'], closes=closes,
            account=config['account_model'], max_quote_age=timedelta(seconds=2),
            planned_financing_per_lot=lambda symbol, side, start, rate=rate:
            rate * rollovers(start, closes[start.date()]),
            financing_per_lot=lambda symbol, side, start, end, rate=rate:
            incurred_financing(symbol, side, start, end, rate))
    needed = defaultdict(set)
    for plan in plans:
        day, last = plan['date'], plan['exit_date']
        for offset in range((last - day).days + 1):
            needed[plan['symbol']].add(day + timedelta(days=offset))
    for month in COMPARISON:
        datasets = {symbol: archives.read(symbol, month) for symbol, active in needed.items()
                    if any(day.strftime('%Y%m') == month for day in active)}
        streams = [zip(raw_session_rows(data, needed[symbol]), repeat(symbol))
                   for symbol, data in datasets.items()]
        for raw, symbol in heapq.merge(*streams, key=lambda event: (event[0][:18], event[1])):
            stamp = raw[:18]
            day = utc_mark(stamp[:8]).date()
            for replay in replays.values():
                if replay.position is not None:
                    owner = replay.position.signal
                    if day > closes[owner.time.date()].date():
                        raise ValueError(f"unpriced channel close for {owner.symbol} on {closes[owner.time.date()]}")
            for replay in replays.values():
                owner = replay.position.signal if replay.position is not None else replay.pending
                if (symbol not in replay.coverage or owner is not None and owner.symbol == symbol
                    or (replay.signals and replay.signals[0].time <= utc_mark(stamp[:8]) + timedelta(days=1))):
                    _, raw_bid, raw_ask, _ = raw.split(b',')
                    bid, ask = D(raw_bid.decode()), D(raw_ask.decode())
                    if D(0) < bid <= ask:
                        replay.on_market_quote(at(stamp), symbol, bid, ask)
        del streams, datasets
    return dict(decision_weekdays=len(dates), signal_count=len(plans),
                runs={'channel': {profile: ledger_metrics(replay) for profile, replay in replays.items()}},
                archive_sha256=dict(archives.hashes))


def compare(archives, config, names):
    dates, decisions = signal_days(archives, COMPARISON)
    groups = {name: [name] for name in names}
    if len(names) > 1:
        groups['combined'] = list(names)
    replays = {}
    for stress in (False, True):
        markets = settings(config, stress)
        rate = D(16 if stress else 8)
        for group, strategies in groups.items():
            replays[group, 'stress' if stress else 'baseline'] = ResearchReplay(
                signals_for(decisions, strategies, markets), markets, names=strategies,
                account=config['account_model'], max_quote_age=timedelta(seconds=2),
                planned_financing_per_lot=lambda symbol, side, at: D(0),
                financing_per_lot=lambda symbol, side, start, end, rate=rate:
                incurred_financing(symbol, side, start, end, rate))
    for month in COMPARISON:
        needed = [(day, sorted({pair for name, pair, *_ in selected if name in names}))
                  for day, selected in decisions.items() if day.strftime('%Y%m') == month]
        datasets = {pair: archives.read(pair, month) for pair in
                    set(pair for _, pairs in needed for pair in pairs)}
        for day, pairs in sorted(needed):
            streams = [[(stamp, symbol, bid, ask) for stamp, bid, ask in day_quotes(datasets[symbol], day)]
                       for symbol in pairs]
            for stamp, symbol, bid, ask in heapq.merge(*streams, key=lambda q: q[:2]):
                timestamp = at(stamp)
                for replay in replays.values():
                    owner = replay.position.signal if replay.position is not None else replay.pending
                    if (symbol not in replay.coverage or owner is not None and owner.symbol == symbol
                        or (replay.signals and replay.signals[0].time < timestamp)):
                        replay.on_market_quote(timestamp, symbol, bid, ask)
        del datasets
    reports = {}
    for (name, profile), replay in replays.items():
        reports.setdefault(name, {})[profile] = ledger_metrics(replay)
    return dict(observed_dates=len(dates), runs=reports, archive_sha256=dict(archives.hashes))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work', type=Path)
    parser.add_argument('--screen', type=Path)
    parser.add_argument('--reversal', type=Path)
    parser.add_argument('--channel', action='store_true')
    parser.add_argument('--channel-replay', type=Path)
    args = parser.parse_args()
    catalog = Archives(args.work)
    config = json.loads((args.work / 'five-year/base.json').read_bytes())
    if args.channel_replay:
        channel_screen = json.loads(args.channel_replay.read_bytes())
        if not channel_screen['pass_screen']:
            parser.error("channel did not pass its development screen")
        result = channel_compare(catalog, config)
    elif args.channel:
        result = channel_capacity(catalog, config)
    elif args.reversal:
        result = reversal_capacity(catalog, settings(config, stress=True),
                                   json.loads(args.reversal.read_bytes()))
    elif args.screen:
        screen = json.loads(args.screen.read_bytes())
        names = tuple(name for name in NAMES if screen['candidates'][name]['pass_screen'])
        if not names:
            parser.error("no candidate passed the frozen opportunity screen")
        result = compare(catalog, config, names)
    else:
        result = develop(catalog, settings(config, stress=True))
    print(json.dumps(result, default=json_value, indent=2))
