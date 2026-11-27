"""Internal development backtester + data helpers (stdlib only, deterministic, causal).

CONVENTIONS
- Bars are M15 BID bars keyed by broker_time (string 'YYYY.MM.DD HH:MM:SS', open time of bar).
- A strategy sees bars[0..i] only and emits a signal for bar i (signal_bar_open = bar i open time).
- Fill = OPEN of bar i+1 (never bar i). Bid-only data => ask = bid + modelled spread.
- BUY: enter at ask(open i+1) = open_bid + spread; stop/target tested on BID highs/lows
  (exit sells at bid). SELL: enter at bid open; stop/target tested on ASK = bid + spread.
- If stop and target are both inside one bar, STOP is assumed hit first (conservative).
- Stop/target fill at their level (no gap improvement); if bar opens beyond stop, filled at open (gap loss).
- Time exit: at close of the max_hold_bars-th bar after entry bar (entry bar counts as bar 1), at bid/ask.
- Force flat at the last bar before any gap > 60 minutes (weekend/holiday gaps) to avoid gap risk.
- 0.01 lot = 1000 units; USD-quote pip value = $0.10/pip. Commission modelled $0.07 per 0.01-lot round trip
  (hypothesis of $7/lot RT; NOT verified broker terms).
- Spread model (HYPOTHESES, pips): base per pair, x2 on hours 23:00-00:59 broker (rollover/thin), plus
  scenario multipliers. Historical spread_points column is NOT used as cost (often 0).
- One position per symbol: strategies use emit() cooldown = 1 + max_hold bars, so signals never overlap.
"""
import csv, os, math
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SYMS = ["AUDUSD", "NZDUSD", "EURUSD", "GBPUSD"]
FMT = "%Y.%m.%d %H:%M:%S"
PIP = 0.0001
PIP_USD = 0.10          # per pip per 0.01 lot, USD-quote
COMMISSION = 0.07       # $ per round trip per 0.01 lot (hypothesis)
BASE_SPREAD = {"EURUSD": 0.7, "GBPUSD": 1.0, "AUDUSD": 1.0, "NZDUSD": 1.4}  # pips, hypotheses
SCEN = {"base": (1.0, 0.0), "stress": (1.5, 0.3)}   # (spread multiplier, extra slippage pips per side)
START_TRADING = "2023.01.01 00:00:00"   # 2022 = warm-up only


class Bars:
    """Column store for one symbol."""
    def __init__(self, sym):
        self.sym = sym
        t, o, h, l, c, v = [], [], [], [], [], []
        with open(os.path.join(ROOT, "DATA", f"{sym}_M15_BID_DEV_ONLY.csv")) as fh:
            for r in csv.DictReader(fh):
                t.append(r["broker_time"]); o.append(float(r["open_bid"])); h.append(float(r["high_bid"]))
                l.append(float(r["low_bid"])); c.append(float(r["close_bid"])); v.append(int(r["tick_volume"]))
        self.t, self.o, self.h, self.l, self.c, self.v = t, o, h, l, c, v
        self.n = len(t)
        self.dt = [datetime.strptime(s, FMT) for s in t]
        self.hour = [d.hour for d in self.dt]
        self.minute = [d.minute for d in self.dt]
        self.wd = [d.weekday() for d in self.dt]
        self.date = [s[:10] for s in t]
        self.idx = {s: i for i, s in enumerate(t)}
        # gap flag: bar i is last before a >60min gap (or last bar)
        self.pre_gap = [False] * self.n
        for i in range(self.n - 1):
            if (self.dt[i + 1] - self.dt[i]).total_seconds() > 3600:
                self.pre_gap[i] = True
        self.pre_gap[-1] = True


_cache = {}
def load(sym):
    if sym not in _cache: _cache[sym] = Bars(sym)
    return _cache[sym]


def atr_series(b, n=14):
    """Wilder-style ATR in price units using only bars <= i (causal). NaN before warm-up."""
    out = [float("nan")] * b.n
    a = None
    for i in range(1, b.n):
        tr = max(b.h[i] - b.l[i], abs(b.h[i] - b.c[i - 1]), abs(b.l[i] - b.c[i - 1]))
        a = tr if a is None else (a * (n - 1) + tr) / n
        if i >= n: out[i] = a
    return out


def ema_series(x, n):
    k = 2.0 / (n + 1); out = []; e = None
    for v in x:
        e = v if e is None else e + k * (v - e)
        out.append(e)
    return out


class Emitter:
    """Collects signals with a per-symbol cooldown so signals never overlap."""
    def __init__(self, sid):
        self.sid = sid; self.rows = []; self.free_at = {}

    def emit(self, b, i, side, stop_pips, target_pips, max_hold):
        if b.t[i] < START_TRADING or i + 1 >= b.n: return False
        if i < self.free_at.get(b.sym, -1): return False
        if not (stop_pips > 0 and target_pips > 0 and max_hold > 0): return False
        if b.pre_gap[i]: return False    # next bar after a gap is not a valid fill
        self.rows.append((self.sid, b.sym, b.t[i], side, round(stop_pips, 1), round(target_pips, 1), int(max_hold)))
        self.free_at[b.sym] = i + 1 + int(max_hold)
        return True


def spread_pips(sym, hour, scen):
    m, _ = SCEN[scen]
    s = BASE_SPREAD[sym] * (2.0 if hour in (23, 0) else 1.0)
    return s * m


def simulate(rows, scen="base"):
    """rows: list of signal tuples. Returns list of trade dicts (net $ at 0.01 lot)."""
    trades = []
    for (sid, sym, sig_t, side, stop, tgt, hold) in rows:
        b = load(sym); i = b.idx[sig_t]; e = i + 1
        sp = spread_pips(sym, b.hour[e], scen) * PIP
        slip = SCEN[scen][1] * PIP
        if side == "BUY":
            entry = b.o[e] + sp + slip
            stop_px, tgt_px = entry - stop * PIP, entry + tgt * PIP
        else:
            entry = b.o[e] - slip
            stop_px, tgt_px = entry + stop * PIP, entry - tgt * PIP
        exit_px = None; reason = None; j = e
        last = min(e + hold - 1, b.n - 1)
        while True:
            spj = spread_pips(sym, b.hour[j], scen) * PIP
            if side == "BUY":
                lo, hi = b.l[j], b.h[j]            # bid
                if j == e and b.o[j] <= stop_px: exit_px, reason = b.o[j], "stop_gap"
                elif lo <= stop_px: exit_px, reason = stop_px, "stop"
                elif hi >= tgt_px: exit_px, reason = tgt_px, "target"
            else:
                lo, hi = b.l[j] + spj, b.h[j] + spj  # ask
                if hi >= stop_px: exit_px, reason = stop_px, "stop"
                elif lo <= tgt_px: exit_px, reason = tgt_px, "target"
            if exit_px is not None: break
            if j >= last or b.pre_gap[j]:
                exit_px = b.c[j] if side == "BUY" else b.c[j] + spj
                reason = "time" if j >= last else "gap_flat"
                break
            j += 1
        if side == "BUY": exit_px -= slip
        else: exit_px += slip
        pips = ((exit_px - entry) if side == "BUY" else (entry - exit_px)) / PIP
        net = pips * PIP_USD - COMMISSION
        trades.append(dict(sid=sid, sym=sym, side=side, sig_t=sig_t, entry_i=e, exit_i=j, reason=reason,
                           pips=pips, net=net, year=sig_t[:4], entry_t=b.t[e], exit_t=b.t[j],
                           stop=stop, risk=stop * PIP_USD))
    return trades


_DAYS = None


def daily_equity(trades, balance=5000.0):
    """Daily mark-to-market equity using last bid close of each date (closed + floating)."""
    if not trades: return [], 0.0, 0.0
    global _DAYS
    if _DAYS is None:   # memoised (audit pass: performance only, result-identical)
        _DAYS = sorted({d for s in SYMS for d in load(s).date if "2023.01.01" <= d <= "2024.12.31"})
    days = _DAYS
    pnl_delta = {d: 0.0 for d in days}
    # realized at exit date; floating approximated per held day via close mark
    float_by_day = {d: 0.0 for d in days}
    for tr in trades:
        b = load(tr["sym"]); lastc = {}
        for k in range(tr["entry_i"], tr["exit_i"] + 1): lastc[b.date[k]] = k
        ed = b.date[tr["exit_i"]]
        entry_px = None
        # recompute entry price from pips/exit is awkward; use bid open as reference plus modelled costs folded at exit
        ref = b.o[tr["entry_i"]]
        for d, k in lastc.items():
            if d == ed or d not in float_by_day: continue
            mv = (b.c[k] - ref) / PIP if tr["side"] == "BUY" else (ref - b.c[k]) / PIP
            float_by_day[d] += mv * PIP_USD
        if ed in pnl_delta: pnl_delta[ed] += tr["net"]
    eq = []; bal = balance
    for d in days:
        bal_close = bal + pnl_delta[d]
        eq.append((d, bal_close + float_by_day[d]))
        bal = bal_close
    peak = balance; mdd = 0.0
    for _, e in eq:
        peak = max(peak, e); mdd = max(mdd, peak - e)
    return eq, mdd, bal


def stats(trades):
    n = len(trades)
    if n == 0: return dict(n=0, net=0.0, exp_pips=0.0, pf=0.0, win=0.0, sharpe_trade=0.0, t=0.0)
    net = sum(t["net"] for t in trades); pips = [t["pips"] for t in trades]
    gw = sum(t["net"] for t in trades if t["net"] > 0); gl = -sum(t["net"] for t in trades if t["net"] < 0)
    m = sum(pips) / n
    sd = math.sqrt(sum((p - m) ** 2 for p in pips) / (n - 1)) if n > 1 else 0.0
    return dict(n=n, net=round(net, 2), exp_pips=round(m, 3), pf=round(gw / gl, 3) if gl > 0 else float("inf"),
                win=round(sum(1 for t in trades if t["net"] > 0) / n, 3),
                t=round(m / (sd / math.sqrt(n)), 2) if sd > 0 else 0.0)


def write_signals(sid, rows):
    p = os.path.join(ROOT, "outputs", "signals", f"{sid}.csv")
    with open(p, "w", newline="") as fh:
        fh.write("strategy_id,symbol,signal_bar_open,side,stop_pips,target_pips,max_hold_bars\n")
        for r in rows: fh.write(",".join(str(x) for x in r) + "\n")
    return p
