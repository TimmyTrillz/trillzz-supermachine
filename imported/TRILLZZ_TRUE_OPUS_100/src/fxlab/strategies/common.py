"""Shared causal context and global signal filters for all strategies."""
from datetime import datetime

from ..data import load_all, SYMBOLS, PIP
from ..indicators import prev_day_atr_pips, index_by_ts
from ..engine import Signal

EVAL_START = datetime(2023, 1, 1)  # 2022 is warm-up only; no 2022 signals are ever emitted


class Context:
    def __init__(self, data=None):
        self.data = data or load_all()
        self.atrd, self.days, self.dob, self.idx = {}, {}, {}, {}
        for s, b in self.data.items():
            self.atrd[s], self.days[s], self.dob[s] = prev_day_atr_pips(b)
            self.idx[s] = index_by_ts(b)


def allowed(ctx, sym, i):
    """Global rules applied to EVERY strategy's signal bar i:
    - signal bar in 2023-2024 (2022 warm-up only)
    - daily ATR warm (20 completed days)
    - no new signal on Friday at/after broker 20:00 (avoid carrying fresh positions into weekend gap)
    - next bar must exist and be within 1 hour (no fills across unexpected data holes)
    """
    b = ctx.data[sym]
    t = b.ts[i]
    if t < EVAL_START or ctx.atrd[sym][i] is None:
        return False
    if t.weekday() == 4 and t.hour >= 20:
        return False
    if i + 1 >= b.n or (b.ts[i + 1] - t).total_seconds() > 3600:
        return False
    return True


def mk(sym, i, side, stop, tgt, hold):
    stop = max(1, int(round(stop))); tgt = max(1, int(round(tgt)))
    return Signal(sym, i, side, stop, tgt, int(hold))


def bars_at(ctx, sym, hh, mm):
    """Indices of bars whose broker open time is hh:mm."""
    b = ctx.data[sym]
    return [i for i in range(b.n) if b.ts[i].hour == hh and b.ts[i].minute == mm]


def day_bar(ctx, sym, i, hh, mm):
    """Index of bar on the same broker date as bar i with open time hh:mm, or None."""
    b = ctx.data[sym]
    t = b.ts[i].replace(hour=hh, minute=mm)
    return ctx.idx[sym].get(t)
