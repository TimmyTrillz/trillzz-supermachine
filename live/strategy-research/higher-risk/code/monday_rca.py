"""Root cause + before/after for the stock week-open exclusion (prereg 9 Amendment 3)."""
import numpy as np, pandas as pd, pickle
import gc9
from gc9 import SCtx, gen, B, CAP
from families3 import ICtx
from data import US13
rows = []; allT = {}
for s in US13:
    Cf = SCtx(s); fixed = gen(Cf)
    class Old(SCtx):
        ok_week = ICtx.ok_week                       # the buggy FX guard
    Co = Old(s); old = gen(Co)
    wo = Cf.t[Cf.f.io.values.astype(int)]
    dropped = set(Cf.f.index) - set(Co.f.index)
    rows.append(dict(sym=s, days_fixed=len(Cf.f), days_old=len(Co.f), dropped=len(dropped),
                     dropped_mon=sum(d.weekday() == 0 for d in dropped), dropped_other=sum(d.weekday() != 0 for d in dropped)))
    for v in fixed:
        allT.setdefault(v, []).append(fixed[v])
D = pd.DataFrame(rows); print(D.to_string()); print(D[['days_fixed','days_old','dropped','dropped_mon','dropped_other']].sum())
out = []
for v, lst in allT.items():
    df = pd.concat([x for x in lst if x is not None and len(x)])
    u = np.minimum(np.floor(B/df.risk_u.values + 1e-9), np.floor(CAP/df.entry.values)); df = df[u > 0]; u = u[u > 0]
    R = u*df.pnl_u.values/B; cost = u*df.fixed_u.values/B
    et = pd.DatetimeIndex(df.entry_t); d = et.normalize()
    # a day is "week-open" if the prior bar of that symbol is > 24 h earlier
    prevgap = []
    for s_, e in zip(df.sym.values, df.ei.values):
        pass
    mon = np.asarray(et.weekday == 0)
    out.append(dict(vid=v, n=len(R), mR_all=R.mean(), n_mon=mon.sum(), mR_mon=R[mon].mean(), n_rest=(~mon).sum(), mR_rest=R[~mon].mean(),
                    cost_mon=cost[mon].mean(), cost_rest=cost[~mon].mean()))
O = pd.DataFrame(out).round(3); print(O.to_string())
O.to_csv('/mnt/project-files/strategy-research/higher-risk/results/B9_MONDAY_RCA_US13.csv', index=False)
D.to_csv('/mnt/project-files/strategy-research/higher-risk/results/B9_MONDAY_RCA_DAYS.csv', index=False)
