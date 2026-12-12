"""HR batch 8: conditional intraday (PREREG_HR_BATCH8_CONDITIONAL_INTRADAY_20261212.md). $37.50 basis."""
import numpy as np, pandas as pd, itertools
from data import *
from families2 import Ctx, concat, day_frame
import families3
from families3 import ICtx, sim_rows

def daily_ext(C):
    d = C.d; r = d.h - d.l
    e = pd.DataFrame({'r1': r.shift(1), 'nr4': r.shift(1) <= r.rolling(4).min().shift(1) + 1e-12,
                      'nr7': r.shift(1) <= r.rolling(7).min().shift(1) + 1e-12,
                      'inside': (d.h.shift(1) <= d.h.shift(2)) & (d.l.shift(1) >= d.l.shift(2)),
                      'ph': d.h.shift(1), 'pl': d.l.shift(1), 'pc': d.c.shift(1), 'patr': d.atr.shift(1),
                      'sma50': d.c.rolling(50).mean().shift(1), 'sma200': d.c.rolling(200).mean().shift(1)}, index=d.index)
    return e

def session_frame(C, kind):
    """per day: so (session open bar), e1 (end of J1 entry window), e2 (end of J2 window), sx (exit bar) + daily ext."""
    if kind == 'fx':
        f0 = day_frame(C); D = f0.index
        so = f0.i07.values; sx = f0.i1945.values; e1 = f0.i16.values; e2 = C.at(D + pd.Timedelta(hours=14))
    else:
        f0 = C.f; D = f0.index
        so = f0.io.values.astype(int); sx = f0.ix.values.astype(int)
        e1 = C.t.searchsorted(C.t[sx] - pd.Timedelta(hours=1)); e2 = np.minimum(C.t.searchsorted(C.t[so] + pd.Timedelta(hours=4)), sx - 1)
    ex = daily_ext(C).reindex(D)
    f = pd.DataFrame({'so': so, 'e1': e1, 'e2': e2, 'sx': sx}, index=D).join(ex)
    f = f[(f.so > 0) & (f.e2 > f.so) & (f.e1 > f.so) & (f.sx > f.e1) & np.isfinite(f.patr) & np.isfinite(f.ph)]
    return f

def j1(ctxs, units, kinds):
    for unit, N, ins, stp, ex in itertools.product(units, (4, 7), ('no', 'yes'), ('far', 'mid'), ('eod', '2R')):
        dfs = []
        for s in units[unit]:
            C = ctxs[s]; f = kinds[s]; slip = C.cm.slip(False); rows = []
            for so, e1, sx, ph, pl, nr4, nr7, inside in zip(f.so.values, f.e1.values, f.sx.values, f.ph.values, f.pl.values,
                                                            f.nr4.values, f.nr7.values, f.inside.values):
                if not (nr4 if N == 4 else nr7): continue
                if ins == 'yes' and not inside: continue
                so, e1, sx = int(so), int(e1), int(sx)
                if C.o[so] >= ph or C.o[so] <= pl: continue          # opened outside the range: no clean break
                ju = np.nonzero(C.h[so:e1] >= ph)[0]; jd = np.nonzero(C.l[so:e1] <= pl)[0]
                a = ju[0] if len(ju) else 10**9; b = jd[0] if len(jd) else 10**9
                if a == b: continue
                side = 1 if a < b else -1; j = so + min(a, b)
                if side > 0: ep = max(ph, C.o[j]) + C.sp[j]; e = ep + slip; ref = pl if stp == 'far' else (ph+pl)/2; sd = e - ref
                else: ep = min(pl, C.o[j]); e = ep - slip; ref = ph if stp == 'far' else (ph+pl)/2; sd = ref + C.sp[j] - e
                if sd <= 0: continue
                rows.append((j, side, sd, 2*sd if ex == '2R' else 0.0, sx, ep))
            dfs.append(sim_rows(C, rows, eprice=True))
        yield f'J1|{unit}|N{N}|in{ins}|{stp}|{ex}', 'J1', unit, dict(N=N, ins=ins, stop=stp, exit=ex), concat(dfs)

def j2(ctxs, units, kinds):
    for unit, T, k, ex in itertools.product(units, (50, 200), (0.25, 0.5, 0.75), ('eod', '1R')):
        dfs = []
        for s in units[unit]:
            C = ctxs[s]; f = kinds[s]; rows = []
            sma = f['sma50' if T == 50 else 'sma200'].values
            for so, e2, sx, pc, atr, sm in zip(f.so.values, f.e2.values, f.sx.values, f.pc.values, f.patr.values, sma):
                if not np.isfinite(sm) or pc == sm: continue
                side = 1 if pc > sm else -1; so, e2, sx = int(so), int(e2), int(sx)
                lvl = C.o[so] - side*k*atr
                hit = np.nonzero(C.l[so+1:e2+1] <= lvl)[0] if side > 0 else np.nonzero(C.h[so+1:e2+1] >= lvl)[0]
                if not len(hit): continue
                j = so + 1 + hit[0]
                ep = (min(lvl, C.o[j]) + C.sp[j]) if side > 0 else max(lvl, C.o[j])
                sd = 0.5*atr
                rows.append((j, side, sd, sd if ex == '1R' else 0.0, sx, ep))
            dfs.append(sim_rows(C, rows, eprice=True))
        yield f'J2|{unit}|T{T}|k{k}|{ex}', 'J2', unit, dict(T=T, k=k, exit=ex), concat(dfs)

def j3(ctxs, syms):
    for g, R, mode, ex in itertools.product((1.0, 1.5, 2.0), (15, 30), ('follow', 'fail'), ('close', '2R')):
        dfs = []
        for s in syms:
            C = ctxs[s]; f = C.f.dropna(subset=['pcash']); slip = C.cm.slip(False); rows = []
            for io, ix, pcash, atr in zip(f.io.values, f.ix.values, f.pcash.values, f.atr.values):
                a = int(io); ix = int(ix); gap = C.o[a] - pcash
                if abs(gap) < g*atr: continue
                b = a + R//15; c_ = min(b + 12, ix)
                if c_ <= b or C.t[b-1] - C.t[a] != pd.Timedelta(minutes=R-15): continue
                rh = C.h[a:b].max(); rl = C.l[a:b].min()
                if rh <= rl: continue
                side = int(np.sign(gap)) if mode == 'follow' else -int(np.sign(gap))
                seg = np.nonzero(C.h[b:c_] > rh)[0] if side > 0 else np.nonzero(C.l[b:c_] < rl)[0]
                if not len(seg): continue
                j = b + seg[0]
                if side > 0: ep = max(rh, C.o[j]) + C.sp[j]; sd = ep + slip - rl
                else: ep = min(rl, C.o[j]); sd = rh + C.sp[j] - (ep - slip)
                if sd <= 0: continue
                rows.append((j, side, sd, 2*sd if ex == '2R' else 0.0, ix, ep))
            dfs.append(sim_rows(C, rows, eprice=True))
        yield f'J3|US13|g{g}|R{R}|{mode}|{ex}', 'J3', 'US13', dict(g=g, R=R, mode=mode, exit=ex), concat(dfs)

def hourly(C):
    t = C.t; hr = t.floor('h')
    first = np.r_[True, hr[1:] != hr[:-1]]
    st = np.nonzero(first)[0]; en = np.r_[st[1:], len(t)]
    H = pd.DataFrame({'i0': st, 'i1': en - 1, 'o': C.o[st], 'h': np.maximum.reduceat(C.h, st), 'l': np.minimum.reduceat(C.l, st),
                      'c': C.c[en - 1]}, index=hr[st])
    H = H[(en - st) == 4]                                  # complete hours only
    w = 4*H.c.rolling(20).std()/H.c.rolling(20).mean()
    H['pct'] = w.rolling(121).apply(lambda x: (x[:-1] < x[-1]).mean(), raw=True)
    H['chh'] = H.h.rolling(20).max().shift(1); H['cll'] = H.l.rolling(20).min().shift(1)
    tr = np.maximum(H.h - H.l, np.maximum((H.h - H.c.shift(1)).abs(), (H.l - H.c.shift(1)).abs()))
    H['atr'] = tr.rolling(20).mean()
    return H

def j4(ctxs, units, kinds, Hs):
    for unit, p, stp, Hh in itertools.product(units, (0.10, 0.20), ('chan', 'atr'), (4, 8)):
        dfs = []
        for s in units[unit]:
            C = ctxs[s]; H = Hs[s]; f = kinds[s]; rows = []
            sig = H[(H.pct <= p) & ((H.c > H.chh) | (H.c < H.cll)) & np.isfinite(H.atr)]
            ent = sig.i1.values + 1                               # next M15 bar after the signal hour closes
            ok = ent < len(C.t); sig = sig[ok]; ent = ent[ok]
            # allowed window: entry between session open and e1 of that day's frame
            day = C.t[ent].normalize()
            fr = f.reindex(day)
            okw = fr.so.notna().values.copy()
            okw[okw] &= (ent[okw] >= fr.so.values[okw]) & (ent[okw] <= fr.e1.values[okw])
            okw &= np.asarray((C.t[ent] - C.t[np.maximum(ent-1, 0)]) <= pd.Timedelta(minutes=15))   # contiguous
            sig = sig[okw]; ent = ent[okw]; fr = fr[okw]
            seen = set()
            for (ts, r), e_i, sx in zip(sig.iterrows(), ent, fr.sx.values):
                dkey = C.t[e_i].normalize()
                if dkey in seen: continue
                seen.add(dkey)
                side = 1 if r.c > r.chh else -1
                xi = min(int(C.t.searchsorted(C.t[e_i] + pd.Timedelta(hours=Hh))), int(sx))
                if xi <= e_i: continue
                e_est = C.o[e_i] + (C.sp[e_i] if side > 0 else 0)
                sd = (e_est - r.cll) if (stp == 'chan' and side > 0) else ((r.chh + C.sp[e_i] - e_est) if stp == 'chan' else r.atr)
                if sd <= 0: continue
                rows.append((e_i, side, sd, 0.0, xi, np.nan))
            dfs.append(sim_rows(C, rows, eprice=True))
        yield f'J4|{unit}|p{p}|{stp}|H{Hh}', 'J4', unit, dict(p=p, stop=stp, H=Hh), concat(dfs)
