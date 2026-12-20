"""Replay named strategies across FX pairs under one offline USD account."""
import argparse
import csv
from dataclasses import dataclass, replace
from datetime import datetime, time
import hashlib
import heapq
import io
import json
from pathlib import Path
from zoneinfo import ZoneInfo

from backtest_offline import Replay, Signal, json_value, read_signals, replay_settings
from execution_offline import D, require_numbers, size_for_stop
from research_risk import Reservation, Snapshot, reserve
from tick_validation import audit_ticks, utc_timestamp


@dataclass(frozen=True)
class NamedSignal(Signal):
    strategy: str
    symbol: str


def contract_at_quote(symbol, contract, quote):
    if symbol.startswith('USD'):
        return replace(contract, base_to_account=D(1), quote_gain_to_account=D(1) / quote.ask,
                       quote_loss_to_account=D(1) / quote.bid)
    return replace(contract, base_to_account=quote.ask)


class PortfolioReplay(Replay):
    def __init__(self, signals, markets, *, names, account):
        super().__init__(signals, *next(iter(markets.values()))[1:])
        self.markets = markets
        self.priority = {name: index for index, name in enumerate(names)}
        self.balance = D(account['starting_equity'])
        self.starting_equity = self.balance
        self.margin_limit = D(account['free_margin'])
        self.daily_budget = D(account['provider_daily_budget'])
        self.notional_limit = D(account.get('notional_limit', '1000'))
        self.size_to_risk = account.get('size_to_risk', False)
        self.active_lots = None
        self.gap_ticks = account['stop_gap_ticks']
        self.server_zone = ZoneInfo(account['server_zone'])
        require_numbers(self.balance, self.margin_limit, self.daily_budget,
                        self.notional_limit, positive=True)
        if type(self.size_to_risk) is not bool:
            raise ValueError("size_to_risk must be a Boolean")
        if type(self.gap_ticks) is not int or self.gap_ticks < 0:
            raise ValueError("stop_gap_ticks must be a nonnegative whole number")
        self.day = None
        self.coverage = {}
        self.signal_counts.update(strategy_conflicts=0, account_rejections=0,
                                  before_pair_coverage=0)

    def on_market_quote(self, timestamp, symbol, bid, ask):
        self.coverage.setdefault(symbol, timestamp)
        server_date = timestamp.astimezone(self.server_zone).date()
        if server_date != self.day:
            self.day = server_date
            self.day_open = datetime.combine(server_date, time.min, self.server_zone)
            self.day_open_balance = self.balance
            self.realized_losses = D(0)
            self.rollover_confirmed = self.position is None
        self.advance_signals(timestamp)
        owner = self.position.signal if self.position is not None else self.pending
        if owner is not None and owner.symbol == symbol:
            self.configure(symbol)
            self.execute_quote(timestamp, bid, ask)

    def configure(self, symbol):
        _, self.contract, self.costs, self.lots, self.latency, self.max_wait = self.markets[symbol]
        if self.position is not None and self.position.signal.symbol == symbol:
            self.lots = self.active_lots

    def expire(self, timestamp):
        if self.pending is not None:
            self.max_wait = self.markets[self.pending.symbol][-1]
        super().expire(timestamp)

    def receive(self, signal):
        self.expire(signal.time)
        first_quote = self.coverage.get(signal.symbol)
        if first_quote is None or signal.time < first_quote:
            self.signal_counts['before_pair_coverage'] += 1
            return
        if signal.action == 'close':
            owner = self.position.signal if self.position is not None else self.pending
            if owner is not None and (owner.strategy, owner.symbol) != (signal.strategy, signal.symbol):
                self.signal_counts['strategy_conflicts'] += 1
                return
        elif self.position is not None:
            self.signal_counts['strategy_conflicts'] += 1
            return
        elif self.pending is not None and (
            self.priority[signal.strategy] > self.priority[self.pending.strategy]
        ):
            self.signal_counts['strategy_conflicts'] += 1
            return
        super().receive(signal)

    def open_position(self, signal, quote, price, *, planned_financing_per_lot=D(0)):
        if self.balance <= 0 or not self.rollover_confirmed:
            self.signal_counts['account_rejections'] += 1
            return
        margin = min(self.margin_limit, self.balance)
        day_loss = max(self.realized_losses, self.day_open_balance - self.balance)
        remaining = max(D(0), self.daily_budget - day_loss)
        contract = contract_at_quote(signal.symbol, self.contract, quote)
        if not self.size_to_risk:
            contract = replace(contract, max_lot=self.lots)
        if signal.symbol.startswith('USD') and signal.action == 'buy':
            stopped_bid = signal.stop - (self.gap_ticks + self.costs.slip_ticks) * contract.tick_size
            if stopped_bid <= 0:
                self.signal_counts['account_rejections'] += 1
                return
            contract = replace(contract, quote_loss_to_account=D(1) / min(stopped_bid, quote.bid))
        snapshot = Snapshot(quote.time, self.day_open_balance, self.balance, self.realized_losses,
                            remaining, margin, self.rollover_confirmed, self.day_open)
        try:
            risk_budget = min(D('12.50'), self.balance * D('.0025'), self.balance - D('4850'),
                              remaining, D('50') - day_loss)
            if risk_budget <= 0:
                raise ValueError("account risk budget exhausted")
            reservation_costs = replace(
                self.costs, financing_per_lot=self.costs.financing_per_lot + planned_financing_per_lot)
            size = size_for_stop(signal.action, price, signal.stop, self.gap_ticks, contract,
                                 reservation_costs, risk_budget=risk_budget,
                                 notional_budget=self.notional_limit,
                                 free_margin=margin)
            if size is None or (not self.size_to_risk and size.lots != self.lots):
                raise ValueError("requested size is outside the account limits")
            reserve(snapshot, (), Reservation(signal.strategy, size), now=quote.time,
                    server_zone=self.server_zone.key, permissions_confirmed=True,
                    notional_limit=self.notional_limit)
        except ValueError:
            self.signal_counts['account_rejections'] += 1
            return
        self.lots = self.active_lots = size.lots
        super().open_position(signal, quote, price)

    def close(self, quote, price, reason, signal_time=None):
        self.configure(self.position.signal.symbol)
        self.contract = contract_at_quote(self.position.signal.symbol, self.contract, quote)
        super().close(quote, price, reason, signal_time)
        self.active_lots = None
        pnl = self.trades[-1]['net_pnl']
        self.balance += pnl
        self.realized_losses += max(D(0), -pnl)

    def result(self):
        report = super().result()
        by_strategy = {name: {'closed_trades': 0, 'realized_net_pnl': D(0)}
                       for name in self.priority}
        for trade in self.trades:
            strategy = by_strategy[trade['signal']['strategy']]
            strategy['closed_trades'] += 1
            strategy['realized_net_pnl'] += trade['net_pnl']
        return {**report, 'starting_equity': self.starting_equity,
                'ending_realized_equity': self.balance, 'by_strategy': by_strategy}


def quote_events(path, symbol, zone):
    with Path(path).open('rb') as raw:
        with io.TextIOWrapper(raw, encoding='utf-8-sig', newline='') as stream:
            rows = csv.reader(stream, strict=True)
            next(rows)
            for timestamp, bid, ask in rows:
                yield utc_timestamp(timestamp, zone), symbol, D(bid), D(ask)


def portfolio_backtest(quote_paths, strategy_paths, settings_path):
    settings_bytes = Path(settings_path).read_bytes()
    settings = json.loads(settings_bytes, parse_float=D)
    quotes = dict(quote_paths)
    if not quotes or len(quotes) != len(quote_paths) or quotes.keys() != settings['markets'].keys():
        raise ValueError("supply exactly one quote CSV per configured market")
    markets = {}
    audits = {}
    events = []
    for symbol, path in quotes.items():
        if (len(symbol) != 6 or symbol == 'USDUSD' or not symbol.isascii()
            or not symbol.isalpha() or not symbol.isupper()
            or not (symbol.startswith('USD') or symbol.endswith('USD'))):
            raise ValueError("markets must be six-letter FX symbols with USD as base or quote")
        config = {**settings['markets'][symbol], 'symbol': symbol, 'account_currency': 'USD'}
        encoded = json.dumps(config, default=json_value).encode()
        markets[symbol] = replay_settings(encoded)
        report = audit_ticks(path, source=config['source'], zone_name=config['quote_zone'],
                             extreme_spread=D(config['extreme_spread']),
                             gap_seconds=config['gap_seconds'])
        if not report['structurally_valid']:
            raise ValueError(f"{symbol} quote CSV failed structural audit")
        audits[symbol] = report
        events.append(quote_events(path, symbol, ZoneInfo(config['quote_zone'])))
    names = [name for name, _, _ in strategy_paths]
    if len(set(names)) != len(names):
        raise ValueError("strategy names must be unique")
    signals = []
    hashes = {}
    for name, symbol, path in strategy_paths:
        config, contract, *_ = markets[symbol]
        source_zone = ZoneInfo(config['signal_zone'])
        contents = Path(path).read_bytes()
        hashes[name] = hashlib.sha256(contents).hexdigest()
        signals.extend(NamedSignal(s.time, s.action, s.stop, name, symbol)
                       for s in read_signals(contents, source_zone, contract))
    signals.sort(key=lambda signal: signal.time)
    replay = PortfolioReplay(signals, markets, names=names, account=settings['account_model'])
    for event in heapq.merge(*events, key=lambda tick: (tick[0], tick[1])):
        replay.on_market_quote(*event)
    for symbol, path in quotes.items():
        with Path(path).open('rb') as raw:
            if hashlib.file_digest(raw, 'sha256').hexdigest() != audits[symbol]['sha256']:
                raise ValueError(f"{symbol} quotes changed during replay")
    return {'account_currency': 'USD',
            'strategy_priority': names, 'signals_sha256': hashes,
            'settings_sha256': hashlib.sha256(settings_bytes).hexdigest(),
            'quote_audit': audits, **replay.result()}


def input_spec(value):
    name, separator, path = value.partition('=')
    if not separator or not name.strip() or not path:
        raise argparse.ArgumentTypeError("input must be LABEL=PATH")
    return name, path


def strategy_spec(value):
    label, path = input_spec(value)
    name, separator, symbol = label.partition(':')
    if not name.strip() or not separator or not symbol:
        raise argparse.ArgumentTypeError("strategy must be NAME:SYMBOL=PATH")
    return name, symbol, path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--quotes', action='append', type=input_spec, required=True,
                        help='SYMBOL=PATH, repeat for each pair')
    parser.add_argument('--settings', required=True)
    parser.add_argument('--strategy', action='append', type=strategy_spec, required=True,
                        help='NAME:SYMBOL=PATH, repeat in descending priority order')
    args = parser.parse_args()
    try:
        result = portfolio_backtest(args.quotes, args.strategy, args.settings)
    except (OSError, ValueError, TypeError, KeyError, ArithmeticError, csv.Error) as exc:
        parser.error(str(exc))
    print(json.dumps(result, default=json_value, indent=2))


if __name__ == '__main__':
    main()
