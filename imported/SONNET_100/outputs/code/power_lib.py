"""Power-screen library (stdlib only). Dependence-aware (cluster-robust) standard errors, MDE, planted-effect simulation.
Uses ONLY 2023-01-01..2024-12-31 development observations (2022 only as warm-up for features). No holdout data exists in this workspace."""
import math, random, statistics, datetime as dt
from statistics import NormalDist
import engine
from engine import SPREAD, SCEN, spread_pips
from common import PIP, SYMS

ND = NormalDist()
T0 = dt.datetime(2023, 1, 1)
def z(p): return ND.inv_cdf(p)

def cost_event(sym, t_f, t_x, scen, side='mean'):
    """BUY pays the spread at the entry-bar time, SELL at the exit-bar time (engine mechanics); side='mean' averages both. pips"""
    sm, slip, comm = SCEN[scen]
    b = spread_pips(sym, t_f, sm); s = spread_pips(sym, t_x, sm)
    sp = b if side == 'BUY' else s if side == 'SELL' else 0.5 * (b + s)
    return sp + 2 * slip + comm / 0.10

def cluster_id(d, kind):
    return d.toordinal() // 7 if kind == 'week' else d.year * 12 + d.month

def build_daily(ctx, start_slot, nbars, pairs, kind='week', weekdays=(0, 1, 2, 3, 4), month_end=False, side='mean'):
    """one event per eligible day per pair: enter at open of bar at start_slot, exit at close of bar start+nbars-1 (pips, price change)"""
    ev = []
    for s in pairs:
        d = ctx[s]; n = d['n']
        lastday = {}
        if month_end:
            for i in range(d['start'], n):
                key = (d['date'][i].year, d['date'][i].month); lastday[key] = max(lastday.get(key, d['date'][i]), d['date'][i])
        for i in range(d['start'], n - nbars):
            if d['slot'][i] != start_slot or d['dt'][i].weekday() not in weekdays: continue
            if month_end and d['date'][i] != lastday[(d['date'][i].year, d['date'][i].month)]: continue
            x = i + nbars - 1
            if d['dt'][x] - d['dt'][i] != dt.timedelta(minutes=15 * (nbars - 1)): continue
            y = (d['c'][x] - d['o'][i]) / PIP
            ev.append({'sym': s, 'cl': cluster_id(d['date'][i], kind), 'year': d['dt'][i].year, 'y': y,
                       'cb': cost_event(s, d['dt'][i], d['dt'][x], 'base', side), 'cs': cost_event(s, d['dt'][i], d['dt'][x], 's15', side)})
    return ev

def build_random(ctx, per_year_per_pair, nbars, pairs, hours=None, seed=1, kind='week'):
    """random non-overlapping starts (event-style hypotheses with a stated frequency)"""
    rnd = random.Random(seed); ev = []
    for s in pairs:
        d = ctx[s]; n = d['n']
        for yr in (2023, 2024):
            idx = [i for i in range(d['start'], n - nbars) if d['dt'][i].year == yr and (hours is None or d['dt'][i].hour in hours)
                   and d['dt'][i + nbars - 1] - d['dt'][i] == dt.timedelta(minutes=15 * (nbars - 1))]
            rnd.shuffle(idx); taken = []; used = set()
            for i in idx:
                if len(taken) >= per_year_per_pair: break
                if any((i + k) in used for k in range(-nbars, nbars + 1)): continue
                taken.append(i); used.add(i)
            for i in taken:
                x = i + nbars - 1; y = (d['c'][x] - d['o'][i]) / PIP
                ev.append({'sym': s, 'cl': cluster_id(d['date'][i], kind), 'year': yr, 'y': y,
                           'cb': cost_event(s, d['dt'][i], d['dt'][x], 'base'), 'cs': cost_event(s, d['dt'][i], d['dt'][x], 's15')})
    return ev

def build_hourly_all(ctx, nbars, pairs):
    ev = []
    for s in pairs:
        d = ctx[s]; n = d['n']
        for i in range(d['start'], n - nbars):
            if d['dt'][i].minute != 0: continue
            x = i + nbars - 1
            if d['dt'][x] - d['dt'][i] != dt.timedelta(minutes=15 * (nbars - 1)): continue
            ev.append({'sym': s, 'cl': cluster_id(d['date'][i], 'week'), 'year': d['dt'][i].year, 'y': (d['c'][x] - d['o'][i]) / PIP,
                       'cb': cost_event(s, d['dt'][i], d['dt'][x], 'base'), 'cs': cost_event(s, d['dt'][i], d['dt'][x], 's15')})
    return ev

def build_round_numbers(ctx, nbars, pairs, level_pips=50, touch=1.0):
    """events: first bar that trades within +-touch pip of a level (multiples of level_pips) after >=nbars since the previous event on that pair"""
    ev = []
    for s in pairs:
        d = ctx[s]; n = d['n']; last = -10 ** 9
        for i in range(max(d['start'], 1), n - nbars - 1):
            if i - last < nbars: continue
            hi = d['h'][i] / PIP; lo = d['l'][i] / PIP
            k = math.floor(lo / level_pips) + 1
            lvl = k * level_pips
            if lvl > hi + touch:
                lvl2 = (k - 1) * level_pips
                if lo - touch > lvl2: continue
                lvl = lvl2
            if not (lo - touch <= lvl <= hi + touch): continue
            f = i + 1; x = f + nbars - 1
            if x >= n or d['dt'][f] - d['dt'][i] != engine.MIN15 or d['dt'][x] - d['dt'][f] != dt.timedelta(minutes=15 * (nbars - 1)): continue
            last = i
            ev.append({'sym': s, 'cl': cluster_id(d['date'][i], 'week'), 'year': d['dt'][i].year, 'y': (d['c'][x] - d['o'][f]) / PIP,
                       'cb': cost_event(s, d['dt'][f], d['dt'][x], 'base'), 'cs': cost_event(s, d['dt'][f], d['dt'][x], 's15')})
    return ev

def build_rv(ctx, per_year, nbars, seed=3):
    """EURUSD-GBPUSD relative value: outcome = change in (GBPUSD - EURUSD) pips over nbars; cost = both legs"""
    rnd = random.Random(seed); a = ctx['EURUSD']; b = ctx['GBPUSD']; ev = []
    common = [i for i in range(a['start'], a['n'] - nbars) if b['tindex'].get(a['t'][i]) is not None]
    for yr in (2023, 2024):
        idx = [i for i in common if a['dt'][i].year == yr]; rnd.shuffle(idx); used = set(); taken = []
        for i in idx:
            if len(taken) >= per_year: break
            if any((i + k) in used for k in range(-nbars, nbars + 1)): continue
            j = b['tindex'][a['t'][i]]; x = i + nbars - 1
            if x >= a['n'] or j + nbars - 1 >= b['n'] or a['dt'][x] - a['dt'][i] != dt.timedelta(minutes=15 * (nbars - 1)) or b['t'][j + nbars - 1] != a['t'][x]: continue
            taken.append((i, j)); used.add(i)
        for (i, j) in taken:
            x = i + nbars - 1; jx = j + nbars - 1
            y = ((b['c'][jx] - b['o'][j]) - (a['c'][x] - a['o'][i])) / PIP
            cb = cost_event('EURUSD', a['dt'][i], a['dt'][x], 'base') + cost_event('GBPUSD', a['dt'][i], a['dt'][x], 'base')
            cs = cost_event('EURUSD', a['dt'][i], a['dt'][x], 's15') + cost_event('GBPUSD', a['dt'][i], a['dt'][x], 's15')
            ev.append({'sym': 'RV', 'cl': cluster_id(a['date'][i], 'week'), 'year': yr, 'y': y, 'cb': cb, 'cs': cs})
    return ev

def build_monthly_horizon(ctx, pairs, days=20):
    """non-overlapping ~20-trading-day price changes (monthly TSMOM horizon); cluster = month"""
    ev = []
    for s in pairs:
        d = ctx[s]; ks = [k for k in range(len(d['dfirst'])) if d['dt'][d['dfirst'][k]] >= T0]
        k = ks[0]
        while k + days < len(d['dfirst']):
            a = d['dfirst'][k]; b = d['dlast'][k + days - 1]
            y = (d['c'][b] - d['o'][a]) / PIP
            ev.append({'sym': s, 'cl': cluster_id(d['date'][a], 'month'), 'year': d['dt'][a].year, 'y': y,
                       'cb': cost_event(s, d['dt'][a], d['dt'][b], 'base'), 'cs': cost_event(s, d['dt'][a], d['dt'][b], 's15')})
            k += days
    return ev

# ------------------------------------------------------------ statistics
def summarize_events(ev):
    n = len(ev); ys = [e['y'] for e in ev]; m = sum(ys) / n
    sd = math.sqrt(sum((v - m) ** 2 for v in ys) / (n - 1))
    cl = {}
    for e in ev:
        b = cl.setdefault(e['cl'], [0.0, 0]); b[0] += e['y'] - m; b[1] += 1   # demeaned: SE under the null, not inflated by any effect
    G = len(cl)
    se_cr = math.sqrt(sum(b[0] ** 2 for b in cl.values())) / n * math.sqrt(G / (G - 1)) if G > 1 else float('nan')
    se_iid = sd / math.sqrt(n)
    deff = (se_cr / se_iid) ** 2
    return {'n': n, 'n_2023': sum(1 for e in ev if e['year'] == 2023), 'n_2024': sum(1 for e in ev if e['year'] == 2024), 'sd': sd, 'se_iid': se_iid, 'se_cr': se_cr,
            'clusters': G, 'deff': deff, 'n_eff': n / deff, 'mean_cost_base': sum(e['cb'] for e in ev) / n, 'mean_cost_stress': sum(e['cs'] for e in ev) / n,
            'cluster_sums': [(b[0], b[1]) for b in cl.values()], 'mean_y': m}

def mde(se, alpha, power): return (z(1 - alpha / 2) + z(power)) * se

def planted(sumry, delta, cost, alpha, R, seed):
    """simulate: resample clusters with replacement from the demeaned real series, add delta to every event, apply the cluster-robust t test.
    Returns (rate of gross detection: |t|>z(1-alpha/2) and mean>0 ; rate of net-profit detection: (mean-cost)/se > z(1-alpha) )"""
    rnd = random.Random(seed); cs = sumry['cluster_sums']; G = len(cs); zg = z(1 - alpha / 2); zn = z(1 - alpha); dg = dn = 0
    for _ in range(R):
        smp = [cs[rnd.randrange(G)] for _ in range(G)]
        N = sum(b[1] for b in smp)
        tot = sum(b[0] + delta * b[1] for b in smp); m = tot / N
        ss = sum(((b[0] + delta * b[1]) - m * b[1]) ** 2 for b in smp)
        se = math.sqrt(ss) / N * math.sqrt(G / (G - 1))
        if se <= 0: continue
        if m / se > zg: dg += 1
        if (m - cost) / se > zn: dn += 1
    return dg / R, dn / R
