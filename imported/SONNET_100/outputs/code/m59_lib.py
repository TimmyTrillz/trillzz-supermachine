"""M59 frozen test - library (time zones, data, legs). Implements outputs/M59_FROZEN_SPEC.md exactly; see that file for the definitions."""
import os, csv, math, random, hashlib, datetime as dt

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
DATA = os.path.join(ROOT, 'm59_data')
PIP = 0.0001
SPREAD = {'EURUSD': 0.8, 'GBPUSD': 1.1, 'AUDUSD': 1.1, 'NZDUSD': 1.6}
COMM = {'C14': 1.4, 'C07': 0.7, 'GROSS': 0.0}   # pips per 0.01-lot round trip on USD-quote pairs ($0.10/pip)
H = dt.timedelta(hours=1); M15 = dt.timedelta(minutes=15)

def last_sunday(y, m):
    d = dt.date(y, m + 1, 1) - dt.timedelta(days=1) if m < 12 else dt.date(y, 12, 31)
    while d.weekday() != 6: d -= dt.timedelta(days=1)
    return d
def nth_sunday(y, m, n):
    d = dt.date(y, m, 1)
    while d.weekday() != 6: d += dt.timedelta(days=1)
    return d + dt.timedelta(days=7 * (n - 1))
def eu_summer(u):   # u: naive UTC datetime; EU summer time 01:00 UTC last Sun Mar -> 01:00 UTC last Sun Oct
    a = dt.datetime.combine(last_sunday(u.year, 3), dt.time(1)); b = dt.datetime.combine(last_sunday(u.year, 10), dt.time(1))
    return a <= u < b
def us_summer(u):   # US DST 2:00 local: 07:00 UTC 2nd Sun Mar -> 06:00 UTC 1st Sun Nov
    a = dt.datetime.combine(nth_sunday(u.year, 3, 2), dt.time(7)); b = dt.datetime.combine(nth_sunday(u.year, 11, 1), dt.time(6))
    return a <= u < b
def server_to_utc(s):
    u3 = s - 3 * H
    return u3 if eu_summer(u3) else s - 2 * H
def utc_to_server(u): return u + (3 if eu_summer(u) else 2) * H
def utc_to_ny(u): return u - (4 if us_summer(u) else 5) * H
def ny_to_utc(n):
    for off in (4, 5):
        u = n + off * H
        if (us_summer(u) and off == 4) or (not us_summer(u) and off == 5): return u
    return n + 5 * H
def leg_l_exit_bar(d):
    """server open time of the last bar ending at 17:00 New York on ET date d"""
    close_srv = utc_to_server(ny_to_utc(dt.datetime.combine(d, dt.time(17))))
    return close_srv - M15

def load(pair, years=(2015, 2016, 2017)):
    bars = {}
    for y in years:
        for r in csv.DictReader(open(os.path.join(DATA, f'{pair}_M15_{y}.csv'))):
            t = dt.datetime.strptime(r['server_time'], '%Y.%m.%d %H:%M')
            bars[t] = (float(r['open']), float(r['high']), float(r['low']), float(r['close']))
    times = sorted(bars); return bars, times, {t: i for i, t in enumerate(times)}

def spread_at(pair, t, mult=1.0):
    s = SPREAD[pair] * mult
    return s * 2 if t.hour in (23, 0) else s

def leg(data, pair, entry_t, exit_bar_t, side):
    """returns dict or (None, reason). Fail-closed rules of spec section 3."""
    bars, times, ix = data
    if entry_t not in bars: return None, 'entry_missing'
    i0 = ix[entry_t]
    if exit_bar_t in bars:
        i1 = ix[exit_bar_t]; px_exit = bars[exit_bar_t][3]; exit_t = exit_bar_t; late = False
    else:
        j = next((k for k in range(i0, len(times)) if times[k] > exit_bar_t), None)
        if j is None: return None, 'no_exit_bar'
        i1 = j; px_exit = bars[times[j]][0]; exit_t = times[j]; late = True   # first observable price after the deadline
    for k in range(i0 + 1, i1 + 1):
        if times[k] - times[k - 1] > H: return None, 'window_gap'
    px_in = bars[entry_t][0]
    gross = (px_exit - px_in) / PIP if side == 'BUY' else (px_in - px_exit) / PIP
    pay_t = entry_t if side == 'BUY' else exit_t
    return {'pair': pair, 'side': side, 'entry_t': entry_t, 'exit_t': exit_t, 'exit_late': late, 'px_in': px_in, 'px_out': px_exit, 'gross': gross,
            'spread_base': spread_at(pair, pay_t), 'spread_stress': spread_at(pair, pay_t, 1.5)}, None

def leg_costs(lg, scen):
    if scen == 'STRESS': return lg['spread_stress'] + 0.6 + COMM['C14']
    if scen == 'GROSS': return 0.0
    return lg['spread_base'] + 0.2 + COMM[scen]

def pair_days(data, pair, legs=('E', 'L')):
    out = []; drops = {}
    bars, times, ix = data
    dates = sorted({t.date() for t in times if t.weekday() < 5 and dt.date(2015, 1, 1) <= t.date() <= dt.date(2017, 12, 31)})
    for d in dates:
        res = {}; bad = None
        if 'E' in legs:
            lg, why = leg(data, pair, dt.datetime.combine(d, dt.time(9)), dt.datetime.combine(d, dt.time(15)), 'SELL')
            if lg is None: bad = 'E_' + why
            else: res['E'] = lg
        if 'L' in legs and bad is None:
            lg, why = leg(data, pair, dt.datetime.combine(d, dt.time(18)), leg_l_exit_bar(d), 'BUY')
            if lg is None: bad = 'L_' + why
            else: res['L'] = lg
        if bad: drops[bad] = drops.get(bad, 0) + 1; continue
        out.append({'pair': pair, 'date': d, 'legs': res})
    return out, drops

def pd_value(p, scen, which=('E', 'L')):
    return sum(p['legs'][k]['gross'] - leg_costs(p['legs'][k], scen) for k in which if k in p['legs'])

def week(d): return d.toordinal() // 7

# ---------------------------------------------------------------- statistics
def block_ci(vals_weeks, B=4000, seed=20261126, levels=(0.95, 0.995)):
    cl = {}
    for v, w in vals_weeks:
        c = cl.setdefault(w, [0.0, 0]); c[0] += v; c[1] += 1
    arr = list(cl.values()); G = len(arr); rnd = random.Random(seed); ms = []
    for _ in range(B):
        s = n = 0.0
        for _j in range(G):
            a = arr[rnd.randrange(G)]; s += a[0]; n += a[1]
        ms.append(s / n)
    ms.sort(); out = {}
    for lv in levels:
        lo = (1 - lv) / 2; out[lv] = (ms[int(lo * B)], ms[min(B - 1, int((1 - lo) * B))])
    return out

def cluster_se(vals_weeks):
    n = len(vals_weeks); m = sum(v for v, _ in vals_weeks) / n; cl = {}
    for v, w in vals_weeks: cl[w] = cl.get(w, 0.0) + (v - m)
    G = len(cl); return math.sqrt(sum(x * x for x in cl.values())) / n * math.sqrt(G / (G - 1)), G

def zq(p):   # inverse normal (Acklam)
    a = [-3.969683028665376e+01, 2.209460984245205e+02, -2.759285104469687e+02, 1.383577518672690e+02, -3.066479806614716e+01, 2.506628277459239e+00]
    b = [-5.447609879822406e+01, 1.615858368580409e+02, -1.556989798598866e+02, 6.680131188771972e+01, -1.328068155288572e+01]
    c = [-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e+00, -2.549671010224810e+00, 4.374664141464968e+00, 2.938163982698783e+00]
    d = [7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e+00, 3.754408661907416e+00]
    if p < 0.02425:
        q = math.sqrt(-2 * math.log(p)); return (((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5]) / ((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1)
    if p > 1 - 0.02425: return -zq(1 - p)
    q = p - 0.5; r = q * q
    return (((((a[0]*r+a[1])*r+a[2])*r+a[3])*r+a[4])*r+a[5])*q / (((((b[0]*r+b[1])*r+b[2])*r+b[3])*r+b[4])*r+1)
def tq(p, nu):
    z = zq(p)
    return z + (z**3 + z) / (4 * nu) + (5*z**5 + 16*z**3 + 3*z) / (96 * nu**2) + (3*z**7 + 19*z**5 + 17*z**3 - 15*z) / (384 * nu**3)

def calibrated_mde(vals_weeks, alpha=0.005, power=0.80, R=4000, seed=777):
    """simulation-calibrated MDE on the DEMEANED series (does not use the mean): same method as code/m03_power.py"""
    n = len(vals_weeks); m = sum(v for v, _ in vals_weeks) / n; cl = {}
    for v, w in vals_weeks:
        c = cl.setdefault(w, [0.0, 0]); c[0] += v - m; c[1] += 1
    arr = list(cl.values()); G = len(arr); rnd = random.Random(seed); rs = []
    for _ in range(R):
        N = S = A = Bs = C = 0.0
        for _j in range(G):
            s_, n_ = arr[rnd.randrange(G)]; N += n_; S += s_; A += s_ * s_; Bs += s_ * n_; C += n_ * n_
        rs.append((N, S, A, Bs, C))
    crit = tq(1 - alpha / 2, G - 1); adj = math.sqrt(G / (G - 1))
    def det(delta):
        hit = 0
        for (N, S, A, Bs, C) in rs:
            mm = (S + delta * N) / N; ss = A + 2 * (delta - mm) * Bs + (delta - mm) ** 2 * C
            se = math.sqrt(max(ss, 0)) / N * adj
            if se > 0 and mm / se > crit: hit += 1
        return hit / R
    lo, hi = 0.0, 1.0
    while det(hi) < power: hi *= 1.5
    for _ in range(25):
        mid = (lo + hi) / 2
        if det(mid) < power: lo = mid
        else: hi = mid
    return (lo + hi) / 2, G
