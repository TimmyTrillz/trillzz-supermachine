"""Batch 2 generators (PREREG_HR_BATCH2_20261212.md). Each yields (vid, fam, unit, params, trades_df)."""
import numpy as np, pandas as pd, itertools
from zoneinfo import ZoneInfo
from data import *
from sim import simulate
from families import prep, T0, T_END

UNITS = {'FX8': FX, 'XAUUSD': ['XAUUSD'], 'XAGUSD': ['XAGUSD']}

class Ctx:
    """Per-symbol arrays + session helpers."""
    def __init__(self, sym, stress=False):
        self.sym = sym
        self.m, self.cm, self.d, self.atr = prep(sym, stress)
        m = self.m; t = m.index
        self.t = t; self.o, self.h, self.l, self.c = m.o.values, m.h.values, m.l.values, m.c.values
        self.sp = self.cm.path_spread(m)
        # week open time for every bar
        wo = np.zeros(len(t), bool); wo[0] = True
        wo[1:] = np.diff(t.values) > np.timedelta64(24, 'h')
        self.week_open = pd.Series(np.where(wo, t.values, np.datetime64('NaT')), index=t).ffill().values
        d = self.d
        self.prev = pd.DataFrame({'pc': d.c.shift(1), 'ph': d.h.shift(1), 'pl': d.l.shift(1), 'patr': d.atr.shift(1),
                                  'sma50': d.c.rolling(50).mean().shift(1)}, index=d.index)
        days = pd.date_range(T0, T_END - pd.Timedelta(days=1), freq='D')
        self.days = days[days.weekday < 5]
        self.pos = pd.Series(np.arange(len(t)), index=t)
    def at(self, ts):
        """exact bar index at ts (array), -1 if missing."""
        ts = pd.DatetimeIndex(ts)
        i = self.t.searchsorted(ts); i = np.minimum(i, len(self.t) - 1)
        return np.where(self.t[i] == ts, i, -1)
    def ok_week(self, idx):
        return (self.t[idx].values - self.week_open[idx]) >= np.timedelta64(4, 'h')
    def sim(self, ei, side, sd, td, xi, eprice=None):
        return simulate(self.sym, self.m, self.cm, ei, side, sd, td, xi, eprice)

def concat(dfs):
    dfs = [x for x in dfs if x is not None and len(x)]
    return pd.concat(dfs, ignore_index=True) if dfs else pd.DataFrame()

def first_per_day(idx, t):
    if len(idx) == 0: return idx
    dd = t[idx].normalize()
    _, first = np.unique(dd.values, return_index=True)
    return idx[np.sort(first)]

# ---------------- H1 overreaction ----------------
def h1(ctxs):
    for W, z, mode, hold in itertools.product((1, 4), (2, 3, 4), ('fade', 'follow'), (2, 6)):
        pass
    cache = {}
    for unit, syms in UNITS.items():
        for W in (1, 4):
            per = {}
            for s in syms:
                C = ctxs[s]; t = C.t
                hrs = (t.minute == 0)
                hi = np.nonzero(hrs)[0]
                ho = pd.Series(C.o[hi], index=t[hi])
                back = ho.reindex(t[hi] - pd.Timedelta(hours=W)).values
                mv = pd.Series(ho.values - back, index=t[hi])
                sd = mv.rolling('28D', min_periods=200).std().shift(1)   # ~20 trading days of hourly samples
                hour = t[hi].hour
                okb = ((t[hi] - pd.Timedelta(hours=W)).values - C.week_open[hi]) >= np.timedelta64(1, 'h')
                sel = (hour >= 2) & (hour <= 18) & (t[hi].weekday < 5) & (t[hi] >= T0) & (t[hi] < T_END) & okb
                per[s] = (hi, mv.values, sd.values, sel)
            for z, mode, hold in itertools.product((2, 3, 4), ('fade', 'follow'), (2, 6)):
                dfs = []
                for s in syms:
                    C = ctxs[s]; t = C.t; hi, mv, sd, sel = per[s]
                    sig = sel & np.isfinite(sd) & (np.abs(mv) >= z*sd)
                    k = first_per_day(hi[sig], t)
                    mvk = pd.Series(mv, index=hi).reindex(k).values
                    ei = k + 1
                    ei = ei[ei < len(t)]; mvk = mvk[:len(ei)]
                    good = (t[ei] - t[ei-1]) == pd.Timedelta(minutes=15)
                    ei = ei[good]; mvk = mvk[good]
                    cap = C.at(t[ei].normalize() + pd.Timedelta(hours=19, minutes=45))
                    want = C.t.searchsorted(t[ei] + pd.Timedelta(hours=hold))
                    xi = np.where(cap > 0, np.minimum(want, cap), -1)
                    ok = (xi > ei) & np.isfinite(C.atr[ei]) & C.ok_week(ei)
                    side = (-np.sign(mvk) if mode == 'fade' else np.sign(mvk)).astype(int)
                    dfs.append(C.sim(ei[ok], side[ok], 0.5*C.atr[ei[ok]], np.zeros(ok.sum()), xi[ok]))
                yield f'H1|{unit}|W{W}|z{z}|{mode}|hold{hold}', 'H1', unit, dict(W=W, z=z, mode=mode, hold=hold), concat(dfs)

# ---------------- H2 US events ----------------
def event_times():
    cal = pd.read_csv('/mnt/project-files/strategy-research/data/US_EVENT_CALENDAR_2010_2024.csv')
    ny = ZoneInfo('America/New_York'); out = {}
    for ev, (hh, mm) in (('NFP', (8, 30)), ('CPI', (8, 30)), ('FOMC', (14, 0))):
        ds = pd.to_datetime(cal[cal.event == ev].date)
        ts = [pd.Timestamp(x.year, x.month, x.day, hh, mm, tz=ny).tz_convert('UTC').tz_localize(None) for x in ds]
        out[ev] = pd.DatetimeIndex([x for x in ts if T0 <= x < T_END])
    return out

def h2(ctxs, stress=False):
    evs = event_times()
    mult = 5.0 if stress else 3.0
    for ev, unit, w, mode, filt, hold in itertools.product(('NFP', 'CPI', 'FOMC'), UNITS, (15, 60), ('follow', 'fade'),
                                                          ('any', 'big'), ('1h', 'eod')):
        dfs = []
        for s in UNITS[unit]:
            C = ctxs[s]; t = C.t
            r0 = C.at(evs[ev]); e_t = evs[ev] + pd.Timedelta(minutes=w); ei = C.at(e_t)
            ok = (r0 >= 0) & (ei > 0)
            r0, ei = r0[ok], ei[ok]
            react = C.c[ei - 1] - C.o[r0]
            cap = C.at(t[ei].normalize() + pd.Timedelta(hours=19, minutes=45))
            want = C.t.searchsorted(t[ei] + pd.Timedelta(hours=1)) if hold == '1h' else cap
            xi = np.where(cap > 0, np.minimum(want, cap), -1)
            atr = C.atr[ei]
            keep = (xi > ei) & np.isfinite(atr) & (react != 0) & C.ok_week(ei)
            if filt == 'big': keep &= np.abs(react) >= 0.2*atr
            side = (np.sign(react) if mode == 'follow' else -np.sign(react)).astype(int)
            df = C.sim(ei[keep], side[keep], 0.5*atr[keep], np.zeros(keep.sum()), xi[keep])
            if len(df):
                # event-bar cost floor: entry spread = max(bar, mult x table); metals: round-trip cost x mult
                if s in METALS:
                    extra = (mult - 1)*df.fixed_u.values
                else:
                    tab = TABLE_PIPS[s]*pip(s)
                    upu = C.cm.usd_per_px(df.entry.values, df.ei.values)
                    extra = np.maximum(0, mult*tab - C.sp[df.ei.values])*upu
                df['pnl_u'] -= extra; df['risk_u'] += extra; df['mae_u'] += extra
            dfs.append(df)
        yield (f'H2|{ev}|{unit}|w{w}|{mode}|{filt}|{hold}', 'H2', unit,
               dict(ev=ev, w=w, mode=mode, filt=filt, hold=hold), concat(dfs))

# ---------------- day-scan helpers for H3 / H5 / H7 ----------------
def day_frame(C):
    """per trading day: bar indices at 07:00, 16:00, 19:45 and prior-day stats."""
    D = C.days
    i07 = C.at(D + pd.Timedelta(hours=7)); i16 = C.at(D + pd.Timedelta(hours=16)); i1945 = C.at(D + pd.Timedelta(hours=19, minutes=45))
    pr = C.prev.reindex(D)
    f = pd.DataFrame({'i07': i07, 'i16': i16, 'i1945': i1945, 'pc': pr.pc.values, 'ph': pr.ph.values, 'pl': pr.pl.values,
                      'atr': pr.patr.values, 'sma50': pr.sma50.values}, index=D)
    f = f[(f.i07 > 0) & (f.i16 > f.i07) & (f.i1945 > f.i16) & np.isfinite(f.atr) & np.isfinite(f.pc)]
    f = f[C.ok_week(f.i07.values)]
    return f

# ---------------- H3 ATR channel breakout ----------------
def h3(ctxs):
    frames = {s: day_frame(ctxs[s]) for s in ctxs}
    for unit, k, stp, ex, filt in itertools.product(UNITS, (0.5, 0.75, 1.0), ('atr', 'pc'), ('eod', '2R'), ('none', 'trend')):
        dfs = []
        for s in UNITS[unit]:
            C = ctxs[s]; f = frames[s]; slip = C.cm.slip(False)
            rows = []
            for i07, i16, ix, pc, atr, sma in zip(f.i07.values, f.i16.values, f.i1945.values, f.pc.values, f.atr.values, f.sma50.values):
                up = pc + k*atr; dn = pc - k*atr
                hh = C.h[i07:i16+1]; ll = C.l[i07:i16+1]
                ju = np.nonzero(hh >= up)[0]; jd = np.nonzero(ll <= dn)[0]
                a = ju[0] if len(ju) else 10**9; b = jd[0] if len(jd) else 10**9
                if a == b: continue                       # none, or both in one bar (ambiguous) -> skip
                side = 1 if a < b else -1
                if filt == 'trend' and (not np.isfinite(sma) or (side > 0) != (pc > sma)): continue
                j = i07 + min(a, b)
                if side > 0: ep = max(up, C.o[j]) + C.sp[j]; e = ep + slip
                else: ep = min(dn, C.o[j]); e = ep - slip
                sd = 0.5*atr if stp == 'atr' else side*(e - pc)
                if sd <= 0: continue
                rows.append((j, side, sd, 2*sd if ex == '2R' else 0.0, ix, ep))
            if rows:
                a_ = np.array(rows)
                dfs.append(C.sim(a_[:, 0].astype(int), a_[:, 1].astype(int), a_[:, 2], a_[:, 3], a_[:, 4].astype(int), eprice=a_[:, 5]))
        yield f'H3|{unit}|k{k}|{stp}|{ex}|{filt}', 'H3', unit, dict(k=k, stop=stp, exit=ex, filt=filt), concat(dfs)

# ---------------- H5 prior-day high/low false break ----------------
def h5(ctxs):
    frames = {s: day_frame(ctxs[s]) for s in ctxs}
    for unit, x, sk, tg in itertools.product(UNITS, (0.05, 0.15), (0.25, 0.5), ('mid', '1R')):
        dfs = []
        for s in UNITS[unit]:
            C = ctxs[s]; f = frames[s]; slip = C.cm.slip(False)
            rows = []
            for i07, i16, ix, ph, pl, atr in zip(f.i07.values, f.i16.values, f.i1945.values, f.ph.values, f.pl.values, f.atr.values):
                best = None
                for side, brk, back in ((-1, C.h[i07:i16+1] >= ph + x*atr, C.c[i07:i16+1] < ph),
                                        (1, C.l[i07:i16+1] <= pl - x*atr, C.c[i07:i16+1] > pl)):
                    jb = np.nonzero(brk)[0]
                    if not len(jb): continue
                    jr = np.nonzero(back[jb[0]+1:])[0]
                    if not len(jr): continue
                    k_ = jb[0] + 1 + jr[0]
                    if best is None or k_ < best[0]: best = (k_, side)
                if best is None: continue
                ei = i07 + best[0] + 1; side = best[1]
                if ei >= ix: continue
                e = C.o[ei] + (C.sp[ei] + slip if side > 0 else -slip)
                sd = sk*atr
                if tg == 'mid':
                    td = side*((ph + pl)/2 - e)
                    if td <= 0: continue
                else:
                    td = sd
                rows.append((ei, side, sd, td, ix))
            if rows:
                a_ = np.array(rows)
                dfs.append(C.sim(a_[:, 0].astype(int), a_[:, 1].astype(int), a_[:, 2], a_[:, 3], a_[:, 4].astype(int)))
        yield f'H5|{unit}|x{x}|s{sk}|{tg}', 'H5', unit, dict(x=x, stop=sk, tgt=tg), concat(dfs)

# ---------------- H7 intraday momentum ----------------
def h7(ctxs):
    for unit, S, win, mode in itertools.product(UNITS, (14, 16), (18, 19), ('follow', 'fade')):
        dfs = []
        for s in UNITS[unit]:
            C = ctxs[s]; f = day_frame(C) if not hasattr(C, '_f') else C._f; C._f = f
            iS = C.at(f.index + pd.Timedelta(hours=S)); ie = C.at(f.index + pd.Timedelta(hours=win))
            ok = (iS > 0) & (ie > iS)
            iS, ie, ix, pc, atr = iS[ok], ie[ok], f.i1945.values[ok], f.pc.values[ok], f.atr.values[ok]
            mv = C.o[iS] - pc
            side = (np.sign(mv) if mode == 'follow' else -np.sign(mv)).astype(int)
            keep = side != 0
            dfs.append(C.sim(ie[keep], side[keep], 0.5*atr[keep], np.zeros(keep.sum()), ix[keep]))
        yield f'H7|{unit}|S{S}|from{win}|{mode}', 'H7', unit, dict(S=S, win=win, mode=mode), concat(dfs)
