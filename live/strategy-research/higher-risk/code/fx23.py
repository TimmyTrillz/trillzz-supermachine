import itertools, pickle, sys, numpy as np, pandas as pd
from data import *
import run_search, families
from run_search import evaluate
from families2 import Ctx, concat
from families3 import sim_rows
families.T0 = pd.Timestamp('2010-01-01')
stress = len(sys.argv) > 1 and sys.argv[1] == 'stress'; delay = len(sys.argv) > 1 and sys.argv[1] == 'delay'
U = FX + XFX10
cal = pd.read_csv('/mnt/project-files/strategy-research/data/US_EVENT_CALENDAR_2010_2024.csv'); usd_ev = set(pd.to_datetime(cal.date))
ctxs = {}
for s in U:
    families.T0 = pd.Timestamp('2010-01-01' if s in FX else '2015-01-01'); ctxs[s] = Ctx(s, stress)
run_search.DSTART['R'] = '2010-01-01'; run_search.VS = pd.Timestamp('2018-01-01')
rows = []; T = {}
def news(s, lab):           # daily bar label = date of the 21:00 UTC close; the news date is the same calendar date
    return ('USD' in s) and (lab in usd_ev)
for k, mode, H, sst in itertools.product((1.5, 2.0), ('nonews_fade', 'news_follow', 'all_fade'), (2, 5, 10), (1.5, 2.5)):
    dfs = []
    for s, C in ctxs.items():
        d = C.d; lab = d.index; t0 = pd.Timestamp('2010-01-01' if s in FX else '2015-01-01')
        mv = d.c.diff(); atr = d.atr.shift(1)
        rr = []
        idx = np.nonzero((np.abs(mv.values) >= k*atr.values) & (lab >= t0))[0]
        for i in idx:
            if i + 1 >= len(d): continue
            nw = news(s, lab[i])
            if mode == 'nonews_fade' and nw: continue
            if mode == 'news_follow' and not nw: continue
            side = -int(np.sign(mv.iloc[i])) if mode != 'news_follow' else int(np.sign(mv.iloc[i]))
            nd = lab[i + 1]                       # next daily bar label: its session starts 21:00 UTC the day before
            et = nd + pd.Timedelta(hours=1) + (pd.Timedelta(days=1) if delay else pd.Timedelta(0))
            if i + 1 + H >= len(d): continue
            xt = lab[i + 1 + H] + pd.Timedelta(hours=1)
            ei = int(C.t.searchsorted(et)); xi = int(C.t.searchsorted(xt))
            if ei >= len(C.t) or xi >= len(C.t) or xi <= ei: continue
            if C.t[ei] - et > pd.Timedelta(hours=2): continue
            a = d.atr.iloc[i]
            if not np.isfinite(a): continue
            rr.append((ei, side, sst*a, 0.0, xi, np.nan))
        dfs.append(sim_rows(C, rr, eprice=True))
    vid = f'R|FX18|k{k}|{mode}|H{H}|s{sst}'
    r, keep = evaluate('R', concat(dfs), B=37.5)
    rows.append(dict(vid=vid, fam='R', sym='FX18', p_k=k, p_mode=mode, p_H=H, p_s=sst, **r)); T[vid] = keep
tag = 'stress' if stress else ('delay' if delay else 'base')
pd.DataFrame(rows).to_csv(f'out/ledger_B23_{tag}.csv', index=False); pickle.dump(T, open(f'out/trades_B23_{tag}.pkl', 'wb'))
print(pd.DataFrame(rows)[['vid','nD','mRD','tD','nV','mRV','tV','yrsV','inf50_D']].round(3).to_string())
