import itertools, pickle, sys, numpy as np, pandas as pd
from data import *
import run_search, families
from run_search import evaluate
from families2 import Ctx, concat
from families3 import sim_rows
tag = sys.argv[1] if len(sys.argv) > 1 else 'base'
stress = tag == 'stress'; delay = tag == 'delay'
U = FX + XFX10; MAJ = [s for s in FX if s != 'EURGBP']
ctxs = {}
for s in U:
    families.T0 = pd.Timestamp('2010-01-01' if s in FX else '2015-01-01'); ctxs[s] = Ctx(s, stress)
run_search.DSTART['R'] = '2010-01-01'; run_search.VS = pd.Timestamp('2018-01-01')
ret = pd.DataFrame({s: np.log(ctxs[s].d.c).diff() for s in U})
for s in ('USDJPY', 'USDCAD', 'USDCHF'): pass   # sign of a factor does not matter for PCA/regression fits
M = ret[MAJ].dropna(); W = 250
# residuals per (K, pair) using trailing window ending day before; betas applied to day t
RES = {}
for K in (0, 1, 3):
    E = pd.DataFrame(index=ret.index, columns=U, dtype=float)
    if K == 0: E[:] = ret.values; RES[K] = E; continue
    idx = ret.index
    for j in range(W, len(idx)):
        t = idx[j]; win = ret.iloc[j - W:j]
        Mw = win[MAJ].dropna()
        if len(Mw) < 200: continue
        mu = Mw.mean(); X = Mw - mu
        _, _, Vt = np.linalg.svd(X.values, full_matrices=False); V = Vt[:K].T
        F = X.values @ V; ft = (ret.loc[t, MAJ].values - mu.values) @ V
        if not np.all(np.isfinite(ft)): continue
        Fc = np.column_stack([np.ones(len(F)), F])
        for s in U:
            y = win[s].reindex(Mw.index).values; ok = np.isfinite(y)
            if ok.sum() < 200 or not np.isfinite(ret.loc[t, s]): continue
            b = np.linalg.lstsq(Fc[ok], y[ok], rcond=None)[0]
            E.loc[t, s] = ret.loc[t, s] - (b[0] + ft @ b[1:])
    RES[K] = E
pickle.dump(RES, open('out/b25_res.pkl', 'wb'))
rows = []; T = {}
for K, L, z0, H in itertools.product((1, 3, 0), (3, 5, 10), (1.5, 2.0), (2, 5, 10)):
    dfs = []
    for s, C in ctxs.items():
        d = C.d; lab = d.index; e = RES[K][s].reindex(lab)
        sd = e.rolling(W, min_periods=200).std().shift(1)
        S = (e.rolling(L).sum() / (sd * np.sqrt(L))).values
        t0 = pd.Timestamp('2010-01-01' if s in FX else '2015-01-01'); rr = []; busy = -1
        for i in np.nonzero((np.abs(S) >= z0) & (lab >= t0))[0]:
            if i + 1 + H >= len(d): continue
            et = lab[i + 1] + pd.Timedelta(hours=1) + (pd.Timedelta(days=1) if delay else pd.Timedelta(0))
            xt = lab[i + 1 + H] + pd.Timedelta(hours=1)
            ei = int(C.t.searchsorted(et)); xi = int(C.t.searchsorted(xt))
            if ei <= busy or ei >= len(C.t) or xi >= len(C.t) or xi <= ei or C.t[ei] - et > pd.Timedelta(hours=2): continue
            a = d.atr.iloc[i]
            if not np.isfinite(a): continue
            rr.append((ei, -int(np.sign(S[i])), 2.0 * a, 0.0, xi, np.nan)); busy = xi
        dfs.append(sim_rows(C, rr, eprice=True))
    vid = f'RR|K{K}|L{L}|z{z0}|H{H}'
    r, keep = evaluate('R', concat(dfs), B=37.5)
    rows.append(dict(vid=vid, fam='RR', sym='FX18', p_K=K, p_L=L, p_z=z0, p_H=H, counted=K > 0, **r)); T[vid] = keep
pd.DataFrame(rows).to_csv(f'out/ledger_B25_{tag}.csv', index=False); pickle.dump(T, open(f'out/trades_B25_{tag}.pkl', 'wb'))
pd.set_option('display.width', 250)
print(pd.DataFrame(rows)[['vid','nD','mRD','tD','nV','mRV','tV','yrsV']].round(3).to_string())
