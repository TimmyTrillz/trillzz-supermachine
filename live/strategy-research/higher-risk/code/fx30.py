import pickle, sys, numpy as np, pandas as pd
from zoneinfo import ZoneInfo
from data import *
import run_search, families
from run_search import evaluate
from families2 import Ctx, concat
from families3 import sim_rows
tag = sys.argv[1] if len(sys.argv) > 1 else 'base'
CH = ZoneInfo('America/Chicago'); PAIRS = ['EURUSD','GBPUSD','USDJPY','AUDUSD','USDCAD','USDCHF']
ltd = []
for y in range(2010, 2025):
    for mo in (3, 6, 9, 12):
        d = pd.Timestamp(y, mo, 1); w = d + pd.Timedelta(days=(2 - d.weekday()) % 7) + pd.Timedelta(days=14)   # third Wednesday
        x = w; k = 0
        while k < 2:
            x -= pd.Timedelta(days=1)
            if x.weekday() < 5: k += 1
        ltd.append(x)
def utc(d, hh, mm): return pd.Timestamp(d.year, d.month, d.day, hh, mm, tz=CH).tz_convert('UTC').tz_localize(None)
families.T0 = pd.Timestamp('2010-01-01'); ctxs = {p: Ctx(p, False) for p in PAIRS}
run_search.DSTART['R'] = '2010-01-01'; run_search.VS = pd.Timestamp('2018-01-01')
print('events', len(ltd), [str(x.date()) for x in ltd[:4]], 'settle UTC', utc(ltd[0], 9, 15), utc(ltd[1], 9, 15))
rows = []; T = {}
for dr in ('R', 'F'):
    dfs = []
    for p, C in ctxs.items():
        rr = []
        for d in ltd:
            t1 = utc(d, 9, 15); t0 = t1 - pd.Timedelta(minutes=60); te = utc(d, 9, 30)
            i0, i1, ie = C.at([t0, t1, te])
            if min(i0, i1, ie) < 0: continue
            a = C.atr[i1]; m = C.o[i1] - C.o[i0]
            if not np.isfinite(a) or abs(m) < 0.10 * a: continue
            cap = int(C.t.searchsorted(C.t[ie].normalize() + pd.Timedelta(hours=19, minutes=45)))
            xi = min(int(C.t.searchsorted(C.t[ie] + pd.Timedelta(hours=2))), cap)
            if xi <= ie: continue
            rr.append((ie, int(np.sign(m)) * (-1 if dr == 'R' else 1), 0.5 * a, 0.0, xi, np.nan))
        dfs.append(sim_rows(C, rr, eprice=True))
    r, keep = evaluate('R', concat(dfs), B=37.5)
    R = keep.R.values; ym = keep.groupby(keep.entry_t.dt.year).R.mean()
    rows.append(dict(vid=f'IMM|{dr}', n=len(R), mR=R.mean(), t=R.mean() / R.std(ddof=1) * np.sqrt(len(R)), yrs_pos=f'{(ym > 0).sum()}/{len(ym)}', **r)); T[f'IMM|{dr}'] = keep
pd.DataFrame(rows).to_csv(f'out/ledger_B30_{tag}.csv', index=False); pickle.dump(T, open(f'out/trades_B30_{tag}.pkl', 'wb'))
print(pd.DataFrame(rows)[['vid','n','mR','t','yrs_pos','nD','mRD','nV','mRV']].round(3).to_string())
