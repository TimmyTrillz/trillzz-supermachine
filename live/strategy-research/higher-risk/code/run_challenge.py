import numpy as np, pandas as pd, pickle, sys
from challenge import *
L = pd.read_csv('out/ledger_all_base.csv')
T = {}
for f in ['F7','F8','F10','F10i','G']: T.update(pickle.load(open(f'out/trades_{f}_base.pkl','rb')))
# ILLUSTRATIVE set (pre-registered fallback): best discovery t among variants with D mean > 0 and >= 20 D trades,
# one per family/symbol, top 5. Chosen on D only; V shown as-is.
c = L[(L.mRD > 0) & (L.nD >= 20)].sort_values('tD', ascending=False)
c = c.drop_duplicates(['fam','sym']).head(5)
rows = []
for _, r in c.iterrows():
    tr = prep_trades(T[r.vid])
    for B in BUDGETS:
        a = rolling_starts(tr, B); b = bootstrap(tr, B, n=2000)
        rows.append(dict(vid=r.vid, B=B, tD=r.tD, mRV=r.mRV, nV=len(tr), **{'roll_'+k: v for k, v in a.items()},
                         **{'boot_'+k: v for k, v in b.items()}))
        print(rows[-1], flush=True)
pd.DataFrame(rows).to_csv('out/challenge_illustrative.csv', index=False)

# Generic table: iid 1:1 trades with edge mu (R), one trade per weekday, losers MAE 1R, winners MAE 0.5R
rng = np.random.default_rng(3); gen = []
for mu in (-0.10, -0.05, 0.0, 0.05, 0.10, 0.20):
    for B in BUDGETS:
        out = []
        for _ in range(2000):
            n = 260; t = pd.bdate_range('2030-01-01', periods=n) + pd.Timedelta(hours=10)
            w = rng.random(n) < (1+mu)/2
            pnl = np.where(w, 1.0, -1.0) - 0.0
            tr = pd.DataFrame({'entry_t': t, 'exit_t': t + pd.Timedelta(hours=3), 'pnl_u': pnl, 'risk_u': 1.0,
                               'mae_u': np.where(w, 0.5, 1.0), 'sday': t.normalize()})
            out.append(run_path(tr, B))
        s = summarize(out); gen.append(dict(mu=mu, B=B, **s)); print(gen[-1], flush=True)
pd.DataFrame(gen).to_csv('out/challenge_generic.csv', index=False)
