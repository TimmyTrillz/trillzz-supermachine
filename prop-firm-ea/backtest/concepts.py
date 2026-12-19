"""
Screen of well-known entry concepts on MetaQuotes-Demo M15 data, same costs as pfc_backtest.py.
Each trade is measured in R (net P&L / initial stop distance) so concepts compare at equal risk.
Split: in-sample 2015-2021 (choose settings), out-of-sample 2022-2024 (look once).

Concepts (few parameters each):
  LBO   London breakout of the Asian range (00:00-08:00 server), entries 08-12, exit SL/TP/20:00
  NYORB New York opening-range breakout (16:30-17:00 server range), entries 17-20, exit SL/TP/22:45
  DON   Donchian channel breakout (N bars) on H4 or D1, 2xATR stop, exit on N/2 opposite channel
  PDH   Daily bias (D1 close vs EMA50) + break of previous day's high/low, 08-20, stop 0.5 ATR(D1)
  RSI2  Connors RSI(2) mean reversion with SMA200 trend filter, exit on close beyond SMA5, 3xATR stop
Swaps are not modelled (matters for DON and RSI2, which hold for days).
"""
from __future__ import annotations
import os, sys, json, math
import numpy as np
import pandas as pd
from multiprocessing import Pool

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "mt5_hist_copy_20261212")

# point, spread floor (pts), slippage per fill (pts), commission $/lot/side, gold pct/side, contract, usd_quote
SPEC = {
    "EURUSD": (1e-5, 6, 3, 7.0, 0.0, 100000, True),
    "GBPUSD": (1e-5, 9, 3, 7.0, 0.0, 100000, True),
    "USDJPY": (1e-3, 8, 3, 7.0, 0.0, 100000, False),
    "XAUUSD": (1e-2, 20, 5, 0.0, 0.000016, 100, True),
    "US30":   (1e-2, 200, 50, 0.0, 0.0, 1, True),
    "US500":  (1e-2, 50, 10, 0.0, 0.0, 1, True),
}
SYMS = list(SPEC)

def load(sym, y0=2014, y1=2024):
    fs = [os.path.join(DATA_DIR, f"{sym}_M15_{y}.csv") for y in range(y0, y1 + 1)]
    df = pd.concat([pd.read_csv(f) for f in fs if os.path.exists(f)], ignore_index=True)
    df["time"] = pd.to_datetime(df["server_time"], format="%Y.%m.%d %H:%M")
    df = df.drop_duplicates("time").sort_values("time").reset_index(drop=True)
    return df

def bars(df, rule):
    g = df.set_index("time").resample(rule, label="left", closed="left")
    return g.agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna().reset_index()

def atr(b, n):
    pc = b.close.shift(1)
    tr = pd.concat([b.high - b.low, (b.high - pc).abs(), (b.low - pc).abs()], axis=1).max(axis=1)
    return tr.rolling(n).mean()

def rsi(c, n):
    d = c.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn.replace(0, np.nan))

# ------------------------------------------------------------------------------------------
# Trade walker on M15 bars
# ------------------------------------------------------------------------------------------
class Walker:
    def __init__(self, sym, df):
        self.sym = sym
        pt, sfl, slp, cpl, cpct, con, usdq = SPEC[sym]
        self.pt, self.slip = pt, slp * pt
        self.t = df.time.to_numpy(); self.o = df.open.to_numpy(); self.h = df.high.to_numpy()
        self.l = df.low.to_numpy(); self.c = df.close.to_numpy()
        self.spr = np.maximum(df.spread_points.to_numpy(float), sfl) * pt
        self.cpl, self.cpct, self.con, self.usdq = cpl, cpct, con, usdq

    def comm_px(self, price):        # round-trip commission expressed in price units per unit
        if self.cpct > 0:
            return 2 * self.cpct * price
        if self.cpl > 0:
            usd_per_unit = 2 * self.cpl / self.con
            return usd_per_unit if self.usdq else usd_per_unit * price
        return 0.0

    def idx(self, ts):
        return int(np.searchsorted(self.t, np.datetime64(ts)))

    def trade(self, i0, d, kind, level, expiry_i, stop_dist, tp_r, exit_i):
        """Return (R, entry_i, exit_i) or None if never filled.
        kind 'mkt': fill at bar i0 open. kind 'stop': stop order at bid level, active from i0 to expiry_i.
        stop_dist in price; tp_r in R (None = no TP); exit_i = forced exit at that bar's open."""
        n = len(self.t)
        i = i0
        if i >= n: return None
        entry = None
        if kind == "mkt":
            sp = self.spr[i]
            entry = self.o[i] + (sp if d > 0 else 0) + self.slip * d
            ei = i
            start_path = 0
        else:
            while i < min(expiry_i, n):
                sp = self.spr[i]
                trig = level  # trigger on bid crossing level (long: bid >= level; short: bid <= level)
                if d > 0 and self.h[i] >= trig:
                    fill = max(trig, self.o[i]) + sp + self.slip
                    entry = fill; ei = i; break
                if d < 0 and self.l[i] <= trig:
                    fill = min(trig, self.o[i]) - self.slip
                    entry = fill; ei = i; break
                i += 1
            if entry is None:
                return None
        sl = entry - d * stop_dist
        tp = entry + d * stop_dist * tp_r if tp_r else None
        # walk
        j = ei
        exit_px = None
        while j < n:
            sp = self.spr[j]
            if j >= exit_i and j > ei:
                exit_px = self.o[j] - (0 if d > 0 else -sp) - self.slip * d
                break
            o, h, l, c = self.o[j], self.h[j], self.l[j], self.c[j]
            if j == ei and kind == "stop":
                # after a stop fill, only the part of the bar beyond the trigger is left: be conservative,
                # check stop first using the whole bar
                path = [level, l, h, c] if d > 0 else [level, h, l, c]
            elif j == ei:
                path = [o, l, h, c] if c >= o else [o, h, l, c]
            else:
                # gap through stop/TP at the open
                bid_sl = sl if d > 0 else sl - sp
                if (d > 0 and o <= bid_sl) or (d < 0 and o >= bid_sl):
                    exit_px = (o if d > 0 else o + sp) - self.slip * d; break
                if tp is not None:
                    bid_tp = tp if d > 0 else tp - sp
                    if (d > 0 and o >= bid_tp) or (d < 0 and o <= bid_tp):
                        exit_px = tp; break
                path = [o, l, h, c] if c >= o else [o, h, l, c]
            hit = None
            for k in range(1, 4):
                a, b = path[k - 1], path[k]
                lo, hi = min(a, b), max(a, b)
                bid_sl = sl if d > 0 else sl - sp
                cands = []
                if lo <= bid_sl <= hi: cands.append((abs(bid_sl - a), "sl"))
                if tp is not None:
                    bid_tp = tp if d > 0 else tp - sp
                    if lo <= bid_tp <= hi: cands.append((abs(bid_tp - a), "tp"))
                if cands:
                    cands.sort(); hit = cands[0][1]; break
            if hit == "sl":
                exit_px = sl - self.slip * d; break
            if hit == "tp":
                exit_px = tp; break
            j += 1
        if exit_px is None:
            j = n - 1; exit_px = self.c[j] - (0 if d > 0 else -self.spr[j])
        pnl = (exit_px - entry) * d - self.comm_px(entry)
        return pnl / stop_dist, ei, j

# ------------------------------------------------------------------------------------------
# Concepts: each yields candidate trades (i0, d, kind, level, expiry_i, stop_dist, tp_r, exit_i)
# ------------------------------------------------------------------------------------------
def gen_session_breakout(W, df, rng_from, rng_to, ent_to, exit_at, tp_r, min_rng_atr=0.1):
    """Range = [rng_from, rng_to) server time; stop orders both sides active rng_to..ent_to; first fill only.
    Stop = other side of range, capped to 1.5x range? no: other side of range.  Forced exit at exit_at."""
    dd = df.assign(date=df.time.dt.normalize(), hm=df.time.dt.hour * 60 + df.time.dt.minute)
    d1 = bars(df, "1D"); d1["atr"] = atr(d1, 14).shift(1); d1["date"] = d1.time.dt.normalize()
    atr_by_date = dict(zip(d1.date, d1.atr))
    out = []
    for date, g in dd.groupby("date"):
        if date.weekday() >= 5: continue
        r = g[(g.hm >= rng_from) & (g.hm < rng_to)]
        if len(r) < 0.6 * (rng_to - rng_from) / 15: continue   # need most of the range bars
        hi, lo = r.high.max(), r.low.min()
        rng = hi - lo
        a = atr_by_date.get(date, np.nan)
        if not (rng > 0) or np.isnan(a) or rng < min_rng_atr * a or rng > 1.0 * a: continue
        start = date + pd.Timedelta(minutes=rng_to)
        i0 = W.idx(start); exp = W.idx(date + pd.Timedelta(minutes=ent_to)); ex = W.idx(date + pd.Timedelta(minutes=exit_at))
        if i0 >= len(W.t) or W.t[i0] >= np.datetime64(date + pd.Timedelta(days=1)): continue
        out.append(("oco", i0, hi, lo, exp, rng, tp_r, ex))
    return out

def gen_donchian(W, df, rule, n, atr_mult=2.0):
    b = bars(df, rule)
    b["hh"] = b.high.rolling(n).max().shift(1); b["ll"] = b.low.rolling(n).min().shift(1)
    m = max(2, n // 2)
    b["xh"] = b.high.rolling(m).max().shift(1); b["xl"] = b.low.rolling(m).min().shift(1)
    b["atr"] = atr(b, 20)
    step = pd.Timedelta(rule)
    out = []
    c = b.close.to_numpy(); hh = b.hh.to_numpy(); ll = b.ll.to_numpy(); xh = b.xh.to_numpy(); xl = b.xl.to_numpy()
    A = b.atr.to_numpy(); T = b.time.to_numpy()
    k = 0
    while k < len(b) - 1:
        d = 1 if c[k] > hh[k] else (-1 if c[k] < ll[k] else 0)
        if d == 0 or np.isnan(A[k]): k += 1; continue
        # exit: first later bar whose close breaks the opposite m-channel -> exit next bar open
        e = k + 1
        while e < len(b) - 1 and not ((d > 0 and c[e] < xl[e]) or (d < 0 and c[e] > xh[e])): e += 1
        entry_t = pd.Timestamp(T[k]) + step; exit_t = pd.Timestamp(T[e]) + step
        out.append(("mkt", W.idx(entry_t), d, A[k] * atr_mult, None, W.idx(exit_t), k, e))
        k += 1
    return out

def gen_pdh(W, df, tp_r, ema_n=50, stop_atr=0.5):
    d1 = bars(df, "1D"); d1 = d1[d1.time.dt.weekday < 5].reset_index(drop=True)
    d1["ema"] = d1.close.ewm(span=ema_n, adjust=False).mean(); d1["atr"] = atr(d1, 14)
    out = []
    for k in range(1, len(d1)):
        p = d1.iloc[k - 1]
        if np.isnan(p.atr): continue
        d = 1 if p.close > p.ema else -1
        date = d1.time.iloc[k].normalize()
        i0 = W.idx(date + pd.Timedelta(hours=8)); exp = W.idx(date + pd.Timedelta(hours=20))
        ex = W.idx(date + pd.Timedelta(hours=22, minutes=45))
        level = p.high if d > 0 else p.low
        out.append(("stop", i0, d, level, exp, stop_atr * p.atr, tp_r, ex))
    return out

def gen_rsi2(W, df, rule, thr, atr_mult=3.0):
    b = bars(df, rule)
    b = b[b.time.dt.weekday < 5].reset_index(drop=True) if rule == "1D" else b
    b["r"] = rsi(b.close, 2); b["s200"] = b.close.rolling(200).mean(); b["s5"] = b.close.rolling(5).mean()
    b["atr"] = atr(b, 14)
    step = pd.Timedelta(rule)
    c = b.close.to_numpy(); R = b.r.to_numpy(); S = b.s200.to_numpy(); S5 = b.s5.to_numpy(); A = b.atr.to_numpy()
    T = b.time.to_numpy()
    out = []
    for k in range(len(b) - 1):
        if np.isnan(S[k]) or np.isnan(A[k]): continue
        d = 1 if (c[k] > S[k] and R[k] < thr) else (-1 if (c[k] < S[k] and R[k] > 100 - thr) else 0)
        if d == 0: continue
        e = k + 1
        while e < len(b) - 1 and not ((d > 0 and c[e] > S5[e]) or (d < 0 and c[e] < S5[e])): e += 1
        out.append(("mkt", W.idx(pd.Timestamp(T[k]) + step), d, A[k] * atr_mult, None,
                    W.idx(pd.Timestamp(T[e]) + step), k, e))
    return out

# ------------------------------------------------------------------------------------------
def run_trades(W, cands):
    """Simulate candidates in order, one position at a time. Returns list of (entry_time, R)."""
    res = []
    busy_until = -1
    for cnd in cands:
        if cnd[0] == "oco":
            _, i0, hi, lo, exp, rng, tp_r, ex = cnd
            if i0 <= busy_until: continue
            # whichever side triggers first
            j = i0; side = None
            while j < min(exp, len(W.t)):
                if W.h[j] >= hi: side = 1; break
                if W.l[j] <= lo: side = -1; break
                j += 1
            if side is None: continue
            lvl = hi if side > 0 else lo
            r = W.trade(j, side, "stop", lvl, j + 1, rng, tp_r, ex)
        elif cnd[0] == "stop":
            _, i0, d, lvl, exp, sd, tp_r, ex = cnd
            if i0 <= busy_until or sd <= 0: continue
            r = W.trade(i0, d, "stop", lvl, exp, sd, tp_r, ex)
        else:
            _, i0, d, sd, tp_r, ex, *_ = cnd
            if i0 <= busy_until or sd <= 0 or i0 >= len(W.t): continue
            r = W.trade(i0, d, "mkt", None, None, sd, tp_r, ex)
        if r is None: continue
        R, ei, xi = r
        busy_until = xi
        res.append((pd.Timestamp(W.t[ei]), R))
    return res

CONFIGS = {
    "LBO_tp1":   ("lbo", dict(tp_r=1.0)),
    "LBO_tp2":   ("lbo", dict(tp_r=2.0)),
    "LBO_eod":   ("lbo", dict(tp_r=None)),
    "NYORB_tp1": ("ny", dict(tp_r=1.0)),
    "NYORB_tp2": ("ny", dict(tp_r=2.0)),
    "NYORB_eod": ("ny", dict(tp_r=None)),
    "DON_H4_20": ("don", dict(rule="4h", n=20)),
    "DON_H4_55": ("don", dict(rule="4h", n=55)),
    "DON_D1_20": ("don", dict(rule="1D", n=20)),
    "DON_D1_55": ("don", dict(rule="1D", n=55)),
    "PDH_tp1.5": ("pdh", dict(tp_r=1.5)),
    "PDH_tp3":   ("pdh", dict(tp_r=3.0)),
    "PDH_eod":   ("pdh", dict(tp_r=None)),
    "RSI2_D1_10": ("rsi2", dict(rule="1D", thr=10)),
    "RSI2_D1_5":  ("rsi2", dict(rule="1D", thr=5)),
    "RSI2_H4_10": ("rsi2", dict(rule="4h", thr=10)),
    "RSI2_H4_5":  ("rsi2", dict(rule="4h", thr=5)),
}

def job(args):
    sym, name = args
    kind, kw = CONFIGS[name]
    df = load(sym)
    W = Walker(sym, df)
    if kind == "lbo":
        c = gen_session_breakout(W, df, 0, 8 * 60, 12 * 60, 20 * 60, **kw)
    elif kind == "ny":
        c = gen_session_breakout(W, df, 16 * 60 + 30, 17 * 60, 20 * 60, 22 * 60 + 45, **kw)
    elif kind == "don":
        c = gen_donchian(W, df, **kw)
    elif kind == "pdh":
        c = gen_pdh(W, df, **kw)
    else:
        c = gen_rsi2(W, df, **kw)
    tr = run_trades(W, c)
    return sym, name, [(str(t), float(r)) for t, r in tr if t.year >= 2015]

if __name__ == "__main__":
    jobs = [(s, n) for s in SYMS for n in CONFIGS]
    with Pool(8) as p:
        res = p.map(job, jobs, chunksize=1)
    json.dump([dict(sym=s, cfg=n, trades=t) for s, n, t in res], open(sys.argv[1], "w"))
    print("done", len(res))
