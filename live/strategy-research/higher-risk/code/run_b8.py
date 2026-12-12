import sys, time, pickle, pandas as pd, numpy as np
import run_search
from run_search import evaluate, OUT
from data import *
import families3
from families2 import Ctx
from families3 import ICtx
import families8 as F
families3.SESS.update({s: ('America/New_York', (9, 30), (16, 0)) for s in US13})
B = 37.5
CFG = {'FX': ('2015-01-01', '2018-01-01'), 'IDX3': ('2018-01-01', '2021-01-01'), 'US13': ('2015-01-01', '2022-01-01')}

class ICtxS(ICtx):
    def __init__(self, sym, stress=False):
        super().__init__(sym, stress)
        if sym == 'META': self.f = self.f[self.f.index >= '2022-06-09']

def run(group, stress=False, only=None, delay=0):
    ds, vs = CFG[group]; run_search.VS = pd.Timestamp(vs)
    for k in ('J1', 'J2', 'J3', 'J4'): run_search.DSTART[k] = ds
    if group == 'FX':
        syms = FX + ['XAUUSD']; ctxs = {s: Ctx(s, stress) for s in syms}; kind = 'fx'
        units = {'FX8': FX, 'XAUUSD': ['XAUUSD']}
    else:
        if group == 'US13': families3.D0 = pd.Timestamp('2015-01-01')
        syms = INDICES if group == 'IDX3' else US13
        ctxs = {s: ICtxS(s, stress) for s in syms}; kind = 'cash'; units = {group: syms}
    kinds = {s: F.session_frame(ctxs[s], kind) for s in syms}
    Hs = {s: F.hourly(ctxs[s]) for s in syms}
    if delay:   # robustness: shift every entry one bar later (market at open)
        for C in ctxs.values():
            orig = C.sim
            def dsim(ei, side, sd, td, xi, eprice=None, C=C, orig=orig):
                ei = np.minimum(np.asarray(ei) + delay, np.asarray(xi) - 1)
                return orig(ei, side, sd, td, xi, None)
            C.sim = dsim
    gens = [F.j1(ctxs, units, kinds), F.j2(ctxs, units, kinds), F.j4(ctxs, units, kinds, Hs)]
    if group == 'US13': gens.append(F.j3(ctxs, US13))
    rows, trades = [], {}; t0 = time.time()
    for g in gens:
        for vid, fam, unit, p, df in g:
            if only is not None and vid not in only: continue
            r, keep = evaluate(fam, df, B=B)
            rows.append(dict(vid=vid, fam=fam, sym=unit, **{f'p_{k}': v for k, v in p.items()}, **r)); trades[vid] = keep
        print(group, len(rows), round(time.time()-t0), flush=True)
    tag = ('stress' if stress else 'base') + (f'_d{delay}' if delay else '')
    pd.DataFrame(rows).to_csv(OUT+f'ledger_B8_{group}_{tag}.csv', index=False)
    pickle.dump(trades, open(OUT+f'trades_B8_{group}_{tag}.pkl', 'wb'))
if __name__ == '__main__':
    a = sys.argv
    only = set(open(a[3]).read().split()) if len(a) > 3 and a[3] != '-' else None
    run(a[1], len(a) > 2 and a[2] == 'stress', only, int(a[4]) if len(a) > 4 else 0)
