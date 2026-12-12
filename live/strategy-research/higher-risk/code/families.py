"""Variant generators for the pre-registered grids. Each yields (vid, family, sym, params, trades_df_per_unit)."""
import numpy as np, pandas as pd, itertools
from data import *
from sim import CostModel, simulate, nights_21utc

T0 = pd.Timestamp('2015-01-01'); T_END = pd.Timestamp('2025-01-01')

def prep(sym, stress=False, cache={}):
    key = (sym, stress)
    if key in cache: return cache[key]
    m = load_m15(sym)
    gb = None
    if sym in ('EURGBP', 'DE40'):
        g = load_m15('GBPUSD' if sym == 'EURGBP' else 'EURUSD').c
        gb = g.reindex(m.index, method='ffill').bfill().values
    conv = None; med = None
    if sym in CONV:
        pair, sg = CONV[sym]
        if pair is None: conv = np.full(len(m), 1.0/sg)
        else:
            g = load_m15(pair).c.reindex(m.index, method='ffill').bfill().values
            conv = g if sg > 0 else 1.0/g
    if sym in IDX4:
        med = float(np.nanmedian(m.spr.values))
    cm = CostModel(sym, stress, gb, conv, med)
    d = daily_21utc(m)
    atr = atr_known_at(m, d)
    cache[key] = (m, cm, d, atr); return cache[key]

def bar_at(m, ts):
    """index of first bar with time >= ts, -1 if none."""
    i = m.index.searchsorted(ts)
    return np.where(i < len(m), i, -1)

# ---------------- F7 time-of-day ----------------
def f7(sym, stress=False):
    m, cm, d, atr = prep(sym, stress)
    t = m.index
    sel = (t >= T0) & (t < T_END) & (t.minute == 0) & (t.weekday < 5) & np.isfinite(atr)
    base = np.nonzero(sel)[0]
    for H in (1, 2, 4):
        xi = bar_at(m, t[base] + pd.Timedelta(hours=H))
        ok = (xi > 0)
        ok &= (t[np.maximum(xi,0)] - t[base]) <= pd.Timedelta(hours=H)   # exact exit bar exists (no weekend/gap)
        for hr in range(24):
            k = base[ok & (t[base].hour == hr)]; x = xi[ok & (t[base].hour == hr)]
            for side in (1, -1):
                df = simulate(sym, m, cm, k, np.full(len(k), side), 0.5*atr[k], np.zeros(len(k)), x)
                yield f'F7|{sym}|h{hr}|H{H}|{"L" if side>0 else "S"}', 'F7', sym, dict(h=hr,H=H,side=side), df

# ---------------- F8 opening-range breakout ----------------
def f8(sym, stress=False):
    m, cm, d, atr = prep(sym, stress)
    t = m.index; o, h, l = m.o.values, m.h.values, m.l.values
    sp = cm.path_spread(m); slip = cm.slip(False)
    days = pd.date_range(T0, T_END - pd.Timedelta(days=1), freq='D')
    days = days[days.weekday < 5]
    for S, N, M in itertools.product((0, 7, 13), (1, 2), (3, 6)):
        rs = days + pd.Timedelta(hours=S)
        i0 = m.index.searchsorted(rs); i1 = m.index.searchsorted(rs + pd.Timedelta(hours=N))
        i2 = m.index.searchsorted(rs + pd.Timedelta(hours=N+M)); ix = m.index.searchsorted(rs + pd.Timedelta(hours=N+8))
        good = (i1 - i0 == 4*N) & (i1 < len(m)) & (ix < len(m))
        good &= (t[np.minimum(i0, len(m)-1)] == rs)
        # weekend guard: time-exit bar must be within the same trading week
        good &= (t[np.minimum(ix, len(m)-1)] - rs) <= pd.Timedelta(hours=N+8)
        cand = {1: [], -1: []}
        for a, b, c_, x in zip(i0[good], i1[good], i2[good], ix[good]):
            rh = h[a:b].max(); rl = l[a:b].min()
            if rh <= rl: continue
            for side in (1, -1):
                seg = np.nonzero(h[b:c_] > rh)[0] if side > 0 else np.nonzero(l[b:c_] < rl)[0]
                if len(seg) == 0: continue
                j = b + seg[0]
                if side > 0:
                    lvl = max(rh, o[j]); eprice = lvl + sp[j]          # ask fill (kernel adds slip)
                    e = eprice + slip
                    far = e - rl; mid = e - (rh + rl)/2
                else:
                    lvl = min(rl, o[j]); eprice = lvl
                    e = eprice - slip
                    far = (rh + sp[j]) - e; mid = ((rh + rl)/2 + sp[j]) - e
                cand[side].append((j, eprice, far, mid, x))
        for side in (1, -1):
            arr = np.array(cand[side]) if cand[side] else np.zeros((0, 5))
            for stp, tg in itertools.product(('far', 'mid'), (1.0, 2.0, 0.0)):
                if len(arr) == 0:
                    df = pd.DataFrame()
                else:
                    sd = arr[:, 2] if stp == 'far' else arr[:, 3]
                    keep = sd > 0
                    a2 = arr[keep]; sd = sd[keep]
                    df = simulate(sym, m, cm, a2[:, 0].astype(int), np.full(len(a2), side), sd, tg*sd,
                                  a2[:, 4].astype(int), eprice=a2[:, 1])
                yield (f'F8|{sym}|S{S}|N{N}|M{M}|{stp}|T{tg:g}|{"L" if side>0 else "S"}', 'F8', sym,
                       dict(S=S, N=N, M=M, stop=stp, tgt=tg, side=side), df)

# ---------------- F10 weekly gap (FX / metals) ----------------
def f10(sym, stress=False):
    m, cm, d, atr = prep(sym, stress)
    t = m.index; o, c = m.o.values, m.c.values
    gapidx = np.nonzero(np.diff(t.values) > np.timedelta64(24, 'h'))[0] + 1
    gapidx = gapidx[(t[gapidx] >= T0) & (t[gapidx] < T_END) & np.isfinite(atr[gapidx])]
    gap = o[gapidx] - c[gapidx - 1]
    for g in (0.10, 0.25, 0.50):
        sel = np.abs(gap) >= g*atr[gapidx]
        k = gapidx[sel]; gp = gap[sel]
        for mode, ex in itertools.product(('fade', 'follow'), ('4h', '24h', 'fill')):
            side = (-np.sign(gp) if mode == 'fade' else np.sign(gp)).astype(int)
            hrs = 4 if ex == '4h' else 24
            x = bar_at(m, t[k] + pd.Timedelta(hours=hrs))
            ok = x > 0
            tg = np.abs(gp) if (ex == 'fill' and mode == 'fade') else np.zeros(len(k))
            df = simulate(sym, m, cm, k[ok], side[ok], 0.5*atr[k[ok]], tg[ok], x[ok])
            yield f'F10|{sym}|g{g}|{mode}|{ex}', 'F10', sym, dict(g=g, mode=mode, exit=ex), df

# ---------------- F10i index overnight gap (daily bars) ----------------
def index_daily(sym):
    df = load_raw(sym)
    df['date'] = df.server.dt.normalize()
    g = df.groupby('date')
    dd = pd.DataFrame({'o': g.open.first(), 'h': g.high.max(), 'l': g.low.min(), 'c': g.close.last()})
    dd = dd[dd.index.weekday < 5]
    pc = dd.c.shift(1)
    tr = pd.concat([dd.h-dd.l, (dd.h-pc).abs(), (dd.l-pc).abs()], axis=1).max(axis=1)
    dd['atr'] = tr.rolling(14).mean().shift(1)     # known before today's open
    dd['pc'] = pc
    return dd

def f10i(sym, stress=False, eurusd=None):
    dd = index_daily(sym)
    dd = dd[(dd.index >= '2013-01-01') & (dd.index < '2025-01-01')].dropna()
    spr = IDX_SPREAD[sym]*(1.5 if stress else 1.0)
    slip = 0.25*spr*(2 if stress else 1)
    if sym == 'DE40':
        fx = eurusd.reindex(dd.index, method='ffill').bfill().values
    else:
        fx = np.ones(len(dd))
    upu = 0.1*fx                                       # $ per index point per 0.01 lot (assumed, unverified)
    gap = (dd.o - dd.pc).values
    for g in (0.25, 0.5, 1.0):
        sel = np.abs(gap) >= g*dd.atr.values
        for mode, ex in itertools.product(('fade', 'follow'), ('close', 'fill')):
            s = dd[sel]; gp = gap[sel]; u = upu[sel]
            side = (-np.sign(gp) if mode == 'fade' else np.sign(gp))
            e = s.o.values + side*(spr/2 + slip)
            sd = 0.5*s.atr.values
            stop = e - side*sd
            xp = s.c.values - side*(spr/2 + slip); how = np.zeros(len(s), int)
            if ex == 'fill' and mode == 'fade':
                tgt = s.pc.values
                hit_t = np.where(side > 0, s.h.values - spr/2 >= tgt, s.l.values + spr/2 <= tgt)
                xp = np.where(hit_t, tgt, xp); how = np.where(hit_t, 2, how)
            hit_s = np.where(side > 0, s.l.values - spr/2 <= stop, s.h.values + spr/2 >= stop)   # stop first
            xp = np.where(hit_s, stop - side*slip, xp); how = np.where(hit_s, 1, how)
            mae = np.where(side > 0, e - (s.l.values - spr/2), (s.h.values + spr/2) - e)
            mae = np.minimum(np.maximum(mae, 0), sd + slip)
            pnl = side*(xp - e)*u
            risk = (sd + spr/2 + slip)*u
            t_e = (s.index + pd.Timedelta(hours=8)).values     # nominal; daily bars, entry at open
            df = pd.DataFrame({'entry_t': s.index.values, 'exit_t': (s.index + pd.Timedelta(hours=20)).values,
                               'side': side.astype(int), 'entry': e, 'exit': xp, 'how': how, 'stop_d': sd,
                               'pnl_u': pnl, 'risk_u': risk, 'mae_u': mae*u, 'fixed_u': 0.0, 'swap_u': 0.0,
                               'same_bar': False})
            yield f'F10i|{sym}|g{g}|{mode}|{ex}', 'F10i', sym, dict(g=g, mode=mode, exit=ex), df

# ---------------- G gold daily swing ----------------
def rsi(c, n=2):
    dlt = c.diff(); up = dlt.clip(lower=0); dn = (-dlt).clip(lower=0)
    au = up.ewm(alpha=1/n, adjust=False).mean(); ad = dn.ewm(alpha=1/n, adjust=False).mean()
    return 100 - 100/(1 + au/ad.replace(0, np.nan))

def g_trades(m, d, entry_sig, exit_sig, side, k_atr, max_days):
    """Sequential: signal at close of day i -> enter at open of day i+1 (first M15 bar). Exit when stop hit (day low/high
    vs stop) or exit_sig at close of day j -> exit at open of day j+1, or after max_days closes. One position at a time."""
    o = d.o.values; lo = d.l.values; hi = d.h.values; atr = d.atr.values
    first = m.index.get_indexer(d.first_t.values)
    n = len(d); out = []
    i = 0
    while i < n - 1:
        if entry_sig[i] and np.isfinite(atr[i]) and d.index[i] >= pd.Timestamp('2010-01-01'):
            ent = i + 1; e = o[ent]; sd = k_atr*atr[i]; stop = e - side*sd
            j = ent; xi = None
            while j < n:
                if (side > 0 and lo[j] <= stop) or (side < 0 and hi[j] >= stop):
                    xi = first[j+1] if j+1 < n else len(m)-1; break  # kernel finds the exact stop bar before this
                held = j - ent + 1
                if (exit_sig[j] or held >= max_days) and j+1 < n:
                    xi = first[j+1]; break
                j += 1
            if xi is None: break
            out.append((first[ent], side, sd, xi))
            i = j + 1 if j + 1 > i else i + 1
            continue
        i += 1
    return out

def g_variants(stress=False):
    sym = 'XAUUSD'
    m, cm, d, atr_m = prep(sym, stress)
    c = d.c; hh = d.h; ll = d.l
    specs = []
    for N, M, k in itertools.product((10, 20, 55), (5, 10, 20), (1.5, 2, 3)):
        upN = c > hh.rolling(N).max().shift(1); dnN = c < ll.rolling(N).min().shift(1)
        exL = c < ll.rolling(M).min().shift(1); exS = c > hh.rolling(M).max().shift(1)
        specs.append((f'G1|N{N}|M{M}|k{k}|L', dict(N=N, M=M, k=k, side=1), upN, exL, 1, k, 10**6))
        specs.append((f'G1|N{N}|M{M}|k{k}|S', dict(N=N, M=M, k=k, side=-1), dnN, exS, -1, k, 10**6))
    for (f, s), k in itertools.product(((10, 50), (20, 100), (50, 200)), (2, 3)):
        fa = c.rolling(f).mean(); sl = c.rolling(s).mean()
        up = (fa > sl) & (fa.shift(1) <= sl.shift(1)); dn = (fa < sl) & (fa.shift(1) >= sl.shift(1))
        specs.append((f'G2|{f}/{s}|k{k}|L', dict(f=f, s=s, k=k, side=1), up, fa < sl, 1, k, 10**6))
        specs.append((f'G2|{f}/{s}|k{k}|S', dict(f=f, s=s, k=k, side=-1), dn, fa > sl, -1, k, 10**6))
    r2 = rsi(c, 2); sma200 = c.rolling(200).mean()
    for tq, ex, k in itertools.product((5, 10, 20), ('r50', 'r70', 'd5', 'd10'), (2, 3)):
        eL = (r2 < tq) & (c > sma200); eS = (r2 > 100-tq) & (c < sma200)
        if ex.startswith('r'):
            X = int(ex[1:]); xL = r2 > X; xS = r2 < 100-X; md = 10**6
        else:
            xL = xS = pd.Series(False, index=c.index); md = int(ex[1:])
        specs.append((f'G3|t{tq}|{ex}|k{k}|L', dict(t=tq, exit=ex, k=k, side=1), eL, xL, 1, k, md))
        specs.append((f'G3|t{tq}|{ex}|k{k}|S', dict(t=tq, exit=ex, k=k, side=-1), eS, xS, -1, k, md))
    for L, z0, H, k in itertools.product((10, 20), (1.5, 2, 2.5), (3, 5, 10), (2, 3)):
        z = (c - c.rolling(L).mean())/c.rolling(L).std()
        nos = pd.Series(False, index=c.index)
        specs.append((f'G4|L{L}|z{z0}|H{H}|k{k}|L', dict(L=L, z=z0, H=H, k=k, side=1), z < -z0, nos, 1, k, H))
        specs.append((f'G4|L{L}|z{z0}|H{H}|k{k}|S', dict(L=L, z=z0, H=H, k=k, side=-1), z > z0, nos, -1, k, H))
    for vid, p, es, xs, side, k, md in specs:
        tr = g_trades(m, d, es.fillna(False).values, xs.fillna(False).values, side, k, md)
        if tr:
            a = np.array(tr)
            df = simulate(sym, m, cm, a[:, 0].astype(int), a[:, 1].astype(int), a[:, 2], np.zeros(len(a)),
                          a[:, 3].astype(int))
        else:
            df = pd.DataFrame()
        yield vid, vid.split('|')[0], sym, p, df
