import sys, itertools, pickle, numpy as np, pandas as pd
import gc9
from gc9 import SCtx
from data import *
import run_search
from families3 import ICtx, sim_rows
from families2 import concat
from run_search import evaluate
def flags(idx):
    s = pd.Series(idx, index=idx); per = idx.to_period('M')
    me = s.groupby(per).transform('max').values == idx.values
    fd = s.groupby(per).transform('min').values == idx.values
    qe = me & np.isin(idx.month, [3, 6, 9, 12])
    opex = (idx.weekday == 4) & (idx.day >= 15) & (idx.day <= 21)
    return dict(ME=me, FDOM=fd, OPEX=opex, QE=qe)
def run(unit, stress):
    if unit == 'US2': ctxs = {s: ICtx(s, stress) for s in ('US500', 'US30')}; ds, vs = '2018-01-01', '2021-01-01'
    else: ctxs = {s: SCtx(s, stress) for s in US13}; ds, vs = '2015-01-01', '2022-01-01'
    run_search.VS = pd.Timestamp(vs); run_search.DSTART['M'] = ds
    # trading-day calendar from US500 (or AAPL) sessions
    ref = ICtx('US500', False).f.index if unit == 'US2' else SCtx('AAPL', False).f.index
    fl = {k: set(ref[v]) for k, v in flags(ref).items()}
    rows, T = [], {}
    for ev, win, side in itertools.product(('ME', 'FDOM', 'OPEX', 'QE'), ('full', 'late'), (1, -1)):
        dfs = []
        for s, C in ctxs.items():
            rr = []
            for d, r in C.f.iterrows():
                if d not in fl[ev]: continue
                ix = int(r.ix); ei = int(r.io) if win == 'full' else int(C.t.searchsorted(C.t[ix] - pd.Timedelta(hours=2)))
                if ei < 0 or ix <= ei or not np.isfinite(r.atr): continue
                rr.append((ei, side, 1.0*r.atr, 0.0, ix, np.nan))
            dfs.append(sim_rows(C, rr, eprice=True))
        vid = f'M|{unit}|{ev}|{win}|{"L" if side > 0 else "S"}'
        r, keep = evaluate('M', concat(dfs), B=37.5)
        rows.append(dict(vid=vid, fam='M', sym=unit, p_ev=ev, p_win=win, p_side=side, **r)); T[vid] = keep
    tag = 'stress' if stress else 'base'
    pd.DataFrame(rows).to_csv(f'out/ledger_B15_{unit}_{tag}.csv', index=False); pickle.dump(T, open(f'out/trades_B15_{unit}_{tag}.pkl', 'wb'))
if __name__ == '__main__': run(sys.argv[1], len(sys.argv) > 2 and sys.argv[2] == 'stress')
