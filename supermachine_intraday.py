"""Frozen intraday screens and optional matched comparison for SUPERMACHINE."""
import argparse
from collections import defaultdict
from datetime import UTC, date, datetime, time, timedelta
from decimal import ROUND_CEILING, ROUND_FLOOR
from functools import lru_cache
import heapq
from itertools import pairwise
import json
from pathlib import Path
from statistics import median

from backtest_offline import json_value
from execution_offline import D
from nzd_weekly_trend import rollovers
from portfolio_replay import NamedSignal
from supermachine_portfolio import Archives, ResearchReplay, at, ledger_metrics, quote_rows, settings
from supermachine_rotation import DEV, TEST, NY, TRADED, events, financing_units


PAIRS = ('AUDUSD', 'NZDUSD', 'USDJPY', *TRADED)
PRIORITY = ('cash-open', 'anchor', 'pressure', 'weekend')
DAY = timedelta(days=1)
FIVE = timedelta(hours=5)
MINUTE = timedelta(minutes=1)


def calendar(months):
    y, m = (int(months[0][:4]), int(months[0][4:]))
    start = date(y, m, 1)
    y, m = (int(months[-1][:4]), int(months[-1][4:]))
    end = (date(y, m, 28) + timedelta(days=4)).replace(day=1)
    return [start + timedelta(days=i) for i in range((end - start).days)
            if (start + timedelta(days=i)).weekday() < 5]


@lru_cache(maxsize=4096)
def stamp_at(instant):
    return (instant.astimezone(UTC) - FIVE).strftime('%Y%m%d %H%M%S000').encode()


def timeframes(days, names):
    slots = {}
    for index, day in enumerate(days):
        work = []
        if 'anchor' in names:
            for hour, minute in ((8, 40), (13, 10)):
                cut = datetime.combine(day, time(hour, minute), UTC)
                priors = tuple(cut - MINUTE * n for n in (25, 20, 15, 10, 5))
                work.append(('anchor', cut, cut + timedelta(hours=2), priors))
        if 'cash-open' in names:
            cut = datetime.combine(day, time(9, 40), NY).astimezone(UTC)
            end = datetime.combine(day, time(12, 10), NY).astimezone(UTC)
            work.append(('cash-open', cut, end, (cut - MINUTE * 11, cut - MINUTE * 5)))
        if 'pressure' in names:
            for hour in (7, 10, 13, 16):
                cut = datetime.combine(day, time(hour, 30), UTC)
                work.append(('pressure', cut, cut + timedelta(minutes=45), ()))
        if 'weekend' in names and day.weekday() == 4 and index + 1 < len(days):
            cut = datetime.combine(day, time(15, 10), UTC)
            end = datetime.combine(days[index + 1], time(15, 30), UTC)
            work.append(('weekend', cut, end, ()))
        slots[day] = work
    return slots


def collect_marks(data, cuts):
    lookup = {stamp_at(cut - MINUTE)[:13]: cut for cut in cuts}
    minute = b'|'.join(sorted({key[-4:] for key in lookup}))
    if not minute:
        return {}
    marks = {}
    for stamp, bid, ask in quote_rows(data, rb'[0-9]{8} (?:' + minute + rb')'):
        cut = lookup.get(stamp[:13])
        if cut is None or not stamp_at(cut - MINUTE) <= stamp < stamp_at(cut):
            continue
        if ask - bid > (bid + ask) / 2 * D('.0004'):
            continue
        prior = marks.get(cut)
        if prior is None or stamp >= prior[0]:
            marks[cut] = stamp, bid, ask
    return marks


def evaluate(name, observations, cut, priors):
    ranked = []
    for symbol, marks in observations.items():
        if cut not in marks or any(t not in marks for t in priors):
            continue
        _, bid, ask = marks[cut]
        mid = (bid + ask) / 2
        before = [sum(marks[t][1:]) / 2 for t in priors]
        if name == 'weekend':
            if symbol in TRADED:
                ranked.append((-(ask - bid) / mid, symbol, 'buy', bid, ask))
        elif name == 'anchor':
            reference = median(before)
            distance = mid - reference
            if (abs(distance) >= reference * D('.002')
                and sum(abs(m - reference) < abs(distance) for m in before) >= 4):
                ranked.append((abs(distance) / reference, symbol,
                               'sell' if distance > 0 else 'buy', bid, ask))
        else:
            move = mid / before[0] - 1
            if abs(move) >= D('.0018') and move * (mid - before[1]) > 0:
                ranked.append((abs(move), symbol, 'buy' if move > 0 else 'sell', bid, ask))
    return min(ranked, key=lambda order: (-order[0], order[1]))[1:] if ranked else None


def quote_pressure(data, cuts):
    lookup = {stamp_at(cut - MINUTE * n)[:13]: cut for cut in cuts for n in (1, 2)}
    if not lookup:
        return {}
    pattern = rb'|'.join(sorted({key[-4:] for key in lookup}))
    windows = defaultdict(list)
    for stamp, bid, ask in quote_rows(data, rb'[0-9]{8} (?:' + pattern + rb')'):
        cut = lookup.get(stamp[:13])
        if cut is not None and stamp < stamp_at(cut):
            windows[cut].append((stamp, bid, ask))
    chosen = {}
    for cut, window in windows.items():
        window.sort(key=lambda row: row[0])
        first = sum(window[0][1:]) / 2
        last, bid, ask = window[-1]
        mid = (bid + ask) / 2
        if (last < stamp_at(cut - MINUTE) or ask - bid > mid * D('.0003')
            or abs(mid / first - 1) > D('.0012')):
            continue
        bids = asks = 0
        for (_, old_bid, old_ask), (_, new_bid, new_ask) in pairwise(window):
            bids += new_bid > old_bid and new_ask == old_ask
            asks += new_ask < old_ask and new_bid == old_bid
        count = bids + asks
        if count >= 20 and max(bids, asks) * 10 >= count * 7:
            chosen[cut] = D(max(bids, asks)) / count, count, 'buy' if bids > asks else 'sell', bid, ask
    return chosen


def orders(archives, months, days, names):
    slots = timeframes(days, names)
    result = []
    used_pairs = PAIRS if any(name != 'weekend' for name in names) else TRADED
    for month in months:
        relevant = [slot for day in days if day.strftime('%Y%m') == month for slot in slots[day]]
        cuts = {mark for name, cut, _, priors in relevant if name != 'pressure' for mark in (cut, *priors)}
        pressure_cuts = {cut for name, cut, _, _ in relevant if name == 'pressure'}
        marks, pressure = {}, {}
        for symbol in used_pairs:
            data = archives.read(symbol, month)
            marks[symbol] = collect_marks(data, cuts)
            if pressure_cuts:
                pressure[symbol] = quote_pressure(data, pressure_cuts)
        for name, cut, end, priors in relevant:
            if name == 'pressure':
                ranked = [(symbol, *observations[cut]) for symbol, observations in pressure.items()
                          if cut in observations]
                if ranked:
                    symbol, _, _, side, bid, ask = min(ranked, key=lambda r: (-r[1], -r[2], r[0]))
                    chosen = symbol, side, bid, ask
                else:
                    chosen = None
            else:
                chosen = evaluate(name, marks, cut, priors)
            if chosen is not None:
                result.append((name, cut, end, *chosen))
    return result


class IntervalReplay(ResearchReplay):
    """Reuse account and router rules while binding each close to its own decision."""
    def __init__(self, *args, close_at, **kwargs):
        super().__init__(*args, **kwargs)
        self.close_at = close_at
        self.best = D(0)
        self.favorable = []

    def receive(self, signal):
        if signal.action == 'close' and self.position is not None:
            active = self.position.signal
            if self.close_at[active.strategy, active.time] != signal.time:
                return
        super().receive(signal)

    def track_equity(self, equity):
        super().track_equity(equity)
        if self.position is not None:
            self.best = max(self.best, equity - self.balance)

    def open_position(self, signal, quote, price):
        if not signal.symbol.startswith('USD'):
            if self.lots * self.contract.units_per_lot * max(quote.ask, price) > self.notional_limit:
                self.signal_counts['account_rejections'] += 1
                return
        super().open_position(signal, quote, price)

    def close(self, quote, price, reason, signal_time=None):
        self.favorable.append(self.best)
        self.best = D(0)
        super().close(quote, price, reason, signal_time)


DEFAULT_STOPS = {'anchor': D('.003'), 'cash-open': D('.0045'), 'pressure': D('.0025'), 'weekend': D('.006')}


def group_signals(plans, names, markets, *, stop_fractions=DEFAULT_STOPS, priority=PRIORITY):
    signals, closes, relevant = [], {}, defaultdict(set)
    for name, cut, end, symbol, side, bid, ask in plans:
        if name not in names:
            continue
        fraction = stop_fractions[name]
        move = (bid + ask) / 2 * fraction
        raw = ask - move if side == 'buy' else bid + move
        tick = markets[symbol][1].tick_size
        direction = ROUND_FLOOR if side == 'buy' else ROUND_CEILING
        stop = (raw / tick).to_integral_value(rounding=direction) * tick
        signals.extend((NamedSignal(cut, side, stop, name, symbol),
                        NamedSignal(end, 'close', None, name, symbol)))
        closes[name, cut] = end
        for offset in range((end.date() - cut.date()).days + 1):
            relevant[symbol].add(cut.date() + offset * DAY)
    signals.sort(key=lambda signal: (signal.time, priority.index(signal.strategy)))
    return signals, closes, relevant


def enrich(replay, config, days):
    ledger = ledger_metrics(replay)
    fills = ledger['closed_trades']
    if fills != len(replay.favorable):
        raise ValueError("favorable marks must refer only to completed positions")
    typical = median(replay.favorable) if fills else D(0)
    rate = D(fills) * 5 / len(days)
    weekly = ledger['realized_net_pnl'] * 5 / len(days)
    cap_252 = typical * fills * 252 / len(days)
    peak = total = D(0)
    time_to_peak = None
    gaps = []
    for trade in ledger['trades']:
        opening = trade['entry_quote']
        symbol = trade['signal']['symbol']
        size = D(config['markets'][symbol]['contract']['units_per_lot']) * trade['lots']
        trade['entry_usd_notional'] = size * (
            D(1) if symbol.startswith('USD') else max(opening['ask'], trade['entry_price']))
        if trade['entry_usd_notional'] > 1000:
            raise ValueError("filled entry exceeds $1,000 USD notional")
        total += trade['net_pnl']
        if total > peak:
            peak = total
            time_to_peak = (trade['exit_quote']['time'] - ledger['trades'][0]['entry_quote']['time']).total_seconds()
        if trade['exit_reason'] == 'stop':
            closing = trade['exit_quote']
            stop = trade['signal']['stop']
            buy = trade['signal']['action'] == 'buy'
            gap = stop - closing['bid'] if buy else closing['ask'] - stop
            if gap > 0:
                gaps.append(dict(symbol=symbol, exit_time=closing['time'],
                                 gap_price=gap, realized_loss=trade['net_pnl']))
    return dict(**ledger, executed_fills_per_week=rate,
                measured_net_per_fill=ledger['realized_net_pnl'] / fills if fills else None,
                measured_net_per_week=weekly, median_favorable_net_per_fill=typical,
                favorable_capacity_252=cap_252, gap_losses=gaps, seconds_from_first_fill_to_peak=time_to_peak,
                pass_screen=(fills >= 12 and weekly > 0 and cap_252 >= 400))


def replay_data(archives, config, months, groups, *, screen):
    days = calendar(months)
    names = set(name for group in groups.values() for name in group)
    plans = orders(archives, months, days, names)
    return replay_plans(archives, config, months, groups, days, plans, screen=screen)


def replay_plans(archives, config, months, groups, days, plans, *, screen,
                 stop_fractions=DEFAULT_STOPS, priority=PRIORITY, pairs=PAIRS):
    requested = defaultdict(set)
    replays = {}
    for profile in (('stress',) if screen else ('baseline', 'stress')):
        stress = profile == 'stress'
        markets = settings(config, stress, pairs)
        fees = D(16 if stress else 8)
        for label, group in groups.items():
            signals, closes, relevant = group_signals(
                plans, group, markets, stop_fractions=stop_fractions, priority=priority)
            for symbol, relevant_days in relevant.items():
                requested[symbol].update(relevant_days)
            def planned_financing(symbol, side, opened, *, signals=signals, closes=closes, fees=fees):
                eligible = [signal for signal in signals if signal.symbol == symbol and signal.action == side
                            and timedelta(0) < opened - signal.time <= timedelta(seconds=30)]
                if len(eligible) > 1:
                    raise ValueError("ambiguous planned financing schedule")
                signal, = eligible
                return fees * rollovers(opened, closes[signal.strategy, signal.time])

            replays[label, profile] = IntervalReplay(
                signals, markets, close_at=closes, names=group, account=config['account_model'],
                max_quote_age=timedelta(seconds=2), planned_financing_per_lot=planned_financing,
                financing_per_lot=lambda symbol, side, start, end, fees=fees:
                fees * financing_units(start, end))
    for month in months:
        streams = [events(archives.read(pair, month), dates, pair) for pair, dates in requested.items()
                   if any(day.strftime('%Y%m') == month for day in dates)]
        for stamp, pair, raw in heapq.merge(*streams, key=lambda item: item[:2]):
            active = []
            for replay in replays.values():
                if replay.position is not None:
                    owner = replay.position.signal
                    if stamp[:8] > stamp_at(replay.close_at[owner.strategy, owner.time])[:8]:
                        raise ValueError("timed close extends beyond retained quote coverage")
                else:
                    owner = replay.pending
                if (pair not in replay.coverage or (owner is not None and owner.symbol == pair)
                    or (replay.signals and stamp > stamp_at(replay.signals[0].time))):
                    active.append(replay)
            if not active:
                continue
            _, bid, ask, _ = raw.split(b',')
            bid, ask = D(bid.decode()), D(ask.decode())
            if D(0) < bid <= ask:
                timestamp = at(stamp)
                for replay in active:
                    replay.on_market_quote(timestamp, pair, bid, ask)
    profiles = defaultdict(dict)
    for (label, profile), replay in replays.items():
        profiles[label][profile] = enrich(replay, config, days)
    return dict(weekdays=len(days), raw_decisions=len(plans), runs=dict(profiles),
                archive_sha256=dict(archives.hashes))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work', type=Path)
    parser.add_argument('--screen-file', type=Path)
    parser.add_argument('--pressure', action='store_true')
    args = parser.parse_args()
    cfg = json.loads((args.work / 'five-year/base.json').read_bytes())
    hypotheses = ('pressure',) if args.pressure else PRIORITY[:2]
    if args.screen_file:
        screen = json.loads(args.screen_file.read_bytes())
        passing = [name for name in hypotheses if screen['runs'][name]['stress']['pass_screen']]
        if not passing:
            parser.error("no strategy met the frozen execution and capacity requirements")
        best = max(passing, key=lambda name: D(screen['runs'][name]['stress']['measured_net_per_week']))
        result = replay_data(Archives(args.work), cfg, TEST, {best: (best,), 'weekend': ('weekend',)},
                             screen=False)
    else:
        result = replay_data(Archives(args.work), cfg, DEV, {name: (name,) for name in hypotheses}, screen=True)
    print(json.dumps(result, default=json_value, indent=2))
