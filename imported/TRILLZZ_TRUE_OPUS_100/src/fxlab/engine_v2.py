"""Engine v2: internal development backtester, batch 2 onwards.

v1 (`engine.py`, frozen copy `engine_v1_frozen.py`, SHA256 836e760b...) is preserved unchanged and still produces the
batch-1 record. v2 changes, all deliberate and tested in tests/test_engine_v2.py:

  V2-1 Data holes: any intraweek gap > 60 min (anything other than the normal Fri->Mon weekend close) is a DATA_HOLE.
       This includes the shared 2024-07-02 11:45 -> 2024-07-03 00:00 outage and the Christmas closures. An open trade
       is force-closed at the CLOSE of the last bar before the hole (reason GAP_EXIT), because no price is observable
       inside the hole and the referee could not act there either. New signals whose fill bar sits right after a
       hole are rejected.
  V2-2 Stale quotes: a bar with open == high == low == close AND tick_volume <= 3 is STALE. Signals on a stale bar,
       or whose fill bar is stale, are rejected.
  V2-3 Cost transparency: every trade stores spread, slippage and commission components, plus gross pips (mid-free
       bid-to-bid move) and net pips (commission converted to pips). v1 reported pnl_pips WITHOUT commission while
       pnl_usd included it. This was not a P&L error, but it made "avg pips" look 0.7 pips better than USD per trade.
       v2 reports both explicitly.
  V2-4 Account layer: daily mark-to-market equity, max concurrent positions, aggregate open stop-risk, and checks
       against HYPOTHETICAL funded-style limits (5% daily loss, 10% max drawdown on the $5,000 balance). Limits are
       reported, never relaxed, and never used to silently drop trades.
Execution rules are otherwise identical to v1: next-bar-open fill, BID data, ask = bid + spread, stop-first on
ambiguous bars, gap-through fills at the bar open, time exit at the close of bar entry+max_hold-1.
"""
from collections import namedtuple, defaultdict
from datetime import timedelta

from .data import PIP
from .engine import Signal, CostModel, BASE, STRESS, ZERO  # cost models unchanged from v1

ENGINE_VERSION = "v2.0"
LOT_UNITS = 1000
USD_PER_PIP = LOT_UNITS * PIP  # $0.10 per pip at 0.01 lot
START_BALANCE = 5000.0
HYP_DAILY_LOSS_LIMIT = 0.05 * START_BALANCE
HYP_MAX_DD_LIMIT = 0.10 * START_BALANCE

TradeV2 = namedtuple("TradeV2", "strategy_id symbol sig_i entry_i exit_i side entry exit stop_pips target_pips max_hold "
                                "reason gross_pips pnl_pips net_pips_incl_comm pnl_usd spread_entry_pips "
                                "spread_exit_pips slip_pips commission_usd truncated")


def is_weekend_gap(t0, t1):
    """Normal weekly close: last bar Friday, next bar Monday, gap < 80h."""
    return t0.weekday() == 4 and t1.weekday() == 0 and (t1 - t0) < timedelta(hours=80)


def hole_after(b):
    """hole[k] True if a DATA_HOLE starts right after bar k."""
    h = [False] * b.n
    for k in range(b.n - 1):
        d = b.ts[k + 1] - b.ts[k]
        if d > timedelta(minutes=60) and not is_weekend_gap(b.ts[k], b.ts[k + 1]):
            h[k] = True
    return h


def stale(b, k):
    return b.o[k] == b.h[k] == b.l[k] == b.c[k] and b.tv[k] <= 3


class Prepared:
    """Per-symbol cached hole flags."""

    def __init__(self, data):
        self.data = data
        self.hole = {s: hole_after(b) for s, b in data.items()}


def simulate_one(prep, sig, cost, strategy_id):
    b = prep.data[sig.symbol]
    hole = prep.hole[sig.symbol]
    j = sig.i + 1
    if j >= b.n or hole[sig.i] or stale(b, sig.i) or stale(b, j):
        return None
    slip_e = cost.entry_slip_pips * PIP
    slip_s = cost.stop_slip_pips * PIP
    last = min(j + sig.max_hold - 1, b.n - 1)
    truncated = (j + sig.max_hold - 1) > b.n - 1
    sp_e = cost.spread(b, j)
    exit_px = reason = None
    k_exit = last
    stop_hit = False
    if sig.side == "BUY":
        entry = b.o[j] + sp_e + slip_e
        stop, tgt = entry - sig.stop_pips * PIP, entry + sig.target_pips * PIP
        for k in range(j, last + 1):
            o, h, l = b.o[k], b.h[k], b.l[k]
            if k > j and o <= stop:
                exit_px, reason, k_exit, stop_hit = o - slip_s, "STOP_GAP", k, True; break
            if k > j and o >= tgt:
                exit_px, reason, k_exit = o, "TARGET_GAP", k; break
            if l <= stop:
                exit_px, reason, k_exit, stop_hit = stop - slip_s, "STOP", k, True; break
            if h >= tgt:
                exit_px, reason, k_exit = tgt, "TARGET", k; break
            if hole[k] and k < last:
                exit_px, reason, k_exit = b.c[k], "GAP_EXIT", k; break
        if exit_px is None:
            exit_px, reason = b.c[last], ("END_OF_DATA" if truncated else "TIME")
        sp_x = 0.0
        pips = (exit_px - entry) / PIP
        gross = (exit_px + (slip_s if stop_hit else 0.0) - b.o[j]) / PIP  # bid-to-bid, no spread, no slippage
    else:
        entry = b.o[j] - slip_e
        stop, tgt = entry + sig.stop_pips * PIP, entry - sig.target_pips * PIP
        sp_x = None
        for k in range(j, last + 1):
            s = cost.spread(b, k)
            o, h, l = b.o[k] + s, b.h[k] + s, b.l[k] + s
            if k > j and o >= stop:
                exit_px, reason, k_exit, stop_hit, sp_x = o + slip_s, "STOP_GAP", k, True, s; break
            if k > j and o <= tgt:
                exit_px, reason, k_exit, sp_x = o, "TARGET_GAP", k, s; break
            if h >= stop:
                exit_px, reason, k_exit, stop_hit, sp_x = stop + slip_s, "STOP", k, True, s; break
            if l <= tgt:
                exit_px, reason, k_exit, sp_x = tgt, "TARGET", k, s; break
            if hole[k] and k < last:
                exit_px, reason, k_exit, sp_x = b.c[k] + s, "GAP_EXIT", k, s; break
        if exit_px is None:
            sp_x = cost.spread(b, last)
            exit_px, reason = b.c[last] + sp_x, ("END_OF_DATA" if truncated else "TIME")
        pips = (entry - exit_px) / PIP
        gross = (b.o[j] - (exit_px - sp_x - (slip_s if stop_hit else 0.0))) / PIP
    usd = pips * USD_PER_PIP - cost.commission_usd_rt
    slip_total = cost.entry_slip_pips + (cost.stop_slip_pips if stop_hit else 0.0)
    return TradeV2(strategy_id, b.symbol, sig.i, j, k_exit, sig.side, entry, exit_px, sig.stop_pips, sig.target_pips,
                   sig.max_hold, reason, gross, pips, pips - cost.commission_usd_rt / USD_PER_PIP, usd,
                   (sp_e / PIP) if sig.side == "BUY" else 0.0, (sp_x / PIP) if sig.side == "SELL" else 0.0,
                   slip_total, cost.commission_usd_rt, truncated)


def accept_non_overlapping(prep, signals, cost, strategy_id):
    busy = defaultdict(lambda: -1)
    acc, trades, rejected = [], [], defaultdict(int)
    for sig in sorted(signals, key=lambda s: (prep.data[s.symbol].ts[s.i], s.symbol)):
        if sig.i <= busy[sig.symbol]:
            rejected["OVERLAP"] += 1; continue
        t = simulate_one(prep, sig, cost, strategy_id)
        if t is None:
            rejected["HOLE_OR_STALE_OR_END"] += 1; continue
        busy[sig.symbol] = t.exit_i
        acc.append(sig); trades.append(t)
    return acc, trades, dict(rejected)


def simulate_fixed(prep, signals, cost, strategy_id):
    out = []
    for sig in signals:
        t = simulate_one(prep, sig, cost, strategy_id)
        if t is not None:
            out.append(t)
    return out


def _mtm_usd(b, t, k, cost):
    if t.side == "BUY":
        return (b.c[k] - t.entry) / PIP * USD_PER_PIP - cost.commission_usd_rt
    return (t.entry - (b.c[k] + cost.spread(b, k))) / PIP * USD_PER_PIP - cost.commission_usd_rt


def account_path(prep, trades, cost, start, end):
    """Daily MTM equity, drawdowns, concurrency and open stop-risk for one strategy as a single $5,000 account."""
    chg = defaultdict(float)
    events = []  # (timestamp, +1/-1, stop_risk_usd)
    for t in trades:
        b = prep.data[t.symbol]
        prev = 0.0
        events.append((b.ts[t.entry_i], 1, t.stop_pips * USD_PER_PIP))
        events.append((b.ts[t.exit_i] + timedelta(minutes=14, seconds=59), -1, t.stop_pips * USD_PER_PIP))
        for k in range(t.entry_i, t.exit_i + 1):
            if k == t.exit_i:
                chg[b.ts[k].date()] += t.pnl_usd - prev
                break
            if k == b.n - 1 or b.ts[k + 1].date() != b.ts[k].date():
                v = _mtm_usd(b, t, k, cost)
                chg[b.ts[k].date()] += v - prev
                prev = v
    conc = maxc = 0
    risk = maxr = 0.0
    for ts, e, r in sorted(events, key=lambda x: (x[0], x[1])):  # at equal times, exits (-1) before entries
        conc += e; risk += e * r
        maxc = max(maxc, conc); maxr = max(maxr, risk)
    d, eq, peak, mdd, worst = start, START_BALANCE, START_BALANCE, 0.0, 0.0
    series = []
    while d <= end:
        if d.weekday() < 5:
            x = chg.get(d, 0.0)
            eq += x; series.append((d, eq))
            worst = min(worst, x)
            peak = max(peak, eq); mdd = max(mdd, peak - eq)
        d += timedelta(days=1)
    return {"series": series, "end_equity": eq, "max_dd_usd": mdd, "max_dd_pct": 100 * mdd / START_BALANCE,
            "worst_day_usd": worst, "max_concurrent_positions": maxc, "max_open_stop_risk_usd": maxr,
            "breach_hyp_daily_loss_5pct": worst < -HYP_DAILY_LOSS_LIMIT,
            "breach_hyp_max_dd_10pct": mdd > HYP_MAX_DD_LIMIT}


def funded_feasibility(trades, acct, risk_pct=0.5):
    """What lot size would risk `risk_pct`% of $5,000 per trade, and what would the 0.01-lot drawdown scale to?

    HYPOTHETICAL. The research result stays at 0.01 lot; this is only a feasibility check against generic funded-style
    limits (5% daily loss, 10% total drawdown). It is not any specific firm's rules and not a recommendation.
    """
    if not trades:
        return None
    stops = sorted(t.stop_pips for t in trades)
    med = stops[len(stops) // 2]
    risk_usd = START_BALANCE * risk_pct / 100
    lots = risk_usd / (med * 10.0)  # $10 per pip per 1.00 lot
    lots_rounded = max(0.01, round(lots, 2))
    scale = lots_rounded / 0.01
    return {"median_stop_pips": med, "lot_for_risk": lots_rounded, "risk_pct": risk_pct,
            "scale_vs_0.01": scale, "scaled_max_dd_usd": acct["max_dd_usd"] * scale,
            "scaled_max_dd_pct": acct["max_dd_pct"] * scale, "scaled_worst_day_usd": acct["worst_day_usd"] * scale,
            "would_breach_10pct_dd": acct["max_dd_usd"] * scale > HYP_MAX_DD_LIMIT,
            "would_breach_5pct_daily": -acct["worst_day_usd"] * scale > HYP_DAILY_LOSS_LIMIT,
            "min_lot_ok": lots >= 0.01}
