"""Batch 3: index intraday (PREREG_HR_BATCH3_20261212.md)."""
import numpy as np, pandas as pd, itertools
from zoneinfo import ZoneInfo
from data import *
from families2 import Ctx, concat
import families2
D0, DEND = pd.Timestamp('2018-01-01'), pd.Timestamp('2025-01-01')
UNITS = {'US500': ['US500'], 'US30': ['US30'], 'DE40': ['DE40'], 'IDX3': INDICES}
SESS = {'US500': ('America/New_York', (9, 30), (16, 0)), 'US30': ('America/New_York', (9, 30), (16, 0)),
        'DE40': ('Europe/Berlin', (9, 0), (17, 30))}

class ICtx(Ctx):
    def __init__(self, sym, stress=False):
        super().__init__(sym, stress)
        days = pd.date_range(D0, DEND - pd.Timedelta(days=1), freq='D'); self.days = days[days.weekday < 5]
        tz, op, cl = SESS[sym]; z = ZoneInfo(tz)
        conv = lambda d, hm: pd.Timestamp(d.year, d.month, d.day, hm[0], hm[1], tz=z).tz_convert('UTC').tz_localize(None)
        self.open_t = pd.DatetimeIndex([conv(d, op) for d in self.days])
        self.close_t = pd.DatetimeIndex([conv(d, cl) for d in self.days])
        cap = self.days + pd.Timedelta(hours=19, minutes=45)
        self.exit_t = pd.DatetimeIndex(np.minimum(self.close_t.values, cap.values))
        io = self.at(self.open_t); ic = self.at(self.close_t - pd.Timedelta(minutes=15)); ix = self.at(self.exit_t)
        atr_day = self.prev.reindex(self.days)
        f = pd.DataFrame({'io': io, 'ic': ic, 'ix': ix, 'atr': atr_day.patr.values, 'pc21': atr_day.pc.values,
                          'sma50': atr_day.sma50.values}, index=self.days)
        f['pcash'] = pd.Series(np.where(ic >= 0, self.c[np.maximum(ic, 0)], np.nan), index=self.days).shift(1).values
        f.loc[f.ic < 0, 'pcash'] = np.nan
        self.f = f[(f.io > 0) & (f.ix > f.io) & np.isfinite(f.atr)]
        self.f = self.f[self.ok_week(self.f.io.values)]

def sim_rows(C, rows, eprice=False):
    if not rows: return None
    a = np.array(rows)
    return C.sim(a[:, 0].astype(int), a[:, 1].astype(int), a[:, 2], a[:, 3], a[:, 4].astype(int),
                 eprice=a[:, 5] if eprice else None)

def i1(ctxs):
    for s in INDICES:
        C = ctxs[s]; t = C.t
        for hr, H, side in itertools.product(range(1, 20), (1, 2, 4), (1, -1)):
            ei = C.at(C.days + pd.Timedelta(hours=hr))
            cap = C.at(C.days + pd.Timedelta(hours=19, minutes=45))
            want = C.at(C.days + pd.Timedelta(hours=hr+H))
            xi = np.where((want > 0) & (cap > 0), np.minimum(want, cap), cap)
            ok = (ei > 0) & (xi > ei)
            ok[ok] &= np.isfinite(C.atr[ei[ok]]) & C.ok_week(ei[ok])
            df = C.sim(ei[ok], np.full(ok.sum(), side), 0.5*C.atr[ei[ok]], np.zeros(ok.sum()), xi[ok])
            yield f'I1|{s}|h{hr}|H{H}|{"L" if side>0 else "S"}', 'I1', s, dict(h=hr, H=H, side=side), df

def i2(ctxs):
    for unit, g, mode, ex in itertools.product(UNITS, (0.1, 0.25, 0.5), ('fade', 'follow'), ('60m', 'fill', 'close')):
        dfs = []
        for s in UNITS[unit]:
            C = ctxs[s]; f = C.f.dropna(subset=['pcash']); rows = []
            for d, r in f.iterrows():
                gap = C.o[int(r.io)] - r.pcash
                if abs(gap) < g*r.atr or gap == 0: continue
                side = -int(np.sign(gap)) if mode == 'fade' else int(np.sign(gap))
                x60 = C.t.searchsorted(C.t[int(r.io)] + pd.Timedelta(minutes=60))
                xi = int(r.ix) if ex == 'close' else min(x60, int(r.ix))
                td = abs(gap) if (ex == 'fill' and mode == 'fade') else 0.0
                if ex == 'fill' and mode == 'fade': xi = int(r.ix)
                if xi > r.io: rows.append((int(r.io), side, 0.5*r.atr, td, xi, 0))
            dfs.append(sim_rows(C, rows))
        yield f'I2|{unit}|g{g}|{mode}|{ex}', 'I2', unit, dict(g=g, mode=mode, exit=ex), concat(dfs)

def i3(ctxs):
    for unit, R, stp, tg, side in itertools.product(UNITS, (15, 30, 60), ('far', 'mid'), ('1R', '2R', 'close'), (1, -1)):
        dfs = []
        for s in UNITS[unit]:
            C = ctxs[s]; f = C.f; slip = C.cm.slip(False); rows = []
            for d, r in f.iterrows():
                a = int(r.io); b = a + R//15; c_ = min(b + 12, int(r.ix))
                if C.t[b-1] - C.t[a] != pd.Timedelta(minutes=R-15) or c_ <= b: continue
                rh = C.h[a:b].max(); rl = C.l[a:b].min()
                if rh <= rl: continue
                seg = np.nonzero(C.h[b:c_] > rh)[0] if side > 0 else np.nonzero(C.l[b:c_] < rl)[0]
                if not len(seg): continue
                j = b + seg[0]
                if side > 0:
                    ep = max(rh, C.o[j]) + C.sp[j]; e = ep + slip; far = e - rl; mid = e - (rh+rl)/2
                else:
                    ep = min(rl, C.o[j]); e = ep - slip; far = rh + C.sp[j] - e; mid = (rh+rl)/2 + C.sp[j] - e
                sd = far if stp == 'far' else mid
                if sd <= 0: continue
                td = {'1R': sd, '2R': 2*sd, 'close': 0.0}[tg]
                rows.append((j, side, sd, td, int(r.ix), ep))
            dfs.append(sim_rows(C, rows, eprice=True))
        yield (f'I3|{unit}|R{R}|{stp}|{tg}|{"L" if side>0 else "S"}', 'I3', unit,
               dict(R=R, stop=stp, tgt=tg, side=side), concat(dfs))

def i4(ctxs):
    for unit, sig, win, mode in itertools.product(UNITS, (30, 60), (30, 60), ('follow', 'fade')):
        dfs = []
        for s in UNITS[unit]:
            C = ctxs[s]; f = C.f.dropna(subset=['pcash']); rows = []
            for d, r in f.iterrows():
                isg = C.at([C.t[int(r.io)] + pd.Timedelta(minutes=sig)])[0]
                ie = C.at([C.t[int(r.ix)] - pd.Timedelta(minutes=win)])[0]
                if isg < 0 or ie <= isg: continue
                mv = C.o[isg] - r.pcash
                if mv == 0: continue
                side = int(np.sign(mv)) if mode == 'follow' else -int(np.sign(mv))
                rows.append((ie, side, 0.5*r.atr, 0.0, int(r.ix), 0))
            dfs.append(sim_rows(C, rows))
        yield f'I4|{unit}|sig{sig}|win{win}|{mode}', 'I4', unit, dict(sig=sig, win=win, mode=mode), concat(dfs)

def i5(ctxs):
    for unit, et, xt, filt in itertools.product(UNITS, ('19:00', '19:45'), ('07:00', 'open'), ('none', 'trend')):
        dfs = []
        for s in UNITS[unit]:
            C = ctxs[s]; f = C.f; rows = []
            days = list(f.index)
            for k in range(len(days) - 1):
                d, r = days[k], f.iloc[k]; nd = days[k+1]; rn = f.iloc[k+1]
                if (nd - d).days > 3: continue
                if filt == 'trend' and not (np.isfinite(r.sma50) and r.pc21 > r.sma50): continue
                ei = C.at([d + pd.Timedelta(hours=int(et[:2]), minutes=int(et[3:]))])[0]
                xi = C.at([nd + pd.Timedelta(hours=7)])[0] if xt == '07:00' else int(rn.io)
                if ei < 0 or xi <= ei: continue
                rows.append((ei, 1, 1.0*r.atr, 0.0, xi, 0))
            dfs.append(sim_rows(C, rows))
        yield f'I5|{unit}|{et}|{xt}|{filt}', 'I5', unit, dict(et=et, xt=xt, filt=filt), concat(dfs)
