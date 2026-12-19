"""Run the registered SUPERMACHINE rotation study on local bid/ask archives."""
import argparse
from collections import defaultdict
from datetime import UTC, date, datetime, time, timedelta
from decimal import ROUND_CEILING, ROUND_FLOOR
from functools import lru_cache
import heapq
import json
from pathlib import Path
import re
from zoneinfo import ZoneInfo

from backtest_offline import json_value
from execution_offline import D
from nzd_weekly_trend import rollovers
from portfolio_replay import NamedSignal
from supermachine_portfolio import (Archives, ChannelReplay, at, ledger_metrics, quote_rows,
                                    raw_session_rows, settings)


PRIORITY = ('retracement', 'transmission')
TRADED = ('USDMXN', 'USDNOK', 'USDZAR')
LEADERS = ('USDCAD', 'USDCHF')
MARKS = (b'0659', b'0959', b'1009')
DEV = ('202110', '202111')
TEST = ('202201', '202202')
NY = ZoneInfo('America/New_York')


def lot_map(config, archives):
    report = {}
    for symbol, market in config['markets'].items():
        contract = market['contract']
        units = D(contract['min_lot']) * D(contract['units_per_lot'])
        if symbol.startswith('USD'):
            low = high = units
        elif symbol.endswith('USD'):
            sample = read_mark_rows(archives.read(symbol, DEV[0]))
            observations = [ask * units for _, ask in sample[MARKS[-1]].values()]
            low, high = min(observations), max(observations)
        else:
            raise ValueError(f"base-to-USD conversion missing for {symbol}")
        report[symbol] = dict(min_lot=contract['min_lot'], modeled_notional_min=low,
                              modeled_notional_max=high, cap_eligible_at_every_sample=high <= 1000,
                              some_cap_eligible=low <= 1000, fundednext_min_lot_verified=False)
    return dict(symbols=report, archive_sha256=dict(archives.hashes))


def read_mark_rows(data):
    result = {mark: {} for mark in MARKS}
    for stamp, bid, ask in quote_rows(data, rb'[0-9]{8} (?:0659|0959|1009)'):
        if ask - bid > (ask + bid) / 2 * D('.0004'):
            continue
        marks = result[stamp[9:13]]
        prior = marks.get(stamp[:8])
        if prior is None or stamp >= prior[0]:
            marks[stamp[:8]] = stamp, (bid, ask)
    return {key: {day: quote for day, (_, quote) in marks.items()} for key, marks in result.items()}


def audited_marks(data):
    full = read_mark_rows(data)
    for minute in MARKS:
        prefix = b''.join(m[0] for m in re.finditer(
            rb'(?m)^[0-9]{8} ' + minute + rb'[0-9]{5},[^\r\n]+\r?\n', data))
        if read_mark_rows(prefix)[minute] != full[minute]:
            raise ValueError("a physical quote-prefix cutoff changed a mark")
    return full


def select(today, previous, pair_marks):
    def mid(symbol, minute, day):
        quote = pair_marks[symbol][minute].get(day)
        return sum(quote) / 2 if quote else None

    choices = defaultdict(list)
    leading = []
    for symbol in LEADERS:
        current, before = mid(symbol, MARKS[-1], today), mid(symbol, MARKS[-1], previous)
        if current is not None and before is not None:
            leading.append(current / before - 1)
    direction = 0
    if len(leading) == 2 and (min(leading) >= D('.0015') or max(leading) <= D('-.0015')):
        direction = 1 if leading[0] > 0 else -1
    for symbol in TRADED:
        current = mid(symbol, MARKS[-1], today)
        if current is None:
            continue
        before = mid(symbol, MARKS[-1], previous)
        if direction and before is not None:
            score = min(map(abs, leading)) - direction * (current / before - 1)
            if score >= D('.001'):
                choices['transmission'].append((score, symbol, 'buy' if direction > 0 else 'sell'))
        noon, afternoon = (mid(symbol, mark, today) for mark in MARKS[:2])
        if noon is None or afternoon is None:
            continue
        shock = afternoon / noon - 1
        sign = 1 if shock > 0 else -1
        if (abs(shock) >= D('.004') and -sign * (current / afternoon - 1) >= D('.001')
            and sign * (current / noon - 1) >= D('.001')):
            choices['retracement'].append((abs(shock), symbol, 'sell' if sign > 0 else 'buy'))
    selected = {}
    for name, options in choices.items():
        _, symbol, side = min(options, key=lambda option: (-option[0], option[1]))
        selected[name] = (symbol, side, *pair_marks[symbol][MARKS[-1]][today])
    return selected


def weekend_order(day, observed):
    quotes = {symbol: marks[MARKS[-1]][day] for symbol, marks in observed.items()
              if day in marks[MARKS[-1]]}
    if not quotes:
        return {}
    symbol = min(quotes, key=lambda pair: ((quotes[pair][1] - quotes[pair][0]) / sum(quotes[pair]), pair))
    return {'weekend': (symbol, 'buy', *quotes[symbol])}


def collect(archives, months, *, weekend=False):
    symbols = TRADED if weekend else (*TRADED, *LEADERS)
    observed = {symbol: {mark: {} for mark in MARKS} for symbol in symbols}
    for month in months:
        for symbol, marks in observed.items():
            new = audited_marks(archives.read(symbol, month))
            for minute in MARKS:
                marks[minute].update(new[minute])
    a, z = months[0], months[-1]
    first = date(int(a[:4]), int(a[4:]), 1)
    end = (date(int(z[:4]), int(z[4:]), 28) + timedelta(days=4)).replace(day=1)
    days = [first + timedelta(days=i) for i in range((end - first).days)
            if (first + timedelta(days=i)).weekday() < 5]
    decisions = {}
    for index in range(0 if weekend else 1, len(days) - 1):
        current = days[index].strftime('%Y%m%d').encode()
        if weekend:
            if days[index].weekday() == 4:
                decisions[days[index]] = weekend_order(current, observed)
        else:
            previous = days[index - 1].strftime('%Y%m%d').encode()
            decisions[days[index]] = select(current, previous, observed)
    return days, decisions


def signal_group(days, decisions, names, markets):
    signals, closes, active_days = [], {}, defaultdict(set)
    for day, choices in decisions.items():
        matches = {name: order for name, order in choices.items() if name in names}
        if not matches:
            continue
        exit_day = days[days.index(day) + 1]
        closes[day] = close = datetime.combine(exit_day, time(15, 30), UTC)
        for name, (symbol, side, bid, ask) in matches.items():
            tick = markets[symbol][1].tick_size
            distance = (bid + ask) / 2 * D('.006')
            stop = ask - distance if side == 'buy' else bid + distance
            rounding = ROUND_FLOOR if side == 'buy' else ROUND_CEILING
            stop = (stop / tick).to_integral_value(rounding=rounding) * tick
            signals.extend((NamedSignal(datetime.combine(day, time(15, 10), UTC), side, stop, name, symbol),
                            NamedSignal(close, 'close', None, name, symbol)))
            active_days[symbol].update(day + timedelta(days=i) for i in range((exit_day - day).days + 1))
    signals.sort(key=lambda s: (s.time, (*PRIORITY, 'weekend').index(s.strategy)))
    return signals, closes, active_days


@lru_cache(maxsize=256)
def rollover(day):
    return datetime.combine(day, time(17), NY)


@lru_cache(maxsize=1024)
def incurred_units(start, day):
    return rollovers(start, rollover(day))


def financing_units(start, end):
    day = end.date()
    if end < rollover(day):
        day -= timedelta(days=1)
    return incurred_units(start, day)


class RotationReplay(ChannelReplay):
    """Reuse the repaired router and value only the executed occupation windows."""
    def __init__(self, *args, screen=False, **kwargs):
        super().__init__(*args, **kwargs)
        self.close_days = {day: stamp.strftime('%Y%m%d').encode() for day, stamp in self.closes.items()}
        self.screen = screen
        self.capacity = []
        self.best = D(0)

    def track_equity(self, equity):
        super().track_equity(equity)
        if self.screen and self.position is not None:
            self.best = max(self.best, equity - self.balance)

    def close(self, quote, price, reason, signal_time=None):
        if self.screen:
            self.capacity.append(self.best)
            self.best = D(0)
        super().close(quote, price, reason, signal_time)


def run(archives, config, months, candidates, *, screen):
    days, decisions = collect(archives, months, weekend=candidates == ('weekend',))
    groups = {name: (name,) for name in candidates}
    if not screen and len(candidates) > 1:
        groups['combined'] = tuple(candidates)
    replays = {}
    requested = defaultdict(set)
    for profile in (('stress',) if screen else ('baseline', 'stress')):
        markets = settings(config, profile == 'stress', TRADED)
        rate = D(16 if profile == 'stress' else 8)
        for label, names in groups.items():
            signals, closes, active_days = signal_group(days, decisions, names, markets)
            for symbol, active in active_days.items():
                requested[symbol].update(active)
            replays[label, profile] = RotationReplay(
                signals, markets, names=names, screen=screen, closes=closes, account=config['account_model'],
                max_quote_age=timedelta(seconds=2),
                planned_financing_per_lot=lambda symbol, side, start, closes=closes, rate=rate:
                rate * rollovers(start, closes[start.date()]),
                financing_per_lot=lambda symbol, side, start, end, rate=rate: rate * financing_units(start, end))
    for month in months:
        streams = [events(archives.read(symbol, month), active, symbol)
                   for symbol, active in requested.items() if any(day.strftime('%Y%m') == month for day in active)]
        for stamp, symbol, row in heapq.merge(*streams, key=lambda tick: tick[:2]):
            waiting = []
            timestamp = None
            for replay in replays.values():
                if replay.position is not None:
                    owner = replay.position.signal
                    if stamp[:8] > replay.close_days[owner.time.date()]:
                        raise ValueError(f"incomplete overnight tick coverage for {owner.symbol}")
                else:
                    owner = replay.pending
                if symbol not in replay.coverage or (owner is not None and owner.symbol == symbol):
                    waiting.append(replay)
                elif replay.signals and stamp[9:13] >= b'1010':
                    timestamp = timestamp or at(stamp)
                    if replay.signals[0].time < timestamp:
                        waiting.append(replay)
            if waiting:
                _, bid, ask, _ = row.split(b',')
                bid, ask = D(bid.decode()), D(ask.decode())
                if D(0) < bid <= ask:
                    timestamp = timestamp or at(stamp)
                    for replay in waiting:
                        replay.on_market_quote(timestamp, symbol, bid, ask)
    report = {}
    for (name, profile), replay in replays.items():
        metrics = ledger_metrics(replay)
        gap_losses = []
        for trade in metrics['trades']:
            if trade['exit_reason'] != 'stop':
                continue
            entry = trade['signal']
            buy = entry['action'] == 'buy'
            stop = entry['stop']
            exit_quote = trade['exit_quote']
            gap = stop - exit_quote['bid'] if buy else exit_quote['ask'] - stop
            if gap > 0:
                units = D(config['markets'][entry['symbol']]['contract']['units_per_lot']) * trade['lots']
                gap_losses.append(dict(symbol=entry['symbol'], exit_time=exit_quote['time'],
                                       price_gap_usd=gap * units / exit_quote['bid'],
                                       realized_net_usd=trade['net_pnl']))
        metrics['actual_observed_gap_losses'] = gap_losses
        if screen:
            fills = metrics['closed_trades']
            total = sum(replay.capacity, D(0))
            if len(replay.capacity) != fills:
                raise ValueError("each favorable valuation must match one filled trade")
            bound = total * 252 / len(days)
            metrics.update(fills_per_week=D(5) * fills / len(days),
                           favorable_net_per_fill=total / fills if fills else None,
                           favorable_net_252=bound, pass_screen=(fills >= 8 and bound >= 400))
        report.setdefault(name, {})[profile] = metrics
    return dict(weekdays=len(days), signals=sum(len(selected) for selected in decisions.values()),
                runs=report, archive_sha256=dict(archives.hashes))


def events(data, active, symbol):
    for row in raw_session_rows(data, active):
        yield row[:18], symbol, row


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work', type=Path)
    parser.add_argument('operation', choices=('lots', 'screen', 'compare', 'weekend-screen', 'weekend-compare'))
    parser.add_argument('--screen-file', type=Path)
    args = parser.parse_args()
    archives = Archives(args.work)
    config = json.loads((args.work / 'five-year/base.json').read_bytes())
    if args.operation == 'lots':
        report = lot_map(config, archives)
    elif args.operation == 'screen':
        report = run(archives, config, DEV, PRIORITY, screen=True)
    elif args.operation == 'weekend-screen':
        report = run(archives, config, DEV, ('weekend',), screen=True)
    else:
        if args.screen_file is None:
            parser.error("compare needs a saved development screen")
        evidence = json.loads(args.screen_file.read_bytes())
        choices = ('weekend',) if args.operation == 'weekend-compare' else PRIORITY
        passing = tuple(name for name in choices if evidence['runs'][name]['stress']['pass_screen'])
        if not passing:
            parser.error("no strategy passed the registered development screen")
        report = run(archives, config, TEST, passing, screen=False)
    print(json.dumps(report, default=json_value, indent=2))
