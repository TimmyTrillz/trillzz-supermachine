"""Offline admission and realized-loss accounting under the existing USD caps."""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal as D

from execution_offline import require_numbers


@dataclass(frozen=True)
class Admission:
    day: date
    reserve: D
    trade_cap: D


class LossAccount:
    """Single-position research account. Protection breaches latch for review."""

    def __init__(self, equity=D('5000')):
        require_numbers(equity, positive=True)
        self.equity = equity
        self.day = None
        self.daily_losses = D(0)
        self.pending = None
        self.halted = equity <= D('4850')

    def admit(self, day, reserve, notional):
        return self._admit(day, reserve, notional, D(1000))

    def _admit(self, day, reserve, notional, notional_cap):
        require_numbers(reserve, notional, positive=True)
        if self.halted or self.pending is not None:
            raise ValueError('account halted or a position remains unresolved')
        if type(day) is not date or (self.day is not None and day < self.day):
            raise ValueError('provider day missing or out of order')
        losses = self.daily_losses if day == self.day else D(0)
        cap = min(D('12.50'), self.equity * D('.0025'))
        if notional > notional_cap or reserve > min(cap, 50 - losses, self.equity - 4850):
            raise ValueError('entry exceeds account risk budget')
        self.day, self.daily_losses = day, losses
        self.pending = Admission(day, reserve, cap)
        return self.pending

    def settle(self, pnl, day):
        if self.pending is None or type(day) is not date or day < self.pending.day:
            raise ValueError('unknown settlement or invalid provider day')
        if not isinstance(pnl, D) or not pnl.is_finite():
            raise ValueError('unverified realized P/L')
        entry = self.pending
        if day != self.day:
            self.daily_losses = D(0)
        self.day = day
        loss = max(D(0), -pnl)
        self.daily_losses += loss
        self.equity += pnl
        self.pending = None
        flags = loss_flags(loss, entry.reserve, entry.trade_cap,
                           self.daily_losses, self.equity)
        self.halted |= bool(flags)
        return flags


def loss_flags(loss, reserve, entry_cap, daily_losses, equity):
    return tuple(name for name, breached in (
        ('reserved_loss_exceeded', loss > reserve),
        ('entry_trade_cap_exceeded', loss > entry_cap),
        ('daily_cap_exceeded', daily_losses > 50),
        ('equity_floor_breached', equity < 4850),
    ) if breached)
