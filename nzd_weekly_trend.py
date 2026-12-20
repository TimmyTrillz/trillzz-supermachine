"""Test a fixed multi-day NZD/USD trend strategy on historical bid/ask ticks."""
import argparse
from collections import deque
from datetime import UTC, datetime, time, timedelta
from decimal import ROUND_CEILING, ROUND_FLOOR
import json
from zoneinfo import ZoneInfo

from backtest_offline import Replay, Signal, json_value
from execution_offline import Contract, Costs, D
from tick_validation import audit_ticks


PIP = D('0.0001')
TICK = D('0.00001')
LOTS = D('0.01')
LATENCY = timedelta(milliseconds=100)
MAX_WAIT = timedelta(minutes=2)
MAX_MARK_AGE = timedelta(seconds=90)
DAILY_MARK = time(20)
FRIDAY_EXIT = time(16)
CONTRACT = Contract(D(100000), TICK, LOTS, LOTS, D(1), D(1), D(1),
                    D('0.60'), D(1800), 'illustrative NZDUSD research contract')
PROFILES = {
    'baseline': (Costs(1, D(4), D(0)), D(8)),
    'stress': (Costs(2, D(8), D(0)), D(16)),
}
NEW_YORK = ZoneInfo('America/New_York')


class WeeklyTrend:
    def __init__(self):
        self.closes = deque(maxlen=15)
        self.signals = []
        self.previous_quote = None
        self.marker = None
        self.date = None

    def on_quote(self, timestamp, bid, ask):
        day = timestamp.date()
        if day != self.date:
            self.date = day
            self.marker = datetime.combine(day, DAILY_MARK, UTC) if day.weekday() < 5 else None
            self.previous_quote = None
        if self.marker is None:
            return
        if timestamp >= self.marker:
            if self.previous_quote is not None:
                stamp, last_bid, last_ask = self.previous_quote
                if self.marker - stamp <= MAX_MARK_AGE:
                    self.record_close(self.marker, last_bid, last_ask)
            self.marker = None
        elif D(0) < ask - bid <= 3 * PIP:
            self.previous_quote = (timestamp, bid, ask)

    def record_close(self, timestamp, bid, ask):
        midpoint = (bid + ask) / 2
        self.closes.append((timestamp, midpoint))
        if timestamp.weekday() != 0 or len(self.closes) != 15:
            return
        if timestamp - self.closes[0][0] > timedelta(days=23):
            return
        prices = [price for _, price in self.closes]
        fast = sum(prices[-5:]) / 5
        slow = sum(prices) / 15
        if abs(fast - slow) < 5 * PIP:
            return
        move = max(25 * PIP, 2 * sum(abs(a - b) for a, b in zip(prices, prices[1:])) / 14)
        side = 'buy' if fast > slow else 'sell'
        raw_stop = ask - move if side == 'buy' else bid + move
        rounding = ROUND_FLOOR if side == 'buy' else ROUND_CEILING
        stop = (raw_stop / TICK).to_integral_value(rounding=rounding) * TICK
        units = CONTRACT.units_per_lot * LOTS
        stress_costs, nightly = PROFILES['stress']
        planned_risk = (move + 2 * PIP + (1 + 2 * stress_costs.slip_ticks) * TICK) * units
        planned_risk += (2 * stress_costs.commission_per_side_per_lot + 6 * nightly) * LOTS
        if planned_risk > D('12.50') or ask * units > D(1000):
            return
        friday = timestamp.date() + timedelta(days=4)
        self.signals.extend((Signal(timestamp, side, stop),
                             Signal(datetime.combine(friday, FRIDAY_EXIT, UTC), 'close', None)))


def rollovers(entry, exit_at):
    """Count assumed 17:00 New York charges, with triple Wednesday financing."""
    day = entry.astimezone(NEW_YORK).date()
    last_day = exit_at.astimezone(NEW_YORK).date()
    charged = 0
    while day <= last_day:
        cutoff = datetime.combine(day, time(17), NEW_YORK).astimezone(UTC)
        if day.weekday() < 5 and entry < cutoff <= exit_at:
            charged += 3 if day.weekday() == 2 else 1
        day += timedelta(days=1)
    return charged


def summarize(trades, nightly_financing):
    pnl = peak = drawdown = D(0)
    wins = 0
    for trade in trades:
        units = rollovers(trade['entry_quote']['time'], trade['exit_quote']['time'])
        charge = units * nightly_financing * LOTS
        trade['financing'] = charge
        trade['net_pnl'] -= charge
        pnl += trade['net_pnl']
        peak = max(peak, pnl)
        drawdown = max(drawdown, peak - pnl)
        wins += trade['net_pnl'] > 0
    return {'trades': len(trades), 'wins': wins, 'net_pnl': pnl, 'peak_pnl': peak,
            'closed_trade_drawdown': drawdown, 'ledger': trades}


def run_study(path, quote_zone, later_from):
    generator = WeeklyTrend()

    def audit(callback):
        result = audit_ticks(path, source='HistData NZDUSD Generic ASCII',
                             zone_name=quote_zone, extreme_spread=D('0.001'),
                             gap_seconds=60, on_quote=callback)
        if not result['structurally_valid']:
            raise ValueError(f'invalid quotes: {result}')
        return result

    report = audit(generator.on_quote)
    replays = {name: Replay(generator.signals, CONTRACT, costs, LOTS, LATENCY, MAX_WAIT)
               for name, (costs, _) in PROFILES.items()}

    def replay_quote(timestamp, bid, ask):
        for replay in replays.values():
            replay.on_quote(timestamp, bid, ask)

    if audit(replay_quote)['sha256'] != report['sha256']:
        raise ValueError('quotes changed between signal generation and fill replay')
    runs = {}
    for name, replay in replays.items():
        result = replay.result()
        _, nightly = PROFILES[name]
        earlier = [t for t in result['trades'] if t['signal']['time'].date() < later_from]
        later = [t for t in result['trades'] if t['signal']['time'].date() >= later_from]
        runs[name] = {'earlier': summarize(earlier, nightly), 'later': summarize(later, nightly),
                      'signal_counts': result['signal_counts'],
                      'open_position': result['open_position']}
    return {'quote_audit': report, 'runs': runs}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--quotes', required=True)
    parser.add_argument('--quote-zone', default='Etc/GMT+5')
    parser.add_argument('--later-from', required=True)
    args = parser.parse_args()
    try:
        later_from = datetime.strptime(args.later_from, '%Y-%m-%d').date()
        result = run_study(args.quotes, args.quote_zone, later_from)
    except (OSError, LookupError, ValueError, ArithmeticError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, default=json_value, indent=2))


if __name__ == '__main__':
    main()
