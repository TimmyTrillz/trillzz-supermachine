import sys, time, pickle, pandas as pd, numpy as np
import run_search
from run_search import evaluate, OUT
from data import *
import families2, families3
from families2 import Ctx, h1, h3, h5, h7
from families3 import ICtx, i2, i3, i4, i5
families3.SESS.update({'AUS200': ('Australia/Sydney', (10, 0), (16, 0)), 'EUSTX50': ('Europe/Berlin', (9, 0), (17, 30)),
                       'JPN225': ('Asia/Tokyo', (9, 0), (15, 0)), 'HK50': ('Asia/Hong_Kong', (9, 30), (16, 0))})
for s in US13: families3.SESS[s] = ('America/New_York', (9, 30), (16, 0))
run_search.VS = pd.Timestamp('2022-01-01')

class ICtx6(ICtx):
    def __init__(self, sym, stress=False):
        super().__init__(sym, stress)
        # Asian opens before 01:00 UTC -> first allowed bar at 01:00 UTC of the same UTC day
        f = self.f.copy()
        if sym in ('AUS200', 'JPN225'):
            t01 = self.at(f.index + pd.Timedelta(hours=1))
            f['io'] = np.where(self.t[f.io.values] < f.index + pd.Timedelta(hours=1), t01, f.io.values)
            f = f[(f.io > 0) & (f.ix > f.io)]
            f = f[self.ok_week(f.io.values.astype(int))]
        if sym == 'META': f = f[f.index >= '2022-06-09']
        self.f = f

def run(basket, stress=False, only=None):
    if basket == 'XFX10':
        ctxs = {s: Ctx(s, stress) for s in XFX10}; families2.UNITS = {'XFX10': XFX10}
        gens = [h1(ctxs), h3(ctxs), h5(ctxs), h7(ctxs)]; run_search.DSTART.update({k: '2015-01-01' for k in ('H1','H3','H5','H7')})
    else:
        syms = IDX4 if basket == 'IDX4' else US13
        ctxs = {s: ICtx6(s, stress) for s in syms}; families3.UNITS = {basket: syms}
        gens = [i2(ctxs), i3(ctxs), i4(ctxs), i5(ctxs)]
        run_search.DSTART.update({k: ('2019-01-01' if basket == 'IDX4' else '2015-01-01') for k in ('I2','I3','I4','I5')})
    rows, trades = [], {}; t0 = time.time()
    for g in gens:
        for vid, fam, unit, p, df in g:
            if only is not None and vid not in only: continue
            r, keep = evaluate(fam, df)
            rows.append(dict(vid=vid, fam=fam, sym=unit, **{f'p_{k}': v for k, v in p.items()}, **r)); trades[vid] = keep
        print(basket, len(rows), round(time.time()-t0), flush=True)
    tag = 'stress' if stress else 'base'
    pd.DataFrame(rows).to_csv(OUT+f'ledger_B6_{basket}_{tag}.csv', index=False)
    pickle.dump(trades, open(OUT+f'trades_B6_{basket}_{tag}.pkl', 'wb'))
if __name__ == '__main__':
    only = set(open(sys.argv[3]).read().split()) if len(sys.argv) > 3 else None
    run(sys.argv[1], len(sys.argv) > 2 and sys.argv[2] == 'stress', only)
