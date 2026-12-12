import numpy as np, pandas as pd, sys, time, pickle, os
from data import *
from families import f7, f8, f10, f10i, g_variants
OUT = '/home/claude/hr/out/'; os.makedirs(OUT, exist_ok=True)
DSTART = {'F7':'2015-01-01','F8':'2015-01-01','F10':'2015-01-01','F10i':'2013-01-01','G1':'2010-01-01',
          'G2':'2010-01-01','G3':'2010-01-01','G4':'2010-01-01'}
VS, VE = pd.Timestamp('2018-01-01'), pd.Timestamp('2025-01-01')

def evaluate(fam, df, B=50.0):
    res = {}
    if len(df) == 0:
        return dict(nD=0, nV=0), None
    df = df.copy()
    df['u50'] = np.floor(B/df.risk_u.values + 1e-9); df['u25'] = np.floor(25.0/df.risk_u.values + 1e-9)
    df['R'] = df.u50*df.pnl_u/B
    et = pd.DatetimeIndex(df.entry_t)
    inD = (et >= pd.Timestamp(DSTART[fam])) & (et < VS); inV = (et >= VS) & (et < VE)
    f = df.u50 > 0
    for tag, mask in (('D', inD), ('V', inV)):
        r = df.R.values[mask & f]
        res['n'+tag] = len(r); res['sig'+tag] = int(mask.sum())
        res['inf25_'+tag] = int((mask & (df.u25 == 0)).sum()); res['inf50_'+tag] = int((mask & ~f).sum())
        res['mR'+tag] = r.mean() if len(r) else np.nan
        res['t'+tag] = r.mean()/r.std(ddof=1)*np.sqrt(len(r)) if len(r) > 2 and r.std() > 0 else np.nan
    yv = pd.Series(df.R.values[inV & f], index=et[inV & f]).groupby(lambda x: x.year).sum()
    res['yrsV'] = int((yv.reindex(range(2018, 2025)).fillna(0) > 0).sum())
    res['qs'] = float(df.same_bar.values[f].mean()) if f.any() else np.nan
    cols = ['entry_t','exit_t','side','R','u50','u25','pnl_u','risk_u','mae_u','same_bar','how'] + [c for c in ('entry','sym') if c in df.columns]
    keep = df[f & (inD | inV)][cols]
    return res, keep

def run(which, stress=False, only=None):
    gens = []
    if which == 'F7': gens = [f7(s, stress) for s in FX+METALS]
    if which == 'F8': gens = [f8(s, stress) for s in FX+METALS]
    if which == 'F10': gens = [f10(s, stress) for s in FX+METALS]
    if which == 'F10i':
        eu = load_m15('EURUSD').c
        gens = [f10i(s, stress, eu) for s in INDICES]
    if which == 'G': gens = [g_variants(stress)]
    rows = []; trades = {}
    t0 = time.time()
    for g in gens:
        for vid, fam, sym, p, df in g:
            if only is not None and vid not in only: continue
            r, keep = evaluate(fam, df)
            rows.append(dict(vid=vid, fam=fam, sym=sym, **{f'p_{k}': v for k, v in p.items()}, **r))
            trades[vid] = keep
        print(which, len(rows), round(time.time()-t0), flush=True)
    tag = 'stress' if stress else 'base'
    pd.DataFrame(rows).to_csv(OUT+f'ledger_{which}_{tag}.csv', index=False)
    with open(OUT+f'trades_{which}_{tag}.pkl', 'wb') as fh: pickle.dump(trades, fh)

if __name__ == '__main__':
    run(sys.argv[1], len(sys.argv) > 2 and sys.argv[2] == 'stress')
