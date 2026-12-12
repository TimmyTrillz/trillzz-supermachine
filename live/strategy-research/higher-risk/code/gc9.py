"""HR batch 9: stock gap continuation (PREREG_HR_BATCH9_GAP_CONTINUATION_20261212.md)."""
import sys, itertools, pickle, numpy as np, pandas as pd
from data import *
import data, families3
from families3 import ICtx, sim_rows
from families2 import concat
data.STK['spr'] = 0.0005
families3.D0 = pd.Timestamp('2015-01-01')
B, CAP = 37.5, 5000.0
SKIP = {'META': '2022-06-09', 'GOOG': '2014-04-04'}

class SCtx(ICtx):
    def ok_week(self, idx):          # stocks: no Sunday session, Monday open is a normal cash open (Amendment 3)
        return np.ones(len(idx), bool)
    def __init__(self, sym, stress=False):
        families3.SESS[sym] = ('America/New_York', (9, 30), (16, 0))
        super().__init__(sym, stress)
        if sym in SKIP: self.f = self.f[self.f.index >= SKIP[sym]]
        v = load_vol(sym).reindex(self.t).fillna(0).values
        self.vcum = np.r_[0, np.cumsum(v)]

def gen(C, delay=0):
    f = C.f.dropna(subset=['pcash']).copy(); days = list(C.f.index); pos = {d: k for k, d in enumerate(days)}
    out = {}
    for R in (15, 30):
        io = f.io.values.astype(int); nb = R//15
        vol = C.vcum[io + nb] - C.vcum[io]
        med = pd.Series(vol, index=f.index).rolling(20, min_periods=10).median().shift(1).values
        for g, vf, hold in itertools.product((0.75, 1.0), ('none', 'v2'), ('close', 'd2')):
            rows = []
            for k, (d, r) in enumerate(f.iterrows()):
                a = int(r.io); ix = int(r.ix); gap = C.o[a] - r.pcash
                if abs(gap) < g*r.atr: continue
                if vf == 'v2' and not (np.isfinite(med[k]) and med[k] > 0 and vol[k] >= 2*med[k]): continue
                b = a + nb; c_ = min(b + 12, ix)
                if c_ <= b or C.t[b-1] - C.t[a] != pd.Timedelta(minutes=R-15): continue
                rh = C.h[a:b].max(); rl = C.l[a:b].min()
                if rh <= rl: continue
                side = int(np.sign(gap))
                seg = np.nonzero(C.h[b:c_] > rh)[0] if side > 0 else np.nonzero(C.l[b:c_] < rl)[0]
                if not len(seg): continue
                j = b + seg[0]
                if hold == 'd2':
                    p = pos[d] + 2
                    if p >= len(days) or (days[p] - d).days > 6: continue
                    xi = int(C.f.ix.values[p])
                else: xi = ix
                if delay:
                    j2 = j + delay
                    if j2 >= ix: continue
                    ep = np.nan; e = C.o[j2] + (C.sp[j2] if side > 0 else 0); j = j2
                else:
                    ep = (max(rh, C.o[j]) + C.sp[j]) if side > 0 else min(rl, C.o[j]); e = ep
                sd = (e - rl) if side > 0 else (rh + C.sp[j] - e)
                if sd <= 0: continue
                rows.append((j, side, sd, 0.0, xi, ep))
            df = sim_rows(C, rows, eprice=True)
            if df is not None and len(df): df['sym'] = C.sym
            out[f'GC|g{g}|R{R}|{vf}|{hold}'] = df
    return out

def stats(df, y0, y1, nyrs_need):
    if df is None or not len(df): return dict(n=0)
    u = np.minimum(np.floor(B/df.risk_u.values + 1e-9), np.floor(CAP/df.entry.values))
    y = pd.DatetimeIndex(df.entry_t).year
    m = (u > 0) & (y >= y0) & (y <= y1)
    R = (u*df.pnl_u.values/B)[m]
    if len(R) < 3: return dict(n=len(R))
    yr = pd.Series(R, index=y[m]).groupby(level=0).sum().reindex(range(y0, y1+1)).fillna(0)
    return dict(n=len(R), mR=R.mean(), t=R.mean()/R.std(ddof=1)*np.sqrt(len(R)), yrs=int((yr > 0).sum()),
                inf=int(((u == 0) & (y >= y0) & (y <= y1)).sum()), perYr=len(R)/(y1-y0+1))

def run(syms, stress=False, delay=0):
    allv = {}
    for s in syms:
        try: C = SCtx(s, stress)
        except Exception as e: print('skip', s, e, flush=True); continue
        for v, df in gen(C, delay).items(): allv.setdefault(v, []).append(df)
        print(s, flush=True)
    return {v: concat(d) for v, d in allv.items()}

if __name__ == '__main__':
    grp, tag = sys.argv[1], sys.argv[2]           # grp: sel | v1 ; tag: base | stress | delay
    syms = list(US13) if grp == 'sel' else open('/home/claude/hr/v1_syms.txt').read().split()
    for s in syms:
        if s not in US13: US13.append(s)
    if tag == 'open': data.STK['spr'] = 0.0015; data.STK['slip'] = 0.0005
    T = run(syms, tag == 'stress', 1 if tag == 'delay' else 0)
    pickle.dump(T, open(f'out/gc9_{grp}_{tag}.pkl', 'wb'))
    rows = [dict(vid=v, **stats(df, 2015, 2024, 6)) for v, df in T.items()]
    print(pd.DataFrame(rows).round(3).to_string())
