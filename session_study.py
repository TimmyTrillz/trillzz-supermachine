"""Compare fixed AUDUSD intraday continuation and failed-break rules."""
import argparse
from dataclasses import dataclass
from datetime import UTC, datetime, time, timedelta
import json
from zoneinfo import ZoneInfo

from backtest_offline import Replay, Signal, json_value
from execution_offline import Contract, Costs, D
from tick_validation import audit_ticks


PIP = D('0.0001')
TICK = D('0.00001')
LOTS = D('0.01')
LATENCY = timedelta(milliseconds=100)
MAX_WAIT = timedelta(seconds=5)
MAX_GAP = timedelta(minutes=1)
MAX_SPREAD = D('1.5') * PIP
PROFILES = {
    'baseline': Costs(1, D(4), D(0)),
    'stress': Costs(2, D(8), D(0)),
}
CONTRACT = Contract(D(100000), TICK, LOTS, LOTS, D(1), D(1), D(1),
                    D('0.75'), D(2400), 'illustrative AUDUSD research contract')


@dataclass(frozen=True)
class Rule:
    session: str
    zone: str
    start: time
    style: str
    stop_pips: int

    @property
    def name(self):
        return f'{self.session}-{self.style}-{self.stop_pips}'


RULES = tuple(
    Rule(session, zone, time(8), style, stop)
    for session, zone in (('london', 'Europe/London'), ('new-york', 'America/New_York'))
    for style, stop in (('breakout', 6), ('breakout', 10), ('fade', 8))
)


class SignalGenerator:
    def __init__(self, rule):
        self.rule = rule
        self.zone = ZoneInfo(rule.zone)
        self.day = None
        self.signals = []

    def start_day(self, day):
        self.finish_day()
        self.day = day
        self.start = datetime.combine(day, self.rule.start, self.zone).astimezone(UTC)
        self.range_end = self.start + timedelta(minutes=30)
        self.entry_end = self.start + timedelta(minutes=90)
        self.exit_time = self.start + timedelta(hours=3)
        self.previous = self.start
        self.low = None
        self.high = None
        self.swept = None
        self.side = None
        self.finished = False

    def finish_day(self):
        if self.day is not None and self.side is not None:
            self.signals.append(Signal(self.exit_time, 'close', None))
            self.side = None

    def on_quote(self, timestamp, bid, ask):
        local = timestamp.astimezone(self.zone)
        if local.weekday() >= 5 or not self.rule.start <= local.time() < time(11):
            return
        if self.day != local.date():
            self.start_day(local.date())
        if self.finished or not D(0) < ask - bid <= MAX_SPREAD:
            return
        midpoint = (bid + ask) / 2
        if self.side is not None:
            if self.rule.style == 'fade':
                center = (self.low + self.high) / 2
                if bid >= center if self.side == 'buy' else ask <= center:
                    self.signals.append(Signal(timestamp, 'close', None))
                    self.side = None
                    self.finished = True
            return
        if timestamp >= self.entry_end or timestamp - self.previous > MAX_GAP:
            self.finished = True
            return
        self.previous = timestamp
        if timestamp < self.range_end:
            self.low = midpoint if self.low is None else min(self.low, midpoint)
            self.high = midpoint if self.high is None else max(self.high, midpoint)
            return
        if self.low is None or not 4 * PIP <= self.high - self.low <= 25 * PIP:
            self.finished = True
            return

        side = self.entry_side(bid, ask, midpoint)
        if side is not None and CONTRACT.units_per_lot * LOTS * ask <= D(1000):
            distance = self.rule.stop_pips * PIP
            raw_stop = ask - distance if side == 'buy' else bid + distance
            rounding = 'ROUND_FLOOR' if side == 'buy' else 'ROUND_CEILING'
            stop = (raw_stop / TICK).to_integral_value(rounding=rounding) * TICK
            self.signals.append(Signal(timestamp, side, stop))
            self.side = side

    def entry_side(self, bid, ask, midpoint):
        if self.rule.style == 'breakout':
            if bid >= self.high + PIP:
                return 'buy'
            if ask <= self.low - PIP:
                return 'sell'
            return None

        breach = None
        if ask <= self.low - PIP:
            breach = 'buy'
        elif bid >= self.high + PIP:
            breach = 'sell'
        if breach is not None:
            if self.swept is not None and self.swept != breach:
                self.finished = True
            self.swept = breach
        elif self.swept == 'buy' and self.low + PIP <= midpoint < (self.low + self.high) / 2:
            return 'buy'
        elif self.swept == 'sell' and (self.low + self.high) / 2 < midpoint <= self.high - PIP:
            return 'sell'
        return None


def audit(path, callback):
    report = audit_ticks(path, source='HistData AUDUSD Generic ASCII', zone_name='UTC',
                         extreme_spread=D('0.001'), gap_seconds=60, on_quote=callback)
    if not report['structurally_valid']:
        raise ValueError(f'quote audit failed ({report})')
    return report


def run_study(quotes, rules):
    def observe(timestamp, bid, ask):
        for listener in listeners:
            listener.on_quote(timestamp, bid, ask)

    generators = {rule.name: SignalGenerator(rule) for rule in rules}
    listeners = tuple(generators.values())
    source = audit(quotes, observe)
    for generator in listeners:
        generator.finish_day()
    replays = {
        (name, profile): Replay(generator.signals, CONTRACT, costs, LOTS, LATENCY, MAX_WAIT)
        for name, generator in generators.items() for profile, costs in PROFILES.items()
    }
    listeners = tuple(replays.values())
    if audit(quotes, observe)['sha256'] != source['sha256']:
        raise ValueError('quote input changed between signal generation and execution')
    return {'quote_audit': source, 'runs': {
        name: {profile: summarize(replays[name, profile].result()) for profile in PROFILES}
        for name in generators
    }}


def summarize(result):
    pnl = D(0)
    peak = D(0)
    drawdown = D(0)
    wins = 0
    overnight = 0
    for trade in result['trades']:
        pnl += trade['net_pnl']
        peak = max(peak, pnl)
        drawdown = max(drawdown, peak - pnl)
        wins += trade['net_pnl'] > 0
        overnight += trade['entry_quote']['time'].date() != trade['exit_quote']['time'].date()
    return {
        'pnl': pnl, 'peak_pnl': peak, 'closed_drawdown': drawdown, 'wins': wins,
        'overnight': overnight, **result,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--quotes', required=True)
    parser.add_argument('--rule', choices=[rule.name for rule in RULES])
    args = parser.parse_args()
    selected = [rule for rule in RULES if args.rule in (None, rule.name)]
    try:
        result = run_study(args.quotes, selected)
    except (OSError, ValueError, ArithmeticError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, default=json_value, indent=2))


if __name__ == '__main__':
    main()
