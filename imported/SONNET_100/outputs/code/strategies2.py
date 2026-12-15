"""Batch 2 strategies S011-S020 (trend / breakout / persistence family). Same causal rules and interface as strategies1.py.
Grids were declared here BEFORE batch 2 was run. H4 blocks: broker hours [0-4),[4-8)... a block is 'completed' only at its last M15 bar (slot%16==15).
"""
import math
from common import PIP, SYMS
from strategies1 import prep, mean, r1, grid  # noqa: F401  (prep re-exported for run_batch)


def h4(d):
    """Completed H4 block series: ends (bar idx), close, range pips; lastblk[i] = index into lists of newest completed block at bar i."""
    if '_h4' in d: return d['_h4']
    n = d['n']; ends = []; cl = []; rg = []; lastblk = [-1] * n; cur = -1
    hi = None; lo = None
    for i in range(n):
        h, l = d['h'][i], d['l'][i]
        if d['slot'][i] % 16 == 0 or hi is None: hi, lo = h, l
        else: hi = max(hi, h); lo = min(lo, l)
        if d['slot'][i] % 16 == 15:
            ends.append(i); cl.append(d['c'][i]); rg.append((hi - lo) / PIP); cur += 1
        lastblk[i] = cur
    d['_h4'] = (ends, cl, rg, lastblk)
    return d['_h4']


def ema(x, span):
    a = 2 / (span + 1); out = []; e = None
    for v in x:
        e = v if e is None else e + a * (v - e); out.append(e)
    return out


def datr10(d, k): return mean(d['drange'][k - 10:k])


# ---- S011 Donchian N-day channel breakout (prior completed days only)
def g011(ctx, p):
    out = []; N = p['N']
    for s in SYMS:
        d = ctx[s]; done = set()
        for i in range(d['start'], d['n']):
            k = d['dayidx'][i]
            if k < max(N, 10) or (k, 0) in done and (k, 1) in done: continue
            hh = max(d['dhigh'][k - N:k]); ll = min(d['dlow'][k - N:k]); a = datr10(d, k)
            if d['c'][i] > hh and (k, 0) not in done:
                done.add((k, 0)); out.append((s, i, 'BUY', r1(a), r1(1.5 * a), 92))
            elif d['c'][i] < ll and (k, 1) not in done:
                done.add((k, 1)); out.append((s, i, 'SELL', r1(a), r1(1.5 * a), 92))
    return out


# ---- S012 Kaufman efficiency-ratio gated continuation
def g012(ctx, p):
    out = []; L = p['L']; T = p['thr']
    for s in SYMS:
        d = ctx[s]; c = d['c']; n = d['n']
        ad = [0.0] + [abs(c[i] - c[i - 1]) for i in range(1, n)]
        pre = [0.0]
        for x in ad: pre.append(pre[-1] + x)
        busy = -1
        for i in range(max(d['start'], L + 1), n):
            if i <= busy: continue
            path = pre[i + 1] - pre[i + 1 - L]
            if path <= 0: continue
            net = c[i] - c[i - L]
            if abs(net) / path < T: continue
            u = d['atr96'][i]
            if u is None: continue
            out.append((s, i, 'BUY' if net > 0 else 'SELL', r1(3 * u), r1(3 * u), 16)); busy = i + 16
    return out


# ---- S013 USD-factor momentum (mean of the four pairs, normalised)
def g013(ctx, p):
    out = []; N = p['N']; T = p['thr']; base = ctx['EURUSD']
    for i in range(base['start'], base['n']):
        if base['slot'][i] != 0: continue
        t = base['t'][i]; rs = {}; ok = True
        for s in SYMS:
            d = ctx[s]; j = d['tindex'].get(t)
            if j is None: ok = False; break
            k = d['dayidx'][j]
            if k < max(N + 1, 10): ok = False; break
            rs[s] = ((d['dclose'][k - 1] - d['dclose'][k - 1 - N]) / PIP / (datr10(d, k) * math.sqrt(N)), j, k)
        if not ok: continue
        usd = -mean([v[0] for v in rs.values()])
        if abs(usd) < T: continue
        for s in SYMS:
            r, j, k = rs[s]
            if (usd > 0 and r < 0) or (usd < 0 and r > 0):
                a = datr10(ctx[s], k); out.append((s, j, 'SELL' if r < 0 else 'BUY', r1(a), r1(1.5 * a), 92))
    return out


# ---- S014 cross-sectional rank: buy strongest, sell weakest of 4 pairs
def g014(ctx, p):
    out = []; N = p['N']; base = ctx['EURUSD']
    for i in range(base['start'], base['n']):
        if base['slot'][i] != 0: continue
        t = base['t'][i]; rs = []; ok = True
        for s in SYMS:
            d = ctx[s]; j = d['tindex'].get(t)
            if j is None: ok = False; break
            k = d['dayidx'][j]
            if k < max(N + 1, 10): ok = False; break
            rs.append(((d['dclose'][k - 1] - d['dclose'][k - 1 - N]) / d['dclose'][k - 1 - N], s, j, k))
        if not ok: continue
        rs.sort()
        for (r, s, j, k), side in ((rs[-1], 'BUY'), (rs[0], 'SELL')):
            a = datr10(ctx[s], k); out.append((s, j, side, r1(a), r1(1.5 * a), 92))
    return out


# ---- S015 H4 EMA slope trend (completed H4 blocks only)
def g015(ctx, p):
    out = []
    for s in SYMS:
        d = ctx[s]; ends, cl, rg, lb = h4(d); e = ema(cl, p['span']); busy = -1
        for i in range(d['start'], d['n']):
            if d['slot'][i] % 16 != 15 or i <= busy: continue
            b = lb[i]
            if b < 25: continue
            a = mean(rg[b - 19:b + 1]); slope = (e[b] - e[b - 1]) / PIP / a
            if abs(slope) < p['thr']: continue
            out.append((s, i, 'BUY' if slope > 0 else 'SELL', r1(1.5 * a, 5), r1(2.0 * a, 5), 16)); busy = i + 16
    return out


# ---- S016 Monday-open weekly momentum: follow the first H hours of the week
def g016(ctx, p):
    out = []; H = p['H']
    for s in SYMS:
        d = ctx[s]
        for i in range(d['start'], d['n']):
            if d['dt'][i].weekday() != 0 or d['slot'][i] != H * 4 - 1: continue
            k = d['dayidx'][i]
            if k < 10 or d['dt'][d['dfirst'][k]].weekday() != 0 or d['slot'][d['dfirst'][k]] != 0: continue
            mv = (d['c'][i] - d['dopen'][k]) / PIP; a = datr10(d, k)
            if abs(mv) < p['thr'] * a: continue
            out.append((s, i, 'BUY' if mv > 0 else 'SELL', r1(0.75 * a), r1(a), 96 - H * 4))
    return out


# ---- S017 run of consecutive same-direction hourly closes
def g017(ctx, p):
    out = []; R = p['R']
    for s in SYMS:
        d = ctx[s]; c = d['c']; busy = -1
        for i in range(max(d['start'], 4 * R + 4), d['n']):
            if d['slot'][i] % 4 != 3 or i <= busy: continue
            ch = [c[i - 4 * m] - c[i - 4 * (m + 1)] for m in range(R)]
            if all(x > 0 for x in ch): side = 'BUY'
            elif all(x < 0 for x in ch): side = 'SELL'
            else: continue
            u = d['atr96'][i]
            if u is None: continue
            out.append((s, i, side, r1(3 * u), r1(2 * u), 8)); busy = i + 8
    return out


# ---- S018 H4 trend pullback to the H4 EMA
def g018(ctx, p):
    out = []
    for s in SYMS:
        d = ctx[s]; ends, cl, rg, lb = h4(d); e = ema(cl, p['span']); done = set()
        for i in range(d['start'], d['n']):
            b = lb[i]
            if b < 25 or (b in done): continue
            a = mean(rg[b - 19:b + 1]); up = e[b] > e[b - 3]; dn = e[b] < e[b - 3]
            off = p['deep'] * a * PIP
            if up and d['c'][i] <= e[b] - off: side = 'BUY'
            elif dn and d['c'][i] >= e[b] + off: side = 'SELL'
            else: continue
            done.add(b); out.append((s, i, side, r1(2 * a, 5), r1(1.5 * a, 5), 32))
    return out


# ---- S019 prior-day high/low breakout gated by short/long volatility ratio
def g019(ctx, p):
    out = []
    for s in SYMS:
        d = ctx[s]; done = set()
        for i in range(max(d['start'], 100), d['n']):
            k = d['dayidx'][i]
            if k < 10 or d['atr96'][i] is None: continue
            pr = d['drange'][k - 1]; buf = p['b'] * pr * PIP
            ratio = mean(d['rng'][i - 23:i + 1]) / d['atr96'][i]
            if ratio < p['g']: continue
            if d['c'][i] > d['dhigh'][k - 1] + buf and (k, 0) not in done: side = 'BUY'; done.add((k, 0))
            elif d['c'][i] < d['dlow'][k - 1] - buf and (k, 1) not in done: side = 'SELL'; done.add((k, 1))
            else: continue
            out.append((s, i, side, r1(0.5 * pr, 10), r1(0.75 * pr, 12), 48))
    return out


# ---- S020 prior-week high/low breakout
def g020(ctx, p):
    out = []
    for s in SYMS:
        d = ctx[s]; done = set(); wk = {}
        for k, day in enumerate(sorted(set(d['date']))):
            pass
        # build ISO-week extremes from completed days
        wkey = [dd.isocalendar()[:2] for dd in [x for x in (d['dt'][a].date() for a in d['dfirst'])]]
        wh = {}; wl = {}
        for k, key in enumerate(wkey):
            wh[key] = max(wh.get(key, -1e9), d['dhigh'][k]); wl[key] = min(wl.get(key, 1e9), d['dlow'][k])
        keys = sorted(set(wkey)); prev = {keys[m]: keys[m - 1] for m in range(1, len(keys))}
        for i in range(d['start'], d['n']):
            k = d['dayidx'][i]; key = wkey[k]
            if key not in prev: continue
            pk = prev[key]; rngw = (wh[pk] - wl[pk]) / PIP
            if rngw < 20: continue
            if d['c'][i] > wh[pk] and (key, 0) not in done: side = 'BUY'; done.add((key, 0))
            elif d['c'][i] < wl[pk] and (key, 1) not in done: side = 'SELL'; done.add((key, 1))
            else: continue
            out.append((s, i, side, r1(p['sf'] * rngw), r1(0.75 * rngw), p['hold']))
    return out


STRATS = {
    'S011': (g011, grid(N=[3, 5, 10])),
    'S012': (g012, grid(L=[32, 96], thr=[0.3, 0.4])),
    'S013': (g013, grid(N=[5, 10], thr=[0.5, 1.0])),
    'S014': (g014, grid(N=[5, 10, 20])),
    'S015': (g015, grid(span=[10, 20], thr=[0.1, 0.2])),
    'S016': (g016, grid(H=[4, 8], thr=[0.2, 0.4])),
    'S017': (g017, grid(R=[3, 4, 5])),
    'S018': (g018, grid(span=[10, 20], deep=[0.0, 0.5])),
    'S019': (g019, grid(g=[1.0, 1.3], b=[0.0, 0.1])),
    'S020': (g020, grid(sf=[0.3, 0.5], hold=[96, 192])),
}
