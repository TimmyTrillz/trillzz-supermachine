import itertools, pickle, numpy as np, pandas as pd
from zoneinfo import ZoneInfo
from data import *
import run_search
from run_search import evaluate
from families2 import Ctx, concat
from families3 import sim_rows
LON = ZoneInfo('Europe/London')
FX7 = ['EURUSD','GBPUSD','AUDUSD','NZDUSD','USDJPY','USDCAD','USDCHF']
days = pd.bdate_range('2010-01-01', '2024-12-31')
fix = pd.DatetimeIndex([pd.Timestamp(d.year, d.month, d.day, 16, 0, tz=LON).tz_convert('UTC').tz_localize(None) for d in days])
ctxs = {s: Ctx(s, False) for s in FX7}
run_search.DSTART['D'] = '2010-01-01'; run_search.VS = pd.Timestamp('2018-01-01')
rows = []; T = {}; gross = []
for leg, w, k in itertools.product(('pre', 'post', 'both'), (1, 2, 3), (0.5, 1.0)):
    dfs = []
    for s, C in ctxs.items():
        usd_base = s.startswith('USD'); buy_usd = 1 if usd_base else -1
        legs = []
        if leg in ('pre', 'both'): legs.append((fix - pd.Timedelta(hours=w), fix, buy_usd))
        if leg in ('post', 'both'): legs.append((fix + pd.Timedelta(minutes=15), fix + pd.Timedelta(minutes=15, hours=w), -buy_usd))
        rr = []
        for et, xt, side in legs:
            ei = C.at(et); xi = C.at(xt); ok = (ei > 0) & (xi > ei)
            for i, x in zip(ei[ok], xi[ok]):
                if not np.isfinite(C.atr[i]) or not C.ok_week(np.array([i]))[0]: continue
                if C.t[x].hour >= 20: continue
                rr.append((i, side, k*C.atr[i], 0.0, x, np.nan))
                gross.append((leg, w, s, C.t[i].year, side*(C.o[x] - C.o[i])/C.o[i]*1e4)) if k == 0.5 else None
        dfs.append(sim_rows(C, rr, eprice=True))
    vid = f'D|FX7|{leg}|w{w}|k{k}'
    r, keep = evaluate('D', concat(dfs), B=37.5)
    rows.append(dict(vid=vid, fam='D', sym='FX7', **r)); T[vid] = keep
pd.DataFrame(rows).to_csv('out/ledger_B20_base.csv', index=False); pickle.dump(T, open('out/trades_B20_base.pkl', 'wb'))
print(pd.DataFrame(rows)[['vid','nD','mRD','tD','nV','mRV','tV','yrsV']].round(3).to_string())
G = pd.DataFrame(gross, columns=['leg','w','sym','y','bp'])
print('gross mid-to-mid bp (no costs), by leg/w and period:')
G['per'] = np.where(G.y < 2018, 'D', 'V')
print(G.groupby(['leg','w','per']).bp.agg(['mean','count']).round(2).unstack())
