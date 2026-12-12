import itertools, pickle, numpy as np, pandas as pd, holidays
from data import *
import run_search, families
from run_search import evaluate
from families2 import Ctx, concat
from families3 import sim_rows
families.T0 = pd.Timestamp('2010-01-01')
yrs = range(2010, 2025)
US = set(pd.Timestamp(d) for d in holidays.US(years=yrs)); UK = set(pd.Timestamp(d) for d in holidays.UK(subdiv='ENG', years=yrs))
DS = {'US': US, 'UK': UK, 'any': US | UK}
days = pd.bdate_range('2010-01-01', '2024-12-31')
ctxs = {s: Ctx(s, False) for s in FX}
run_search.DSTART['L'] = '2010-01-01'; run_search.VS = pd.Timestamp('2018-01-01')
rows = []; T = {}
for dset, k, ex in itertools.product(list(DS) + ['control'], (0.25, 0.5), ('16', '1945')):
    dd = [d for d in days if (d not in DS['any']) if dset == 'control'] if dset == 'control' else [d for d in days if d in DS[dset]]
    dd = pd.DatetimeIndex(dd); dfs = []
    for s in FX:
        C = ctxs[s]
        i07 = C.at(dd + pd.Timedelta(hours=7)); i12 = C.at(dd + pd.Timedelta(hours=12))
        ix = C.at(dd + (pd.Timedelta(hours=16) if ex == '16' else pd.Timedelta(hours=19, minutes=45)))
        ok = (i07 > 0) & (i12 > i07) & (ix > i12)
        rr = []
        for a, b, x in zip(i07[ok], i12[ok], ix[ok]):
            atr = C.atr[b]
            if not np.isfinite(atr) or not C.ok_week(np.array([b]))[0]: continue
            mv = C.o[b] - C.o[a]
            if abs(mv) < k*atr: continue
            rr.append((b, -int(np.sign(mv)), 0.5*atr, 0.0, x, np.nan))
        dfs.append(sim_rows(C, rr, eprice=True))
    vid = f'L|FX8|{dset}|k{k}|x{ex}'
    r, keep = evaluate('L', concat(dfs), B=37.5)
    rows.append(dict(vid=vid, fam='L', sym='FX8', **r)); T[vid] = keep
pd.DataFrame(rows).to_csv('out/ledger_B18_base.csv', index=False); pickle.dump(T, open('out/trades_B18_base.pkl', 'wb'))
print(pd.DataFrame(rows)[['vid','nD','mRD','tD','nV','mRV','tV','yrsV']].round(3).to_string())
