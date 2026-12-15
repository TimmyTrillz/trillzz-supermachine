"""Batch 1 strategies S001-S010. Every generator is causal: signal at completed bar i uses data with index <= i only
(daily aggregates use COMPLETED days only; today's partial day is used only up to bar i). Fill happens at bar i+1 open (engine).
Signals are only emitted for bars with open time >= 2023-01-01 (2022 = warm-up). Output tuple: (sym, i, side, stop_pips, target_pips, hold_bars).
Parameter grids are PRE-DECLARED here (before any result was seen) and every variant is logged to TRIAL_LEDGER.csv.
"""
import math, datetime as dt
from common import PIP, SYMS, FMT

START = dt.datetime(2023, 1, 1)


def prep(raw, cut=None):
    """Build per-symbol feature context. cut: keep only bars with open time <= cut (used by truncation/lookahead audit)."""
    ctx = {}
    for s in SYMS:
        r = raw[s]
        n = len(r['t'])
        if cut is not None:
            n = sum(1 for x in r['dt'] if x <= cut)
        d = {k: r[k][:n] for k in r}
        d['n'] = n
        d['rng'] = [(d['h'][i] - d['l'][i]) / PIP for i in range(n)]
        pre = [0.0]
        for x in d['rng']: pre.append(pre[-1] + x)
        d['atr96'] = [None if i < 95 else (pre[i + 1] - pre[i - 95]) / 96 for i in range(n)]
        d['date'] = [x.date() for x in d['dt']]
        d['slot'] = [x.hour * 4 + x.minute // 15 for x in d['dt']]
        d['last_of_day'] = [i == n - 1 or d['date'][i + 1] != d['date'][i] for i in range(n)]
        d['tindex'] = {t: i for i, t in enumerate(d['t'])}
        d['start'] = next((i for i in range(n) if d['dt'][i] >= START), n)
        # daily aggregation
        dayidx = []; dfirst = []; dlast = []
        for i in range(n):
            if i == 0 or d['date'][i] != d['date'][i - 1]:
                dfirst.append(i)
            dayidx.append(len(dfirst) - 1)
        dlast = [dfirst[k + 1] - 1 for k in range(len(dfirst) - 1)] + [n - 1]
        d['dayidx'] = dayidx; d['dfirst'] = dfirst; d['dlast'] = dlast
        d['dopen'] = [d['o'][a] for a in dfirst]
        d['dclose'] = [d['c'][b] for b in dlast]
        d['dhigh'] = [max(d['h'][a:b + 1]) for a, b in zip(dfirst, dlast)]
        d['dlow'] = [min(d['l'][a:b + 1]) for a, b in zip(dfirst, dlast)]
        d['drange'] = [(h - l) / PIP for h, l in zip(d['dhigh'], d['dlow'])]
        ctx[s] = d
    return ctx


def mean(x): return sum(x) / len(x)


def r1(x, lo=1.0): return round(max(x, lo), 1)


# ---------------- S001 time-series momentum ----------------
def g001(ctx, p):
    out = []
    for s in SYMS:
        d = ctx[s]
        for i in range(d['start'], d['n']):
            if d['slot'][i] != 0: continue
            k = d['dayidx'][i]
            if k - 1 - p['N'] < 0 or k < 10: continue
            ret = d['dclose'][k - 1] - d['dclose'][k - 1 - p['N']]
            if ret == 0: continue
            datr = mean(d['drange'][k - 10:k])
            out.append((s, i, 'BUY' if ret > 0 else 'SELL', r1(datr), r1(1.5 * datr), 92))
    return out


# ---------------- S002 z-score fade in low-activity hours ----------------
def g002(ctx, p):
    out = []; L = p['L']; K = p['k']
    for s in SYMS:
        d = ctx[s]; c = d['c']; n = d['n']
        ps = [0.0]; pq = [0.0]
        for x in c: ps.append(ps[-1] + x); pq.append(pq[-1] + x * x)
        busy = -1
        for i in range(max(d['start'], L), n):
            if d['slot'][i] >= 32 or i <= busy: continue  # broker 00:00-07:45 only
            m = (ps[i + 1] - ps[i + 1 - L]) / L
            var = (pq[i + 1] - pq[i + 1 - L]) / L - m * m
            if var <= 0: continue
            z = (c[i] - m) / math.sqrt(var)
            u = d['atr96'][i]
            if u is None or abs(z) < K: continue
            out.append((s, i, 'SELL' if z > 0 else 'BUY', r1(3 * u), r1(2 * u), 16)); busy = i + 16
    return out


# ---------------- S003 post-fix reversal of cross-pair USD move ----------------
def g003(ctx, p):
    out = []; W = p['W']; K = p['k']
    base = ctx['EURUSD']
    for i in range(base['start'], base['n']):
        if base['slot'][i] != 71 or base['dt'][i].weekday() > 4: continue
        t = base['t'][i]; rs = {}; ok = True
        for s in SYMS:
            d = ctx[s]; j = d['tindex'].get(t)
            if j is None or j < W or d['atr96'][j] is None: ok = False; break
            rs[s] = ((d['c'][j] - d['o'][j - W + 1]) / PIP / (d['atr96'][j] * math.sqrt(W)), j)
        if not ok: continue
        usd = -mean([v[0] for v in rs.values()])
        if abs(usd) < K: continue
        for s in SYMS:
            r, j = rs[s]; u = ctx[s]['atr96'][j]
            if usd > 0 and r < 0: out.append((s, j, 'BUY', r1(3 * u), r1(2 * u), 8))
            elif usd < 0 and r > 0: out.append((s, j, 'SELL', r1(3 * u), r1(2 * u), 8))
    return out


# ---------------- S004 range compression then breakout ----------------
def g004(ctx, p):
    out = []; W = p['W']; PCT = p['pct']; LB = 480
    for s in SYMS:
        d = ctx[s]; n = d['n']; h = d['h']; l = d['l']; c = d['c']
        bx = [None] * n
        for i in range(W, n):
            bx[i] = (max(h[i - W:i]) - min(l[i - W:i])) / PIP
        busy = -1
        for i in range(max(d['start'], W + LB), n):
            if i <= busy: continue
            bh = max(h[i - W:i]); bl = min(l[i - W:i])
            up = c[i] > bh and c[i - 1] <= bh; dn = c[i] < bl and c[i - 1] >= bl
            if not (up or dn): continue
            hist = [x for x in bx[i - LB:i] if x is not None]
            rank = sum(1 for x in hist if x < bx[i]) / len(hist)
            if rank > PCT: continue
            rg = bx[i]
            out.append((s, i, 'BUY' if up else 'SELL', r1(rg, 3), r1(1.5 * rg, 4.5), 24)); busy = i + 24
    return out


# ---------------- S005 Asian range breakout at London open ----------------
def g005(ctx, p):
    out = []
    for s in SYMS:
        d = ctx[s]; done = set()
        for i in range(d['start'], d['n']):
            sl = d['slot'][i]
            if not (36 <= sl <= 47): continue
            k = d['dayidx'][i]
            if k in done: continue
            a = d['dfirst'][k]
            idx = [j for j in range(a, i + 1) if d['slot'][j] < 32]
            if len(idx) < 28: continue
            ah = max(d['h'][j] for j in idx); al = min(d['l'][j] for j in idx)
            R = (ah - al) / PIP
            if R < 6: continue
            buf = p['b'] * R * PIP
            if d['c'][i] > ah + buf: side = 'BUY'
            elif d['c'][i] < al - buf: side = 'SELL'
            else: continue
            done.add(k)
            out.append((s, i, side, r1(0.75 * R, 8), r1(p['tm'] * R, 10), 32))
    return out


# ---------------- S006 AUD/NZD lead-lag catch-up ----------------
def g006(ctx, p):
    out = []; L = p['L']; K = p['k']
    A = ctx['AUDUSD']; N = ctx['NZDUSD']; busy = {'AUDUSD': -1, 'NZDUSD': -1}
    for i in range(A['start'], A['n']):
        j = N['tindex'].get(A['t'][i])
        if j is None or i < L or j < L or A['atr96'][i] is None or N['atr96'][j] is None: continue
        a = (A['c'][i] - A['c'][i - L]) / PIP / (A['atr96'][i] * math.sqrt(L))
        z = (N['c'][j] - N['c'][j - L]) / PIP / (N['atr96'][j] * math.sqrt(L))
        for lead, lag, sym, idx, dd in ((a, z, 'NZDUSD', j, N), (z, a, 'AUDUSD', i, A)):
            if idx <= busy[sym]: continue
            gap = lead - lag; u = dd['atr96'][idx]
            if lead > 0 and gap >= K: side = 'BUY'
            elif lead < 0 and gap <= -K: side = 'SELL'
            else: continue
            out.append((sym, idx, side, r1(2.5 * u), r1(2 * u), 8)); busy[sym] = idx + 8
    return out


# ---------------- S007 wide-range shock bar (continuation vs fade logged as variants) ----------------
def g007(ctx, p):
    out = []; M = p['m']
    for s in SYMS:
        d = ctx[s]; busy = -1
        for i in range(max(d['start'], 100), d['n']):
            if i <= busy: continue
            ap = d['atr96'][i - 1]; rg = d['rng'][i]
            if ap is None or rg < M * ap or rg == 0: continue
            cl = (d['c'][i] - d['l'][i]) / (d['h'][i] - d['l'][i])
            if d['c'][i] > d['o'][i] and cl >= 0.75: dirn = 'BUY'
            elif d['c'][i] < d['o'][i] and cl <= 0.25: dirn = 'SELL'
            else: continue
            if p['mode'] == 'fade': dirn = 'SELL' if dirn == 'BUY' else 'BUY'
            q = r1(0.75 * rg, 5)
            out.append((s, i, dirn, q, q, 8)); busy = i + 8
    return out


# ---------------- S008 same-time-of-day persistence ----------------
def g008(ctx, p):
    out = []; D = p['D']; T = p['thr']
    for s in SYMS:
        d = ctx[s]; n = d['n']
        ret = [(d['c'][i] - d['o'][i]) / PIP for i in range(n)]
        slots = {}; pos = [0] * n
        for i in range(n):
            lst = slots.setdefault(d['slot'][i], []); pos[i] = len(lst); lst.append(i)
        busy = -1
        for i in range(d['start'], n - 1):
            f = i + 1
            if i <= busy: continue
            lst = slots[d['slot'][f]]; ps = pos[f]
            if ps < D: continue
            xs = [ret[j] for j in lst[ps - D:ps]]
            m = mean(xs); sd = math.sqrt(sum((x - m) ** 2 for x in xs) / (D - 1))
            if sd == 0: continue
            if abs(m / (sd / math.sqrt(D))) < T: continue
            u = d['atr96'][i]
            if u is None: continue
            out.append((s, i, 'BUY' if m > 0 else 'SELL', r1(3 * u), r1(3 * u), 1)); busy = i + 1
    return out


# ---------------- S009 average-daily-range exhaustion fade ----------------
def g009(ctx, p):
    out = []
    for s in SYMS:
        d = ctx[s]; done = set()
        for i in range(d['start'], d['n']):
            if not (60 <= d['slot'][i] <= 84): continue
            k = d['dayidx'][i]
            if k < 20 or k in done: continue
            adr = mean(d['drange'][k - 20:k])
            mv = (d['c'][i] - d['dopen'][k]) / PIP
            if abs(mv) < p['m'] * adr: continue
            done.add(k)
            out.append((s, i, 'SELL' if mv > 0 else 'BUY', r1(p['sm'] * adr), r1(0.4 * adr), 24))
    return out


# ---------------- S010 Monday weekend-gap fade ----------------
def g010(ctx, p):
    out = []
    for s in SYMS:
        d = ctx[s]
        for i in range(max(d['start'], 1), d['n']):
            if d['slot'][i] != 0 or d['dt'][i].weekday() != 0: continue
            if d['dt'][i] - d['dt'][i - 1] < dt.timedelta(hours=24): continue
            gap = (d['c'][i] - d['c'][i - 1]) / PIP
            if abs(gap) < p['g']: continue
            a = abs(gap)
            out.append((s, i, 'SELL' if gap > 0 else 'BUY', r1(1.5 * a, 8), r1(p['tf'] * a, 4), 32))
    return out


def grid(**kw):
    import itertools
    keys = list(kw); return [dict(zip(keys, v)) for v in itertools.product(*kw.values())]


STRATS = {
    'S001': (g001, grid(N=[3, 5, 10, 20])),
    'S002': (g002, grid(L=[16, 32], k=[2.0, 2.5, 3.0])),
    'S003': (g003, grid(W=[4, 8], k=[0.5, 1.0, 1.5])),
    'S004': (g004, grid(W=[12, 24], pct=[0.10, 0.20])),
    'S005': (g005, grid(b=[0.0, 0.25], tm=[1.0, 1.5])),
    'S006': (g006, grid(L=[2, 4], k=[1.0, 1.5, 2.0])),
    'S007': (g007, grid(m=[3.0, 4.0, 5.0], mode=['cont', 'fade'])),
    'S008': (g008, grid(D=[20, 40], thr=[2.5, 3.0])),
    'S009': (g009, grid(m=[0.8, 1.0, 1.2], sm=[0.5, 0.75])),
    'S010': (g010, grid(g=[3, 5, 8], tf=[1.0, 0.5])),
}
