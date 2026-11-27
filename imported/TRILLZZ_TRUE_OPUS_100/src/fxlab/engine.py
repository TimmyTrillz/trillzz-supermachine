"""Internal development backtester (NOT the referee engine, NOT tick-based).

Execution assumptions (hypotheses, not verified broker terms) are documented in outputs/ENGINE_AUDIT.md.

Signal contract: Signal(symbol, i, side, stop_pips, target_pips, max_hold_bars) where i is the index of the
last fully completed M15 bar used for the decision. Fill happens at bar j = i + 1 open. Never earlier.

Prices: input is BID OHLC. ask = bid + spread_k where spread_k is the assumed all-in spread for bar k.
 BUY : entry = ask_open[j] + slip ; exit on bid. stop if bid_low <= stop, target if bid_high >= target.
 SELL: entry = bid_open[j] - slip ; exit on ask. stop if ask_high >= stop, target if ask_low <= target.
 Same-bar stop & target -> STOP assumed first (conservative). Gap through a level -> fill at that bar's open.
 Time exit: close of bar j + max_hold - 1 (bid for BUY exit, ask for SELL exit).
 Commission charged per round turn in USD.
"""
from collections import namedtuple, defaultdict

from .data import PIP

Signal = namedtuple("Signal", "symbol i side stop_pips target_pips max_hold")
Trade = namedtuple("Trade", "strategy_id symbol sig_i entry_i exit_i side entry exit stop_pips target_pips "
                            "max_hold reason pnl_pips pnl_usd truncated")

LOT_UNITS = 1000  # 0.01 lot
USD_PER_PIP = LOT_UNITS * PIP  # = $0.10 for USD-quote pairs


class CostModel:
    """All-in cost hypothesis.

    spread_pips[sym]     : assumed typical retail spread when markets are liquid
    rollover_mult        : multiplier applied for broker hours 23:00-00:59 (NY 5pm rollover; spreads widen)
    use_recorded_max     : effective spread = max(assumed, recorded spread_points/10)
    entry_slip_pips      : adverse slippage on market entries
    stop_slip_pips       : extra adverse slippage on stop exits
    commission_usd_rt    : commission per round turn for 0.01 lot
    """

    def __init__(self, name, spread_pips, rollover_mult=2.0, use_recorded_max=True,
                 entry_slip_pips=0.1, stop_slip_pips=0.3, commission_usd_rt=0.07):
        self.name = name
        self.spread_pips = spread_pips
        self.rollover_mult = rollover_mult
        self.use_recorded_max = use_recorded_max
        self.entry_slip_pips = entry_slip_pips
        self.stop_slip_pips = stop_slip_pips
        self.commission_usd_rt = commission_usd_rt

    def spread(self, b, k):
        s = self.spread_pips[b.symbol]
        hr = b.ts[k].hour
        if hr == 23 or hr == 0:
            s *= self.rollover_mult
        if self.use_recorded_max:
            s = max(s, b.spr_pts[k] / 10.0)
        return s * PIP

    def describe(self):
        return (f"{self.name}: spread_pips={self.spread_pips}, rollover_mult(23:00-00:59)={self.rollover_mult}, "
                f"max(assumed, recorded)={self.use_recorded_max}, entry_slip={self.entry_slip_pips}p, "
                f"stop_slip={self.stop_slip_pips}p, commission=${self.commission_usd_rt}/0.01-lot RT")


BASE = CostModel("BASE", {"EURUSD": 1.0, "GBPUSD": 1.4, "AUDUSD": 1.2, "NZDUSD": 1.6})
STRESS = CostModel("STRESS", {"EURUSD": 1.6, "GBPUSD": 2.2, "AUDUSD": 2.0, "NZDUSD": 2.6},
                   rollover_mult=3.0, entry_slip_pips=0.3, stop_slip_pips=1.0, commission_usd_rt=0.10)
ZERO = CostModel("ZERO_DIAGNOSTIC", {"EURUSD": 0.0, "GBPUSD": 0.0, "AUDUSD": 0.0, "NZDUSD": 0.0},
                 rollover_mult=1.0, use_recorded_max=False, entry_slip_pips=0.0, stop_slip_pips=0.0,
                 commission_usd_rt=0.0)


def simulate_one(b, sig, cost, strategy_id):
    j = sig.i + 1
    if j >= b.n:
        return None
    slip_e = cost.entry_slip_pips * PIP
    slip_s = cost.stop_slip_pips * PIP
    last = min(j + sig.max_hold - 1, b.n - 1)
    truncated = (j + sig.max_hold - 1) > b.n - 1
    if sig.side == "BUY":
        entry = b.o[j] + cost.spread(b, j) + slip_e
        stop = entry - sig.stop_pips * PIP
        tgt = entry + sig.target_pips * PIP
        exit_px, reason, k_exit = None, None, last
        for k in range(j, last + 1):
            o, h, l = b.o[k], b.h[k], b.l[k]
            if k > j and o <= stop:
                exit_px, reason = o - slip_s, "STOP_GAP"; k_exit = k; break
            if k > j and o >= tgt:
                exit_px, reason = o, "TARGET_GAP"; k_exit = k; break
            if l <= stop:
                exit_px, reason = stop - slip_s, "STOP"; k_exit = k; break
            if h >= tgt:
                exit_px, reason = tgt, "TARGET"; k_exit = k; break
        if exit_px is None:
            exit_px, reason = b.c[last], ("END_OF_DATA" if truncated else "TIME")
        pnl = (exit_px - entry) / PIP
    else:
        entry = b.o[j] - slip_e
        stop = entry + sig.stop_pips * PIP
        tgt = entry - sig.target_pips * PIP
        exit_px, reason, k_exit = None, None, last
        for k in range(j, last + 1):
            s = cost.spread(b, k)
            o, h, l = b.o[k] + s, b.h[k] + s, b.l[k] + s  # ask
            if k > j and o >= stop:
                exit_px, reason = o + slip_s, "STOP_GAP"; k_exit = k; break
            if k > j and o <= tgt:
                exit_px, reason = o, "TARGET_GAP"; k_exit = k; break
            if h >= stop:
                exit_px, reason = stop + slip_s, "STOP"; k_exit = k; break
            if l <= tgt:
                exit_px, reason = tgt, "TARGET"; k_exit = k; break
        if exit_px is None:
            exit_px, reason = b.c[last] + cost.spread(b, last), ("END_OF_DATA" if truncated else "TIME")
        pnl = (entry - exit_px) / PIP
    usd = pnl * USD_PER_PIP - cost.commission_usd_rt
    return Trade(strategy_id, b.symbol, sig.i, j, k_exit, sig.side, entry, exit_px, sig.stop_pips,
                 sig.target_pips, sig.max_hold, reason, pnl, usd, truncated)


def accept_non_overlapping(data, signals, cost, strategy_id):
    """Simulate signals in time order; drop a signal if the same strategy already holds that symbol.

    Causal: whether the previous trade has exited by bar i is known at bar i. Returns (accepted_signals, trades).
    """
    busy_until = defaultdict(lambda: -1)  # symbol -> exit bar index of open trade
    acc, trades = [], []
    for sig in sorted(signals, key=lambda s: (data[s.symbol].ts[s.i], s.symbol)):
        if sig.i <= busy_until[sig.symbol]:
            continue
        t = simulate_one(data[sig.symbol], sig, cost, strategy_id)
        if t is None:
            continue
        busy_until[sig.symbol] = t.exit_i
        acc.append(sig); trades.append(t)
    return acc, trades


def simulate_fixed(data, signals, cost, strategy_id):
    """Re-simulate an already accepted signal list under another cost model (no re-selection)."""
    out = []
    for sig in signals:
        t = simulate_one(data[sig.symbol], sig, cost, strategy_id)
        if t is not None:
            out.append(t)
    return out


def daily_equity_changes(data, trades, cost):
    """Mark-to-market P&L change per broker date (floating equity at each day's last bar close)."""
    chg = defaultdict(float)
    for t in trades:
        b = data[t.symbol]
        prev_val = 0.0  # every mark below already includes the round-turn commission
        for k in range(t.entry_i, t.exit_i + 1):
            is_day_end = (k == b.n - 1) or (b.ts[k + 1].date() != b.ts[k].date())
            if k == t.exit_i:
                val = t.pnl_usd
                chg[b.ts[k].date()] += val - prev_val
                prev_val = val
                break
            if is_day_end:
                if t.side == "BUY":
                    mtm = (b.c[k] - t.entry) / PIP
                else:
                    mtm = (t.entry - (b.c[k] + cost.spread(b, k))) / PIP
                val = mtm * USD_PER_PIP - cost.commission_usd_rt
                chg[b.ts[k].date()] += val - prev_val
                prev_val = val
    return chg
