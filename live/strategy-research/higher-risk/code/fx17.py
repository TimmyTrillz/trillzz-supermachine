import itertools, pickle, numpy as np, pandas as pd
from data import *
import run_search
from run_search import evaluate
from families2 import Ctx, concat
from families3 import sim_rows
U = {'USDJPY': ['USDJPY'], 'JPY4': ['USDJPY', 'EURJPY', 'GBPJPY', 'AUDJPY']}
days = pd.bdate_range('2015-01-01', '2024-12-31')
got = set()
for y in range(2015, 2025):
    for m in range(1, 13):
        cands = [pd.Timestamp(y, m, d) for d in (5, 10, 15, 20, 25)] + [pd.Timestamp(y, m, 1) + pd.offsets.MonthEnd(0)]
        for c in cands:
            while c.weekday() >= 5: c -= pd.Timedelta(days=1)
            got.add(c)
ctxs = {s: Ctx(s, False) for s in U['JPY4']}
run_search.DSTART['T'] = '2015-01-01'; run_search.VS = pd.Timestamp('2018-01-01')
rows = []; T = {}
for unit, dset, side, H in itertools.product(U, ('gotobi', 'non', 'all'), (-1, 1), (2, 4)):
    dfs = []
    for s in U[unit]:
        C = ctxs[s]
        dd = [d for d in days if (dset == 'all') or ((d in got) == (dset == 'gotobi'))]
        et = pd.DatetimeIndex(dd) + pd.Timedelta(hours=1); xt = et + pd.Timedelta(hours=H)
        ei = C.at(et); xi = C.at(xt)
        ok = (ei > 0) & (xi > ei)
        ok[ok] &= np.isfinite(C.atr[ei[ok]]) & C.ok_week(ei[ok])
        rr = [(i, side, 0.5*C.atr[i], 0.0, x, np.nan) for i, x in zip(ei[ok], xi[ok])]
        dfs.append(sim_rows(C, rr, eprice=True))
    vid = f'T|{unit}|{dset}|{"L" if side > 0 else "S"}|H{H}'
    r, keep = evaluate('T', concat(dfs), B=37.5)
    rows.append(dict(vid=vid, fam='T', sym=unit, **r)); T[vid] = keep
pd.DataFrame(rows).to_csv('out/ledger_B17_base.csv', index=False); pickle.dump(T, open('out/trades_B17_base.pkl', 'wb'))
print(pd.DataFrame(rows)[['vid','nD','mRD','tD','nV','mRV','tV','yrsV']].round(3).to_string())
