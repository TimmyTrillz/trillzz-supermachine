"""Quote mark accounting for the offline single-position ledger."""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal as D


@dataclass(frozen=True)
class FloatMark:
    liquidation_pnl_usd: D
    marked_equity_usd: D
    daily_loss_with_float_usd: D
    breaches: tuple[str, ...]


def protect_mark(account, day, liquidation_pnl):
    """Latch new exposure on an adverse mark. Do not settle or erase reserved risk."""
    if (account.pending is None or type(day) is not date
            or day < account.pending.day or (account.day is not None and day < account.day)):
        raise ValueError('unreconciled exposure or risk day')
    if not isinstance(liquidation_pnl, D) or not liquidation_pnl.is_finite():
        raise ValueError('nonfinite floating P/L')
    if day != account.day:
        account.day, account.daily_losses = day, D(0)
    equity = account.equity + liquidation_pnl
    gross_loss = account.daily_losses + max(D(0), -liquidation_pnl)
    flags = tuple(name for name, triggered in (
        ('floating_floor', equity < 4850),
        ('floating_daily_cap', gross_loss > 50),
    ) if triggered)
    account.halted |= bool(flags)
    return FloatMark(liquidation_pnl, equity, gross_loss, flags)
