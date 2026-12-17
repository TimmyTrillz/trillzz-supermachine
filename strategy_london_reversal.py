"""Generate offline EURUSD or AUDUSD London opening-range reversal signals."""
import argparse
import csv
from datetime import UTC, datetime, time, timedelta
from decimal import ROUND_CEILING, ROUND_FLOOR
import json
from pathlib import Path
from zoneinfo import ZoneInfo

from execution_offline import D, require_numbers
from tick_validation import audit_ticks


PIP = D('0.0001')
MAX_SPREAD = D('1.5') * PIP
MAX_QUOTE_GAP = timedelta(minutes=1)
RANGE_START = time(8)
RANGE_END = time(8, 30)
ENTRY_END = time(9, 15)
EXIT_TIME = time(9, 30)


class LondonReversal:
    def __init__(self, tick_size):
        require_numbers(tick_size, positive=True)
        self.tick_size = tick_size
        self.zone = ZoneInfo('Europe/London')
        self.day = None
        self.signals = []

    def start_day(self, day):
        self.day = day
        self.range_end = datetime.combine(day, RANGE_END, self.zone).astimezone(UTC)
        self.last_quote = datetime.combine(day, RANGE_START, self.zone).astimezone(UTC)
        self.low = None
        self.high = None
        self.sweep_bid = None
        self.sweep_ask = None
        self.finished = False

    def on_quote(self, timestamp, bid, ask):
        local = timestamp.astimezone(self.zone)
        clock = local.time()
        if local.weekday() >= 5 or not RANGE_START <= clock < ENTRY_END:
            return
        if self.day != local.date():
            self.start_day(local.date())
        if self.finished or not D(0) < ask - bid <= MAX_SPREAD:
            return
        if timestamp - self.last_quote > MAX_QUOTE_GAP:
            self.finished = True
            return

        midpoint = (bid + ask) / 2
        if clock < RANGE_END:
            self.low = midpoint if self.low is None else min(self.low, midpoint)
            self.high = midpoint if self.high is None else max(self.high, midpoint)
        else:
            if self.last_quote < self.range_end and (
                self.low is None or not 8 * PIP <= self.high - self.low <= 30 * PIP
            ):
                self.finished = True
                return
            self.check_entry(timestamp, bid, ask, midpoint)
        self.last_quote = timestamp

    def check_entry(self, timestamp, bid, ask, midpoint):
        if midpoint <= self.low - 2 * PIP or self.sweep_bid is not None:
            self.sweep_bid = bid if self.sweep_bid is None else min(bid, self.sweep_bid)
        if midpoint >= self.high + 2 * PIP or self.sweep_ask is not None:
            self.sweep_ask = ask if self.sweep_ask is None else max(ask, self.sweep_ask)
        if self.sweep_bid is not None and self.sweep_ask is not None:
            self.finished = True
        elif self.sweep_bid is not None and self.low + PIP <= midpoint <= self.high - PIP:
            self.emit(timestamp, 'buy', self.sweep_bid - 2 * PIP, ROUND_FLOOR)
        elif self.sweep_ask is not None and self.low + PIP <= midpoint <= self.high - PIP:
            self.emit(timestamp, 'sell', self.sweep_ask + 2 * PIP, ROUND_CEILING)

    def emit(self, timestamp, side, raw_stop, rounding):
        ticks = (raw_stop / self.tick_size).to_integral_value(rounding=rounding)
        stop = ticks * self.tick_size
        require_numbers(stop, positive=True)
        close_at = datetime.combine(self.day, EXIT_TIME, self.zone).astimezone(UTC)
        self.signals.extend(((timestamp.isoformat(), side, format(stop, 'f')),
                             (close_at.isoformat(), 'close', '')))
        self.finished = True


def generate(quote_path, settings_path):
    settings = json.loads(Path(settings_path).read_bytes(), parse_float=D)
    if settings['symbol'] not in ('EURUSD', 'AUDUSD') or settings['signal_zone'] != 'UTC':
        raise ValueError("this strategy requires EURUSD or AUDUSD and signal_zone UTC")
    candidate = LondonReversal(D(settings['contract']['tick_size']))
    audit = audit_ticks(quote_path, source=settings['source'], zone_name=settings['quote_zone'],
                        extreme_spread=D(settings['extreme_spread']),
                        gap_seconds=settings['gap_seconds'], on_quote=candidate.on_quote)
    if not audit['structurally_valid']:
        counters = ', '.join(f"{key}={audit[key]}" for key in
                             ('schema_ok', 'rows', 'missing', 'invalid', 'crossed', 'out_of_order'))
        raise ValueError(f"quote CSV failed structural audit ({counters})")
    return candidate.signals


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--quotes', required=True, help='historical EURUSD or AUDUSD bid/ask CSV')
    parser.add_argument('--settings', required=True, help='backtester settings JSON')
    parser.add_argument('--output', required=True, help='path for a new signals CSV')
    args = parser.parse_args()
    try:
        signals = generate(args.quotes, args.settings)
        with open(args.output, 'x', encoding='utf-8', newline='') as output:
            writer = csv.writer(output)
            writer.writerow(('timestamp', 'action', 'stop'))
            writer.writerows(signals)
    except (OSError, ValueError, TypeError, KeyError, ArithmeticError, csv.Error) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
