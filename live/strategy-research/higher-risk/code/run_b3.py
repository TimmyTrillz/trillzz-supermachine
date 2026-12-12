import sys, time, pickle, pandas as pd
import run_search
from run_search import evaluate, OUT
from families3 import *
for k in ('I1','I2','I3','I4','I5'): run_search.DSTART[k] = '2018-01-01'
run_search.VS = pd.Timestamp('2021-01-01')
def run(which, stress=False, only=None):
    ctxs = {s: ICtx(s, stress) for s in INDICES}
    gen = {'I1': i1, 'I2': i2, 'I3': i3, 'I4': i4, 'I5': i5}[which](ctxs)
    rows, trades = [], {}; t0 = time.time()
    for vid, fam, unit, p, df in gen:
        if only is not None and vid not in only: continue
        r, keep = evaluate(fam, df)
        rows.append(dict(vid=vid, fam=fam, sym=unit, **{f'p_{k}': v for k, v in p.items()}, **r)); trades[vid] = keep
        if len(rows) % 50 == 0: print(which, len(rows), round(time.time()-t0), flush=True)
    tag = 'stress' if stress else 'base'
    pd.DataFrame(rows).to_csv(OUT+f'ledger_{which}_{tag}.csv', index=False)
    pickle.dump(trades, open(OUT+f'trades_{which}_{tag}.pkl', 'wb'))
if __name__ == '__main__':
    only = set(open(sys.argv[3]).read().split()) if len(sys.argv) > 3 else None
    run(sys.argv[1], len(sys.argv) > 2 and sys.argv[2] == 'stress', only)
