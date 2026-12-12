"""Batch 9 V1 evaluation per PREREG_HR_BATCH9_GAP_CONTINUATION_20261212.md."""
import pickle, numpy as np, pandas as pd
from scipy import stats as st
from gc9 import stats, B, CAP
R = '/mnt/project-files/strategy-research/higher-risk/results/'
def ledger(T, grp, tag):
    out = []
    for v, d in T.items():
        if d is None or not len(d): continue
        u = np.minimum(np.floor(B/d.risk_u.values + 1e-9), np.floor(CAP/d.entry.values))
        x = pd.DataFrame({'vid': v, 'sym': d.sym.values, 'entry_t': d.entry_t.values, 'exit_t': d.exit_t.values,
                          'side': d.side.values, 'units': u, 'R': u*d.pnl_u.values/B})
        out.append(x[x.units > 0])
    L = pd.concat(out); L.to_csv(R+f'LEDGER_HR_B9_GC_{grp}_{tag}.csv', index=False); return L
res = {}
for tag in ('base', 'stress', 'delay'):
    T = pickle.load(open(f'out/gc9_v1_{tag}.pkl', 'rb')); ledger(T, 'v1', tag)
    res[tag] = pd.DataFrame([dict(vid=v, **stats(df, 2015, 2024, 6)) for v, df in T.items()]).set_index('vid')
X = res['base'].join(res['stress'][['mR']].rename(columns={'mR': 'mR_stress'})).join(res['delay'][['mR']].rename(columns={'mR': 'mR_delay'}))
X['p'] = 1 - st.t.cdf(X.t, X.n - 1)
m = len(X); o = np.argsort(X.p.values); ps = X.p.values[o]; rk = np.arange(1, m+1)
ok = ps <= 0.10*rk/m; k = rk[ok].max() if ok.any() else 0
bh = np.zeros(m, bool); bh[o[:k]] = True; X['bh'] = bh
X['pass'] = (X.mR > 0) & (X.mR_stress > 0) & X.bh & (X.yrs >= 6) & (X.mR_delay > 0)
X.round(4).to_csv(R+'B9_V1_SUMMARY.csv'); print(X.round(3).to_string())
for tag in ('base',):
    T = pickle.load(open('out/gc9_sel_base.pkl', 'rb')); ledger(T, 'sel', tag)
