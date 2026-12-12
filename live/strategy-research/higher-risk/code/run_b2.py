import sys, time, pickle, pandas as pd
import run_search
from run_search import evaluate, OUT
from families2 import *
for k in ('H1','H2','H3','H5','H7'): run_search.DSTART[k] = '2015-01-01'
def run(which, stress=False, only=None):
    ctxs = {s: Ctx(s, stress) for s in FX + METALS}
    gen = {'H1': lambda: h1(ctxs), 'H2': lambda: h2(ctxs, stress), 'H3': lambda: h3(ctxs), 'H5': lambda: h5(ctxs), 'H7': lambda: h7(ctxs)}[which]()
    rows, trades = [], {}; t0 = time.time()
    for vid, fam, unit, p, df in gen:
        if only is not None and vid not in only: continue
        r, keep = evaluate(fam, df)
        rows.append(dict(vid=vid, fam=fam, sym=unit, **{f'p_{k}': v for k, v in p.items()}, **r)); trades[vid] = keep
        if len(rows) % 24 == 0: print(which, len(rows), round(time.time()-t0), flush=True)
    tag = 'stress' if stress else 'base'
    pd.DataFrame(rows).to_csv(OUT+f'ledger_{which}_{tag}.csv', index=False)
    pickle.dump(trades, open(OUT+f'trades_{which}_{tag}.pkl', 'wb'))
if __name__ == '__main__':
    only = None
    if len(sys.argv) > 3: only = set(open(sys.argv[3]).read().split())
    run(sys.argv[1], len(sys.argv) > 2 and sys.argv[2] == 'stress', only)
