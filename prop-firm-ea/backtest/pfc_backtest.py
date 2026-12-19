"""
Python replica of PropFirmChallengeEA.mq5 for backtesting on MetaQuotes-Demo M15 bars.

Why this exists: the MT5 Strategy Tester cannot run on this machine without an account in the
portable tester copy (main terminal hosts a live demo forward test and must not be restarted).
This replica follows the EA logic line by line; its known differences from the MT5 tester are
listed in SUMMARY.md (M15 bar path instead of ticks, bar spreads floored, no swaps).

Price path inside each M15 bar: bullish bar O->L->H->C, bearish bar O->H->L->C (bid prices).
Events (SL, TP, partial, guard levels) are taken in the order the path meets them.
"""
from __future__ import annotations
import glob, os, math
from dataclasses import dataclass, field, replace
import numpy as np
import pandas as pd

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "data", "mt5_hist_copy_20261212")

# ----------------------------------------------------------------------------------------------
# Symbol specs and costs
# ----------------------------------------------------------------------------------------------
@dataclass
class Spec:
    point: float
    digits: int
    contract: float
    usd_quote: bool          # True: profit currency USD.  False: USDJPY (profit in JPY)
    spread_floor_pts: float  # bar spreads in the export are minimum spreads; floor them
    slip_pts: float          # slippage per market fill / stop fill (points)
    comm_per_lot_side: float # forex: USD per lot per side
    comm_pct_side: float     # gold: fraction of notional per side
    leverage: float

SPECS = {
    "EURUSD": Spec(1e-5, 5, 100000, True, 6, 3, 7.0, 0.0, 100),
    "GBPUSD": Spec(1e-5, 5, 100000, True, 9, 3, 7.0, 0.0, 100),
    "USDJPY": Spec(1e-3, 3, 100000, False, 8, 3, 7.0, 0.0, 100),
    "XAUUSD": Spec(1e-2, 2, 100, True, 20, 5, 0.0, 0.000016, 30),
}

# ----------------------------------------------------------------------------------------------
# Inputs (mirror of the EA's inputs)
# ----------------------------------------------------------------------------------------------
@dataclass
class Inputs:
    phase: int = 0                 # 0 = Phase 1 (8%), 1 = Phase 2 (5%), 2 = Funded (no target)
    initial: float = 10000.0
    target_p1: float = 8.0
    target_p2: float = 5.0
    daily_stop_pct: float = 3.5
    max_stop_pct: float = 8.0
    reset_hour: int = 0
    min_days: int = 5
    risk_pct: float = 0.75
    dd_risk_mult: float = 0.5
    max_trades_day: int = 3
    max_losses_day: int = 2
    max_spread_pts: int = 30
    trend_tf_min: int = 60
    entry_tf_min: int = 15
    trend_fast: int = 50
    trend_slow: int = 200
    entry_ema: int = 21
    rsi_period: int = 14
    rsi_long_min: float = 45.0
    rsi_long_max: float = 70.0
    atr_period: int = 14
    swing_bars: int = 5
    sl_buffer_atr: float = 0.3
    sl_min_atr: float = 1.0
    sl_max_atr: float = 3.0
    rr: float = 2.0
    use_partial: bool = True
    partial_at_r: float = 1.0
    partial_pct: float = 50.0
    trail_atr: float = 0.0
    start_hour: int = 8
    end_hour: int = 19
    friday_close: bool = True
    friday_close_hour: int = 20
    friday_no_new_hour: int = 15
    cost_mult: float = 1.0         # stress: multiplies spread floor and slippage

# ----------------------------------------------------------------------------------------------
# Data and indicators
# ----------------------------------------------------------------------------------------------
_cache: dict = {}

def load_m15(sym: str, y0: int, y1: int) -> pd.DataFrame:
    key = (sym, y0, y1)
    if key in _cache:
        return _cache[key]
    files = [os.path.join(DATA_DIR, f"{sym}_M15_{y}.csv") for y in range(y0, y1 + 1)]
    df = pd.concat([pd.read_csv(f) for f in files if os.path.exists(f)], ignore_index=True)
    df["time"] = pd.to_datetime(df["server_time"], format="%Y.%m.%d %H:%M")
    df = df.drop_duplicates("time").sort_values("time").reset_index(drop=True)
    _cache[key] = df
    return df

def resample(df: pd.DataFrame, minutes: int) -> pd.DataFrame:
    if minutes == 15:
        return df[["time", "open", "high", "low", "close"]].copy()
    g = df.set_index("time").resample(f"{minutes}min", label="left", closed="left")
    o = g.agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna().reset_index()
    return o

def ema(x: pd.Series, n: int) -> np.ndarray:
    return x.ewm(span=n, adjust=False).mean().to_numpy()

def rsi_wilder(c: pd.Series, n: int) -> np.ndarray:
    d = c.diff()
    up = d.clip(lower=0).ewm(alpha=1.0 / n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1.0 / n, adjust=False).mean()
    rs = up / dn.replace(0, np.nan)
    return (100 - 100 / (1 + rs)).fillna(50).to_numpy()

def atr_sma(h, l, c, n: int) -> np.ndarray:   # MT5 iATR = simple average of true range
    pc = c.shift(1)
    tr = pd.concat([h - l, (h - pc).abs(), (l - pc).abs()], axis=1).max(axis=1)
    return tr.rolling(n).mean().to_numpy()

def build_frame(sym: str, inp: Inputs, y0: int, y1: int) -> dict:
    """Per M15 bar: OHLC, spread, and the EA's signal inputs as known at that bar's open."""
    m15 = load_m15(sym, y0, y1)
    ent = resample(m15, inp.entry_tf_min)
    trd = resample(m15, inp.trend_tf_min)
    # entry-TF indicators on closed bars
    ent["ema"] = ema(ent["close"], inp.entry_ema)
    ent["rsi"] = rsi_wilder(ent["close"], inp.rsi_period)
    ent["atr"] = atr_sma(ent["high"], ent["low"], ent["close"], inp.atr_period)
    trd["tf"] = ema(trd["close"], inp.trend_fast)
    trd["ts"] = ema(trd["close"], inp.trend_slow)

    # Entry checks happen at the first tick of each new entry-TF bar.  Values at "shift 1".
    e = ent
    sb = inp.swing_bars
    low_min = e["low"].rolling(sb).min().shift(1)    # bars 1..sb
    high_max = e["high"].rolling(sb).max().shift(1)
    sig = pd.DataFrame({
        "time": e["time"],
        "ema1": e["ema"].shift(1), "rsi1": e["rsi"].shift(1), "rsi2": e["rsi"].shift(2),
        "atr1": e["atr"].shift(1),
        "o1": e["open"].shift(1), "h1": e["high"].shift(1), "l1": e["low"].shift(1), "c1": e["close"].shift(1),
        "swlo": low_min, "swhi": high_max,
    })
    # trend TF bar closed when its start + tf <= now
    trd["avail"] = trd["time"] + pd.Timedelta(minutes=inp.trend_tf_min)
    tr = trd[["avail", "tf", "ts", "close"]].rename(columns={"close": "htfc"})
    sig = pd.merge_asof(sig.sort_values("time"), tr.sort_values("avail"), left_on="time", right_on="avail",
                        direction="backward")
    up = (sig.tf > sig.ts) & (sig.htfc > sig.tf)
    dn = (sig.tf < sig.ts) & (sig.htfc < sig.tf)
    a = sig.atr1
    lmin, lmax = inp.rsi_long_min, inp.rsi_long_max
    longsig = up & (sig.l1 <= sig.ema1 + 0.1 * a) & (sig.c1 > sig.ema1) & (sig.c1 > sig.o1) \
        & (sig.rsi1 > lmin) & (sig.rsi1 < lmax) & (sig.rsi1 > sig.rsi2)
    shortsig = dn & (sig.h1 >= sig.ema1 - 0.1 * a) & (sig.c1 < sig.ema1) & (sig.c1 < sig.o1) \
        & (sig.rsi1 < 100 - lmin) & (sig.rsi1 > 100 - lmax) & (sig.rsi1 < sig.rsi2)
    sig["dir"] = np.where(longsig, 1, np.where(shortsig, -1, 0))
    sig.loc[a.isna() | sig.tf.isna() | (a <= 0), "dir"] = 0

    m = m15[["time", "open", "high", "low", "close", "spread_points"]].copy()
    m = pd.merge(m, sig[["time", "dir", "atr1", "swlo", "swhi"]], on="time", how="left")
    # ATR (entry TF, shift 1) known at every M15 bar for trailing: forward fill
    atr_known = pd.merge_asof(m[["time"]], sig[["time", "atr1"]].rename(columns={"atr1": "atrk"}), on="time")
    m["atrk"] = atr_known["atrk"].to_numpy()
    m["dir"] = m["dir"].fillna(0).astype(int)
    return {
        "t": m["time"].to_numpy(), "o": m["open"].to_numpy(), "h": m["high"].to_numpy(),
        "l": m["low"].to_numpy(), "c": m["close"].to_numpy(), "spr": m["spread_points"].to_numpy(float),
        "dir": m["dir"].to_numpy(), "atr": m["atr1"].to_numpy(), "atrk": m["atrk"].to_numpy(),
        "swlo": m["swlo"].to_numpy(), "swhi": m["swhi"].to_numpy(),
        "newbar": m["time"].isin(set(sig["time"])).to_numpy(),
    }

# ----------------------------------------------------------------------------------------------
# Simulation
# ----------------------------------------------------------------------------------------------
@dataclass
class Pos:
    sym: str
    d: int
    open: float
    lots: float
    sl: float
    tp: float
    R: float
    t_open: object
    ping: bool = False
    pnl: float = 0.0   # realised net incl. commission (for win-rate)

class Account:
    def __init__(self, inp: Inputs):
        self.inp = inp
        self.bal = inp.initial
        self.init = inp.initial
        self.pos: dict[str, Pos] = {}
        self.last_bid: dict[str, float] = {}
        self.last_spr: dict[str, float] = {}
        self.deals: list = []      # (time, sym, pl) closing deals
        self.trades: list = []     # closed positions summary
        self.entries: list = []    # (time, sym)
        self.daykey = None
        self.dayref = inp.initial
        self.day_locked = False
        self.acc_locked = False
        self.target_hit = False
        self.target_time = None
        self.day_trades: dict = {}
        self.day_losses: dict = {}
        self.trade_days: set = set()
        self.eq_peak = inp.initial
        self.max_eq_dd = 0.0
        self.bal_peak = inp.initial
        self.max_bal_dd = 0.0
        self.day_min_eq = {}      # daykey -> (dayref, min equity)
        self.min_eq = inp.initial
        self.breach_daily = False
        self.breach_max = False

    # --- money helpers
    def usd(self, sym, quote_amount, price):
        return quote_amount if SPECS[sym].usd_quote else quote_amount / price

    def comm(self, sym, lots, price):
        s = SPECS[sym]
        if s.comm_pct_side > 0:
            return lots * s.contract * price * s.comm_pct_side
        return lots * s.comm_per_lot_side

    def floating(self, sym, p: Pos, bid, spr_px):
        exitpx = bid if p.d > 0 else bid + spr_px
        return self.usd(sym, (exitpx - p.open) * p.d * SPECS[sym].contract * p.lots, bid)

    def equity(self, override=None):
        eq = self.bal
        for s, p in self.pos.items():
            if override and s == override[0]:
                bid, spx = override[1], override[2]
            else:
                bid, spx = self.last_bid[s], self.last_spr[s]
            eq += self.floating(s, p, bid, spx)
        return eq

    def target_level(self):
        i = self.inp
        t = i.target_p1 if i.phase == 0 else (i.target_p2 if i.phase == 1 else 0.0)
        return self.init * (1 + t / 100) if t > 0 else 0.0

    def max_floor(self):
        return self.init * (1 - self.inp.max_stop_pct / 100)

    def daily_floor(self):
        return self.dayref - self.init * self.inp.daily_stop_pct / 100

    # --- trade ops
    def close(self, sym, t, exit_bid, spr_px, lots=None, why=""):
        p = self.pos[sym]
        lots = p.lots if lots is None else lots
        exitpx = exit_bid if p.d > 0 else exit_bid + spr_px
        pl = self.usd(sym, (exitpx - p.open) * p.d * SPECS[sym].contract * lots, exit_bid)
        pl -= self.comm(sym, lots, exitpx)
        self.bal += pl
        p.pnl += pl
        self.deals.append((t, sym, pl, p.ping))
        dk = self.daykey
        if not p.ping and pl < 0:
            self.day_losses[(dk, sym)] = self.day_losses.get((dk, sym), 0) + 1
        p.lots = round(p.lots - lots, 2)
        if p.lots <= 1e-9:
            if not p.ping:
                self.trades.append((p.t_open, t, sym, p.d, p.pnl, why))
            del self.pos[sym]
        self.bal_peak = max(self.bal_peak, self.bal)
        self.max_bal_dd = max(self.max_bal_dd, (self.bal_peak - self.bal) / self.bal_peak)

    def close_all(self, t, why, cur_sym=None, cur_bid=None, cur_spx=None):
        sp = SPECS
        for s in list(self.pos.keys()):
            if s == cur_sym:
                bid, spx = cur_bid, cur_spx
            else:
                bid, spx = self.last_bid[s], self.last_spr[s]
            slip = sp[s].slip_pts * sp[s].point * self.inp.cost_mult
            p = self.pos[s]
            self.close(s, t, bid - slip * p.d, spx, why=why)

    def track_equity(self, eq):
        self.eq_peak = max(self.eq_peak, eq)
        self.max_eq_dd = max(self.max_eq_dd, (self.eq_peak - eq) / self.eq_peak)
        self.min_eq = min(self.min_eq, eq)
        dr, mn = self.day_min_eq.get(self.daykey, (self.dayref, eq))
        self.day_min_eq[self.daykey] = (self.dayref, min(mn, eq))
        if eq <= self.dayref - 0.05 * self.init:
            self.breach_daily = True
        if eq <= self.init * 0.90:
            self.breach_max = True


def run(syms, inp: Inputs, start, end, y0=None, y1=None, frames=None, stop_at_target=True):
    """Simulate the EA on one or several symbols sharing one account between start and end (server time)."""
    start = pd.Timestamp(start); end = pd.Timestamp(end)
    if y0 is None:
        y0, y1 = start.year - 1, end.year
    if frames is None:
        frames = {s: build_frame(s, inp, y0, y1) for s in syms}
    acc = Account(inp)
    # merged timeline
    events = []
    for s in syms:
        f = frames[s]
        t = f["t"]
        i0 = np.searchsorted(t, np.datetime64(start)); i1 = np.searchsorted(t, np.datetime64(end))
        for i in range(i0, i1):
            events.append((t[i], s, i))
    events.sort(key=lambda x: (x[0], x[1]))
    tgt = acc.target_level()

    for (tt, s, i) in events:
        f = frames[s]; sp = SPECS[s]; pt = sp.point
        cm = inp.cost_mult
        spr_pts = max(f["spr"][i], sp.spread_floor_pts * cm)
        spx = spr_pts * pt
        slip = sp.slip_pts * pt * cm
        o, h, l, c = f["o"][i], f["h"][i], f["l"][i], f["c"][i]
        ts = pd.Timestamp(tt)
        # --- new day (reset hour)
        dk = (ts - pd.Timedelta(hours=inp.reset_hour)).date()
        acc.last_bid[s] = o; acc.last_spr[s] = spx
        if dk != acc.daykey:
            acc.daykey = dk
            eq0 = acc.equity()
            acc.dayref = max(acc.bal, eq0)
            acc.day_locked = False
        wd = ts.weekday()   # Mon=0
        hr = ts.hour

        # --- open tick: guards, friday exit, then entry on new bar
        def guards(bid, spx_):
            eq = acc.equity((s, bid, spx_))
            acc.track_equity(eq)
            if not acc.acc_locked and eq <= acc.max_floor():
                acc.close_all(ts, "maxguard", s, bid, spx_); acc.acc_locked = True
            if not acc.day_locked and eq <= acc.daily_floor():
                acc.close_all(ts, "dayguard", s, bid, spx_); acc.day_locked = True
            if tgt > 0 and not acc.target_hit and (eq >= tgt or acc.bal >= tgt):
                acc.close_all(ts, "target", s, bid, spx_); acc.target_hit = True; acc.target_time = ts

        guards(o, spx)
        if s in acc.pos and inp.friday_close and wd == 4 and hr >= inp.friday_close_hour:
            acc.close(s, ts, o - slip * acc.pos[s].d, spx, why="friday")
        if s in acc.pos and acc.pos[s].ping:
            acc.close(s, ts, o - slip, spx, why="ping")

        if acc.target_hit and stop_at_target:
            if len(acc.trade_days) >= inp.min_days:
                break
            # ping: one tiny trade per weekday in session until min days met (cost ignored, ~ $0.2)
            if 0 <= wd <= 4 and inp.start_hour <= hr < inp.end_hour and dk not in acc.trade_days:
                acc.trade_days.add(dk)
            continue
        if acc.acc_locked:
            break

        if (not acc.acc_locked and not acc.day_locked and not acc.target_hit and f["newbar"][i]
                and f["dir"][i] != 0 and s not in acc.pos):
            session = (wd <= 4) and not (wd == 4 and hr >= inp.friday_no_new_hour) and \
                ((inp.start_hour <= hr < inp.end_hour) if inp.start_hour <= inp.end_hour
                 else (hr >= inp.start_hour or hr < inp.end_hour))
            spread_ok = inp.max_spread_pts <= 0 or spr_pts <= inp.max_spread_pts
            ntr = acc.day_trades.get((dk, s), 0); nls = acc.day_losses.get((dk, s), 0)
            if session and spread_ok and ntr < inp.max_trades_day and nls < inp.max_losses_day:
                d = int(f["dir"][i]); atr = f["atr"][i]
                # risk money
                eq = acc.equity()
                risk = acc.bal * inp.risk_pct / 100
                if acc.bal < acc.init:
                    risk *= inp.dd_risk_mult
                if tgt > 0 and tgt > eq:
                    need = (tgt - eq) / inp.rr * 1.10
                    risk = min(risk, max(need, acc.init * 0.0025))
                room = min(eq - acc.daily_floor(), eq - acc.max_floor()) * 0.8
                risk = min(risk, room)
                if risk >= acc.init * inp.risk_pct / 100 * 0.25:
                    if d > 0:
                        px = o + spx + slip
                        dist = px - (f["swlo"][i] - inp.sl_buffer_atr * atr)
                    else:
                        px = o - slip
                        dist = (f["swhi"][i] + inp.sl_buffer_atr * atr) - px
                    dist = min(max(dist, inp.sl_min_atr * atr), inp.sl_max_atr * atr)
                    dist = max(dist, 2 * pt)
                    sl = round(px - d * dist, sp.digits); tpp = round(px + d * dist * inp.rr, sp.digits)
                    loss_per_lot = acc.usd(s, abs(px - sl) * sp.contract, o)
                    lots = math.floor(risk / loss_per_lot / 0.01 + 1e-9) * 0.01 if loss_per_lot > 0 else 0
                    # margin check (lots reduced while margin > 50% of free margin)
                    def margin(lt):
                        notional = lt * sp.contract * (px if sp.usd_quote else 1.0)
                        return notional / sp.leverage
                    free = eq - sum(margin_p for margin_p in [0.0])
                    while lots >= 0.01 and margin(lots) > free * 0.5:
                        lots = round(lots - 0.01, 2)
                    lots = round(lots, 2)
                    if lots >= 0.01:
                        acc.bal -= acc.comm(s, lots, px)
                        acc.pos[s] = Pos(s, d, px, lots, sl, tpp, abs(tpp - px) / inp.rr, ts, pnl=-acc.comm(s, lots, px))
                        acc.day_trades[(dk, s)] = ntr + 1
                        acc.trade_days.add(dk)
                        acc.entries.append((ts, s))

        # --- walk the intrabar path
        path = [o, l, h, c] if c >= o else [o, h, l, c]
        for k in range(1, 4):
            a, b = path[k - 1], path[k]
            # loop over events within the segment
            guard_iter = 0
            while guard_iter < 6:
                guard_iter += 1
                p = acc.pos.get(s)
                cands = []   # (distance along segment, type, trigger bid)
                up = b > a
                def add(level, typ):
                    if (up and a <= level <= b) or ((not up) and b <= level <= a):
                        cands.append((abs(level - a), typ, level))
                if p is not None:
                    if p.d > 0:
                        add(p.sl, "sl"); add(p.tp, "tp")
                        if inp.use_partial or True:
                            if p.sl < p.open:
                                add(p.open + p.R * inp.partial_at_r, "part")
                    else:
                        add(p.sl - spx, "sl"); add(p.tp - spx, "tp")
                        if p.sl > p.open:
                            add(p.open - p.R * inp.partial_at_r - spx, "part")
                    # equity guard levels: find bid where equity hits floors / target
                    other = acc.equity() - acc.floating(s, p, acc.last_bid[s], spx) if False else None
                    base = acc.bal
                    for s2, p2 in acc.pos.items():
                        if s2 != s:
                            base += acc.floating(s2, p2, acc.last_bid[s2], acc.last_spr[s2])
                    # floating(s) = usd((exitpx - open)*d*contract*lots); solve for bid
                    k_ = sp.contract * p.lots
                    def bid_for_eq(target_eq):
                        need = target_eq - base   # quote->usd: for JPY approx with current price a
                        q = need if sp.usd_quote else need * a
                        exitpx = p.open + q / (p.d * k_)
                        return exitpx if p.d > 0 else exitpx - spx
                    if not acc.acc_locked:
                        add(bid_for_eq(acc.max_floor()), "maxguard")
                    if not acc.day_locked:
                        add(bid_for_eq(acc.daily_floor()), "dayguard")
                    if tgt > 0 and not acc.target_hit:
                        add(bid_for_eq(tgt), "target")
                if not cands:
                    break
                cands.sort(key=lambda x: x[0])
                _, typ, lev = cands[0]
                if typ == "sl":
                    acc.close(s, ts, lev - slip * p.d, spx, why="sl")
                elif typ == "tp":
                    acc.close(s, ts, lev, spx, why="tp")
                elif typ == "part":
                    if inp.use_partial:
                        part = math.floor(p.lots * inp.partial_pct / 100 / 0.01 + 1e-9) * 0.01
                        if part >= 0.01 and p.lots - part >= 0.01 - 1e-9:
                            acc.close(s, ts, lev - slip * p.d, spx, lots=round(part, 2), why="partial")
                    p.sl = round(p.open + spx * p.d, sp.digits)
                elif typ in ("maxguard", "dayguard", "target"):
                    acc.last_bid[s] = lev
                    acc.track_equity(acc.equity((s, lev, spx)))
                    acc.close_all(ts, typ, s, lev - slip * p.d, spx)
                    if typ == "maxguard": acc.acc_locked = True
                    if typ == "dayguard": acc.day_locked = True
                    if typ == "target": acc.target_hit = True; acc.target_time = ts
                a = lev
            # at the vertex: trailing stop update and equity tracking
            acc.last_bid[s] = b
            p = acc.pos.get(s)
            if p is not None and inp.trail_atr > 0 and not np.isnan(f["atrk"][i]):
                atrk = f["atrk"][i]
                if p.d > 0 and p.sl >= p.open:
                    nsl = round(b - atrk * inp.trail_atr, sp.digits)
                    if nsl > p.sl + pt and nsl < b: p.sl = nsl
                elif p.d < 0 and p.sl <= p.open:
                    ask = b + spx
                    nsl = round(ask + atrk * inp.trail_atr, sp.digits)
                    if nsl < p.sl - pt and nsl > ask: p.sl = nsl
            acc.track_equity(acc.equity((s, b, spx)))
        acc.last_bid[s] = c
        if acc.target_hit and stop_at_target and len(acc.trade_days) >= inp.min_days:
            break

    # close anything open at the end
    if acc.pos:
        acc.close_all(pd.Timestamp(end), "end")
    return acc, frames


def metrics(acc: Account, start, end) -> dict:
    deals = [d for d in acc.deals if not d[3]]
    gp = sum(d[2] for d in deals if d[2] > 0); gl = -sum(d[2] for d in deals if d[2] < 0)
    tr = acc.trades
    wins = sum(1 for t in tr if t[4] > 0)
    worst_day = 0.0
    for dk, (ref, mn) in acc.day_min_eq.items():
        worst_day = max(worst_day, (ref - mn) / acc.init)
    tdays = None
    if acc.target_time is not None:
        tdays = (acc.target_time - pd.Timestamp(start)).days
    return {
        "net": round(acc.bal - acc.init, 2),
        "net_pct": round((acc.bal - acc.init) / acc.init * 100, 2),
        "pf": round(gp / gl, 2) if gl > 0 else float("inf"),
        "trades": len(tr),
        "win_pct": round(wins / len(tr) * 100, 1) if tr else 0.0,
        "max_bal_dd_pct": round(acc.max_bal_dd * 100, 2),
        "max_eq_dd_pct": round(acc.max_eq_dd * 100, 2),
        "worst_day_pct": round(worst_day * 100, 2),
        "target_hit": acc.target_time is not None,
        "target_date": str(acc.target_time.date()) if acc.target_time is not None else "",
        "days_to_target": tdays,
        "trading_days": len(acc.trade_days),
        "acc_locked": acc.acc_locked,
        "breach_daily5": acc.breach_daily,
        "breach_max10": acc.breach_max,
    }
