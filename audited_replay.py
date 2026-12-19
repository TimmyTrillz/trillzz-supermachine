"""Fail-closed baseline portfolio replay for executable quote events."""
from datetime import timedelta

from execution_offline import D, Quote, market_price, stop_price, trade_pnl
from portfolio_replay import PortfolioReplay, contract_at_quote


class UnpriceableExit(ValueError):
    """The feed ended before an open position could be priced and closed."""


class AuditedReplay(PortfolioReplay):
    """Replay with a supplied per-lot USD financing schedule.

    The schedule receives (symbol, entry side, entry time, mark time) and
    returns the cumulative signed debit per lot. Credits are negative.
    The separate planned schedule receives (symbol, entry side, entry time)
    and returns a conservative nonnegative USD debit per lot for sizing.
    """

    def __init__(self, signals, markets, *, names, account, financing_per_lot,
                 planned_financing_per_lot, max_quote_age):
        super().__init__(signals, markets, names=names, account=account)
        if self.starting_equity != D(5000) or self.notional_limit > D(1000) or self.size_to_risk:
            raise ValueError("audit requires the approved $5,000 account and fixed sizing")
        if max_quote_age < timedelta(0):
            raise ValueError("negative freshness window")
        if any(settings[2].financing_per_lot != 0 for settings in markets.values()):
            raise ValueError("configure financing only through the financing schedule")
        self.financing_per_lot = financing_per_lot
        self.planned_financing_per_lot = planned_financing_per_lot
        self.max_quote_age = max_quote_age
        self.received_at = None
        self.entry_source_time = None
        self.source_times = {}
        self.daily_paused = False
        self.shutdown = False
        self.equity_peak = self.equity_low = self.balance
        self.max_equity_drawdown = D(0)
        self.signal_counts.update(stale_quotes=0, unpermitted_quotes=0)

    def expire(self, timestamp):
        if self.position is not None and self.pending is not None and self.pending.action == 'close':
            return
        super().expire(timestamp)

    def receive(self, signal):
        if signal.action == 'close' and self.position is not None:
            if (signal.strategy, signal.symbol) != (
                self.position.signal.strategy, self.position.signal.symbol
            ):
                self.signal_counts['strategy_conflicts'] += 1
                return
            if self.pending is not None and self.pending.action == 'close':
                return
        super().receive(signal)

    def on_market_quote(self, timestamp, symbol, bid, ask, *, received_at=None, permitted=True):
        received = timestamp if received_at is None else received_at
        if (timestamp.utcoffset() is None or received.utcoffset() is None or timestamp > received
            or (self.received_at is not None and received < self.received_at)):
            raise ValueError("invalid quote event clock")
        quote = Quote(received, bid, ask)
        self.received_at = received
        previous = self.source_times.get(symbol)
        if (received - timestamp > self.max_quote_age
            or (previous is not None and timestamp < previous)):
            self.signal_counts['stale_quotes'] += 1
            self.advance_signals(received)
            return
        self.source_times[symbol] = timestamp
        if not permitted or bid == ask:
            self.signal_counts['unpermitted_quotes'] += 1
            self.advance_signals(received)
            return
        self.coverage.setdefault(symbol, received)
        server_day = received.astimezone(self.server_zone).date()
        if server_day != self.day:
            self.daily_paused = False
            self.day = server_day
            self.day_open = received.astimezone(self.server_zone).replace(
                hour=0, minute=0, second=0, microsecond=0)
            self.day_open_balance = self.balance
            self.realized_losses = D(0)
            self.rollover_confirmed = self.position is None
        self.advance_signals(received)
        if self.position is not None:
            owner = self.position.signal
            if owner.symbol != symbol or timestamp < self.entry_source_time:
                return
            self.configure(symbol)
            self.check_position(quote)
        if self.pending is None or self.pending.symbol != symbol or timestamp <= self.pending.time:
            return
        self.configure(symbol)
        self.execute_quote(received, bid, ask)
        if self.position is not None and self.entry_source_time is None:
            self.entry_source_time = timestamp
            self.check_position(quote)

    def check_position(self, quote):
        position = self.position
        signal = position.signal
        side = 'sell' if signal.action == 'buy' else 'buy'
        price = market_price(quote, side, self.contract, self.costs)
        contract = contract_at_quote(signal.symbol, self.contract, quote)
        equity = self.balance + trade_pnl(signal.action, position.entry_price, price,
                                          self.lots, contract, self.costs) - self.financing(quote.time)
        self.track_equity(equity)
        stop = stop_price(quote, signal.action, signal.stop, self.contract, self.costs)
        if stop is not None or self.shutdown:
            self.close(quote, stop if stop is not None else price,
                       'stop' if stop is not None else 'equity_floor')
            self.pending = None

    def track_equity(self, equity):
        self.equity_peak = max(self.equity_peak, equity)
        self.equity_low = min(self.equity_low, equity)
        self.max_equity_drawdown = max(self.max_equity_drawdown, self.equity_peak - equity)
        self.daily_paused |= max(self.realized_losses, self.day_open_balance - equity) >= D(50)
        self.shutdown |= equity <= D(4850)

    def open_position(self, signal, quote, price):
        if self.daily_paused or self.shutdown:
            self.signal_counts['account_rejections'] += 1
            return
        planned_debit = self.planned_financing_per_lot(signal.symbol, signal.action, quote.time)
        if not isinstance(planned_debit, D) or not planned_debit.is_finite() or planned_debit < 0:
            raise ValueError("planned financing must be a finite nonnegative Decimal")
        super().open_position(signal, quote, price, planned_financing_per_lot=planned_debit)

    def financing(self, at):
        position = self.position
        debit = self.financing_per_lot(position.signal.symbol, position.signal.action,
                                       position.entry_quote.time, at)
        if not isinstance(debit, D) or not debit.is_finite():
            raise ValueError("financing schedule must return a finite Decimal")
        return debit * self.active_lots

    def close(self, quote, price, reason, signal_time=None):
        debit = self.financing(quote.time)
        super().close(quote, price, reason, signal_time)
        self.entry_source_time = None
        trade = self.trades[-1]
        gross = trade['net_pnl']
        trade['financing_debit'] = debit
        trade['net_pnl'] -= debit
        self.balance -= debit
        self.realized_losses += max(D(0), -trade['net_pnl']) - max(D(0), -gross)
        self.track_equity(self.balance)

    def result(self):
        if self.position is not None:
            signal = self.position.signal
            raise UnpriceableExit(f"unclosed {signal.strategy} {signal.symbol} from {signal.time.isoformat()}")
        return {**super().result(), 'equity_peak': self.equity_peak, 'equity_low': self.equity_low,
                'max_observed_equity_drawdown': self.max_equity_drawdown, 'shutdown': self.shutdown}
