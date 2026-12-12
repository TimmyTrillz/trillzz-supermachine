import sys, pickle, numpy as np, pandas as pd
import gc9
from gc9 import SCtx, B, CAP
from data import US13
import families3
from families3 import ICtx
def features(syms, stress=False):
    spx = ICtx('US500', False); sf = spx.f.dropna(subset=['pcash'])
    spgap = pd.Series((spx.o[sf.io.values.astype(int)] - sf.pcash.values)/sf.atr.values, index=sf.index)
    rows = []
    for s in syms:
        try: C = SCtx(s, stress)
        except Exception as e: print('skip', s, e); continue
        T = gc9.gen(C)
        f = C.f.dropna(subset=['pcash']); io = f.io.values.astype(int)
        vol = C.vcum[io + 1] - C.vcum[io]; med = pd.Series(vol, index=f.index).rolling(20, min_periods=10).median().shift(1)
        dc = C.d.c
        for ex in ('close', 'd2'):
            df = T[f'GC|g0.75|R15|none|{ex}']
            if df is None or not len(df): continue
            for _, r in df.iterrows():
                d = pd.Timestamp(r.entry_t).normalize()
                if d not in f.index: continue
                fr = f.loc[d]; a = int(fr.io); side = r.side
                gap = (C.o[a] - fr.pcash)/fr.atr; rng = (C.h[a] - C.l[a])/fr.atr
                k = f.index.get_loc(d); vr = vol[k]/med.iloc[k] if med.iloc[k] > 0 else np.nan
                prior = dc[dc.index < d]
                r5 = (prior.iloc[-1] - prior.iloc[-6])/fr.atr*side if len(prior) > 6 else np.nan
                r20 = (prior.iloc[-1] - prior.iloc[-21])/fr.atr*side if len(prior) > 21 else np.nan
                u = min(np.floor(B/r.risk_u + 1e-9), np.floor(CAP/r.entry))
                if u <= 0: continue
                wk = (d.dayofyear - 1)//7 % 13
                rows.append(dict(sym=s, ex=ex, entry_t=r.entry_t, exit_t=r.exit_t, side=side, R=u*r.pnl_u/B,
                                 gap=abs(gap), rng=rng, vr=vr, wait=int(r.ei) - a - 1, r5=r5, r20=r20,
                                 spx=spgap.get(d, 0.0)*side, wd=d.weekday(), season=int(2 <= wk <= 6)))
        print(s, flush=True)
    return pd.DataFrame(rows)
if __name__ == '__main__':
    grp, tag = sys.argv[1], sys.argv[2]
    syms = list(US13) if grp == 'sel' else open('/home/claude/hr/v1_syms.txt').read().split()
    for s in syms:
        if s not in US13: US13.append(s)
    F = features(syms, tag == 'stress'); F.to_pickle(f'out/ml14_{grp}_{tag}.pkl'); print(len(F))
