import sys, pickle, pandas as pd, numpy as np
import gc9
from gc9 import SCtx, stats
from data import US13
import families10
grp, tag = sys.argv[1], sys.argv[2]
syms = list(US13) if grp == 'sel' else open('/home/claude/hr/v1_syms.txt').read().split()
for s in syms:
    if s not in US13: US13.append(s)
ctxs = {}
for s in syms:
    try: ctxs[s] = SCtx(s, tag == 'stress')
    except Exception as e: print('skip', s, e)
if tag == 'delay':
    for C in ctxs.values():
        orig = C.sim
        def dsim(ei, side, sd, td, xi, eprice=None, orig=orig):
            return orig(np.minimum(np.asarray(ei)+1, np.asarray(xi)-1), side, sd, td, xi, None)
        C.sim = dsim
T = families10.k3(ctxs, list(ctxs))
pickle.dump(T, open(f'out/k3_{grp}_{tag}.pkl', 'wb'))
print(pd.DataFrame([dict(vid=v, **stats(df, 2015, 2024, 6)) for v, df in T.items()]).round(3).to_string())
