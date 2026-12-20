"""Replay timestamped FX strategy signals against a local historical quote export."""
import argparse
from collections import deque
import csv
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from decimal import InvalidOperation
import hashlib
import io
import json
from pathlib import Path
from zoneinfo import ZoneInfo

from execution_offline import Contract, Costs, D, Quote, market_price, require_numbers
from execution_offline import stop_price, trade_pnl, validate_lots
from tick_validation import audit_ticks, utc_timestamp


@dataclass(frozen=True)
class Signal:
    time: datetime
    action: str
    stop: D | None


def read_signals(contents, zone, contract):
    stream = io.StringIO(contents.decode('utf-8-sig'), newline='')
    rows = csv.reader(stream, strict=True)
    if next(rows, None) != ['timestamp', 'action', 'stop']:
        raise ValueError("signals header must be timestamp,action,stop")
    signals = []
    for row in rows:
        try:
            timestamp, action, stop_text = row
            time = utc_timestamp(timestamp, zone)
            stop = D(stop_text) if stop_text else None
            if action in ('buy', 'sell'):
                require_numbers(stop, positive=True)
                if stop % contract.tick_size:
                    raise ValueError("off-grid stop")
            elif action != 'close' or stop is not None:
                raise ValueError("use buy/sell with a stop or close with an empty stop")
            if signals and time <= signals[-1].time:
                raise ValueError("signal times must be strictly increasing in UTC")
        except (ValueError, InvalidOperation, OverflowError) as exc:
            raise ValueError(f"signals line {rows.line_num}: {exc}") from exc
        signals.append(Signal(time, action, stop))
    return signals


@dataclass(frozen=True)
class Position:
    signal: Signal
    entry_quote: Quote
    entry_price: D


class Replay:
    def __init__(self, signals, contract, costs, lots, latency, max_wait):
        self.signals = deque(signals)
        self.contract = contract
        self.costs = costs
        self.lots = lots
        self.latency = latency
        self.max_wait = max_wait
        self.pending = None
        self.position = None
        self.started = False
        self.trades = []
        self.signal_counts = dict(entry_filled=0, close_filled=0, expired=0,
                                  superseded=0, ignored=0, stop_already_hit=0,
                                  before_first_quote=0)

    def expire(self, time):
        if self.pending is not None and time - self.pending.time > self.max_wait:
            self.signal_counts['expired'] += 1
            self.pending = None

    def receive(self, signal):
        self.expire(signal.time)
        if self.position is not None and signal.action != 'close':
            self.signal_counts['ignored'] += 1
            return
        if self.pending is not None:
            self.signal_counts['superseded'] += 1
        if self.position is None and signal.action == 'close':
            self.pending = None
            self.signal_counts['ignored'] += 1
        else:
            self.pending = signal

    def on_quote(self, time, bid, ask):
        self.advance_signals(time)
        self.execute_quote(time, bid, ask)

    def advance_signals(self, time):
        while self.signals and self.signals[0].time < time:
            signal = self.signals.popleft()
            if self.started:
                self.receive(signal)
            else:
                self.signal_counts['before_first_quote'] += 1
        self.started = True
        self.expire(time)

    def execute_quote(self, time, bid, ask):
        if bid == ask or (self.position is None and self.pending is None):
            return

        quote = Quote(time, bid, ask)
        if self.position is not None:
            signal = self.position.signal
            price = stop_price(quote, signal.action, signal.stop, self.contract, self.costs)
            if price is not None:
                self.close(quote, price, 'stop')
                if self.pending is not None:
                    self.signal_counts['superseded'] += 1
                    self.pending = None
                return

        pending = self.pending
        if pending is None or time - pending.time < self.latency:
            return
        self.pending = None
        if pending.action == 'close':
            side = 'sell' if self.position.signal.action == 'buy' else 'buy'
            price = market_price(quote, side, self.contract, self.costs)
            self.close(quote, price, 'signal', pending.time)
            self.signal_counts['close_filled'] += 1
        elif (bid <= pending.stop if pending.action == 'buy' else ask >= pending.stop):
            self.signal_counts['stop_already_hit'] += 1
        else:
            price = market_price(quote, pending.action, self.contract, self.costs)
            self.open_position(pending, quote, price)

    def open_position(self, signal, quote, price):
        self.position = Position(signal, quote, price)
        self.signal_counts['entry_filled'] += 1

    def close(self, quote, price, reason, signal_time=None):
        entry = self.position
        pnl = trade_pnl(entry.signal.action, entry.entry_price, price, self.lots,
                        self.contract, self.costs)
        self.trades.append({**asdict(entry), 'lots': self.lots,
                            'exit_quote': asdict(quote), 'exit_price': price,
                            'exit_reason': reason, 'exit_signal_time': signal_time,
                            'net_pnl': pnl})
        self.position = None

    def result(self):
        return {
            'signal_counts': {
                **self.signal_counts,
                'pending_at_end': int(self.pending is not None),
                'at_or_after_last_quote': len(self.signals),
            },
            'trades': self.trades,
            'closed_trades': len(self.trades),
            'realized_net_pnl': sum((trade['net_pnl'] for trade in self.trades), D(0)),
            'open_position': ({**asdict(self.position), 'lots': self.lots}
                              if self.position is not None else None),
        }


def milliseconds(value):
    if type(value) is not int or value < 0:
        raise ValueError("latency and max wait must be nonnegative whole milliseconds")
    return timedelta(milliseconds=value)


def replay_settings(settings_bytes):
    settings = json.loads(settings_bytes, parse_float=D)
    if any(not isinstance(settings[field], str) or not settings[field].strip()
           for field in ('symbol', 'account_currency', 'source')):
        raise ValueError("symbol, account currency and source must be nonempty strings")
    contract_fields = dict(settings['contract'])
    if not isinstance(contract_fields.get('evidence_id'), str):
        raise ValueError("contract evidence_id must be a string")
    for field in contract_fields.keys() - {'evidence_id'}:
        contract_fields[field] = D(contract_fields[field])
    contract = Contract(**contract_fields)
    cost_fields = settings['costs']
    costs = Costs(cost_fields['slip_ticks'], D(cost_fields['commission_per_side_per_lot']),
                  D(cost_fields['financing_per_lot']))
    lots = D(settings['lots'])
    validate_lots(lots, contract)
    latency = milliseconds(settings['latency_ms'])
    max_wait = milliseconds(settings['max_wait_ms'])
    if max_wait < latency or max_wait == timedelta(0):
        raise ValueError("max_wait_ms must be positive and at least latency_ms")
    if type(settings['gap_seconds']) is not int or settings['gap_seconds'] <= 0:
        raise ValueError("gap_seconds must be a positive whole number")
    return settings, contract, costs, lots, latency, max_wait


def audit_replay(quote_path, settings, replay):
    audit = audit_ticks(quote_path, source=settings['source'], zone_name=settings['quote_zone'],
                        extreme_spread=D(settings['extreme_spread']),
                        gap_seconds=settings['gap_seconds'], on_quote=replay.on_quote)
    if not audit['structurally_valid']:
        counters = ', '.join(f"{key}={audit[key]}" for key in
                             ('schema_ok', 'rows', 'missing', 'invalid', 'crossed', 'out_of_order'))
        raise ValueError(f"quote CSV failed structural audit ({counters})")
    return audit


def backtest(quote_path, signal_path, settings_path):
    settings_bytes = Path(settings_path).read_bytes()
    signal_bytes = Path(signal_path).read_bytes()
    settings, contract, costs, lots, latency, max_wait = replay_settings(settings_bytes)
    signals = read_signals(signal_bytes, ZoneInfo(settings['signal_zone']), contract)
    replay = Replay(signals, contract, costs, lots, latency, max_wait)
    audit = audit_replay(quote_path, settings, replay)
    return {
        'symbol': settings['symbol'],
        'account_currency': settings['account_currency'],
        'lots': lots,
        'quote_audit': audit,
        'signals_sha256': hashlib.sha256(signal_bytes).hexdigest(),
        'settings_sha256': hashlib.sha256(settings_bytes).hexdigest(),
        **replay.result(),
    }


def json_value(value):
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, D):
        return str(value)
    raise TypeError(f"unsupported result type: {type(value).__name__}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--quotes', required=True, help='historical timestamp,bid,ask CSV')
    parser.add_argument('--signals', required=True, help='strategy timestamp,action,stop CSV')
    parser.add_argument('--settings', required=True, help='broker contract and replay settings JSON')
    args = parser.parse_args()
    try:
        result = backtest(args.quotes, args.signals, args.settings)
    except (OSError, ValueError, TypeError, KeyError, ArithmeticError, csv.Error) as exc:
        parser.error(str(exc))
    print(json.dumps(result, default=json_value, indent=2))


if __name__ == '__main__':
    main()
