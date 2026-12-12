import numpy as np, pandas as pd, itertools
from families2 import concat
from families3 import sim_rows

def k1(ctxs, units, kinds):
    for unit, h, k, filt in itertools.product(units, (2, 4), (0.5, 0.75, 1.0), ('none', 'trend')):
        dfs = []
        for s in units[unit]:
            C = ctxs[s]; f = kinds[s]; rows = []
            for so, sx, atr, pc, sma in zip(f.so.values, f.sx.values, f.patr.values, f.pc.values, f.sma50.values):
                so, sx = int(so), int(sx)
                i = int(C.t.searchsorted(C.t[so] + pd.Timedelta(hours=h)))
                if i >= sx - 1 or C.t[i] != C.t[so] + pd.Timedelta(hours=h): continue
                mv = C.o[i] - C.o[so]
                if abs(mv) < k*atr: continue
                side = -int(np.sign(mv))
                if filt == 'trend':
                    if not np.isfinite(sma): continue
                    if (side > 0) != (pc > sma): continue
                rows.append((i, side, 0.5*atr, 0.0, sx, np.nan))
            dfs.append(sim_rows(C, rows, eprice=True))
        yield f'K1|{unit}|h{h}|k{k}|{filt}', 'K1', unit, dict(h=h, k=k, filt=filt), concat(dfs)

def k2(ctxs, syms):
    frames = {s: ctxs[s].f.dropna(subset=['pcash']) for s in syms}
    days = sorted(set().union(*[set(f.index) for f in frames.values()]))
    for h, n, legs in itertools.product((1, 2, 3), (1, 2), ('ls', 'long')):
        rows = {s: [] for s in syms}
        for d in days:
            sc = []
            for s in syms:
                f = frames[s]
                if d not in f.index: continue
                r = f.loc[d]; C = ctxs[s]; io = int(r.io)
                i = int(C.t.searchsorted(C.t[io] + pd.Timedelta(hours=h)))
                if i >= int(r.ix) - 1 or C.t[i] != C.t[io] + pd.Timedelta(hours=h): continue
                sc.append(((C.o[i] - r.pcash)/r.atr, s, i, int(r.ix), r.atr))
            if len(sc) < 2*n + 1: continue
            sc.sort()
            for z, s, i, ix, atr in sc[:n]: rows[s].append((i, 1, 0.5*atr, 0.0, ix, np.nan))
            if legs == 'ls':
                for z, s, i, ix, atr in sc[-n:]: rows[s].append((i, -1, 0.5*atr, 0.0, ix, np.nan))
        dfs = [sim_rows(ctxs[s], rows[s], eprice=True) for s in syms]
        yield f'K2|US13|h{h}|n{n}|{legs}', 'K2', 'US13', dict(h=h, n=n, legs=legs), concat(dfs)

def k3(ctxs, syms):
    frames = {s: ctxs[s].f.dropna(subset=['pcash']) for s in syms}
    days = sorted(set().union(*[set(f.index) for f in frames.values()]))
    out = {}
    for h, n, legs in itertools.product((1, 2, 3), (1, 2), ('ls', 'long')):
        rows = {s: [] for s in syms}
        for d in days:
            sc = []
            for s in syms:
                f = frames[s]
                if d not in f.index: continue
                r = f.loc[d]; C = ctxs[s]; io = int(r.io)
                i = int(C.t.searchsorted(C.t[io] + pd.Timedelta(hours=h)))
                if i >= int(r.ix) - 1 or C.t[i] != C.t[io] + pd.Timedelta(hours=h): continue
                sc.append(((C.o[i] - r.pcash)/r.atr, s, i, int(r.ix), r.atr))
            if len(sc) < 2*n + 1: continue
            sc.sort()
            for z, s, i, ix, atr in sc[-n:]: rows[s].append((i, 1, 0.5*atr, 0.0, ix, np.nan))
            if legs == 'ls':
                for z, s, i, ix, atr in sc[:n]: rows[s].append((i, -1, 0.5*atr, 0.0, ix, np.nan))
        dfs = []
        for s in syms:
            df = sim_rows(ctxs[s], rows[s], eprice=True)
            if df is not None and len(df): df['sym'] = s
            dfs.append(df)
        out[f'K3|h{h}|n{n}|{legs}'] = concat(dfs)
    return out
