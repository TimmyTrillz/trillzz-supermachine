"""INDEPENDENT re-implementation of the M59 primary computation: own CSV parsing, integer price points, HARD-CODED DST tables (no shared code with m59_lib).
Must reproduce pair-day counts and gross / net(C14) / stress means exactly. Writes outputs/m59_verify.json"""
import csv, os, json, datetime as dt
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
# US/EU mismatch spans (server dates) where 17:00 New York = 23:00 server instead of 00:00
MISMATCH = [(dt.date(2015, 3, 8), dt.date(2015, 3, 28)), (dt.date(2015, 10, 25), dt.date(2015, 10, 31)), (dt.date(2016, 3, 13), dt.date(2016, 3, 26)),
            (dt.date(2016, 10, 30), dt.date(2016, 11, 5)), (dt.date(2017, 3, 12), dt.date(2017, 3, 25)), (dt.date(2017, 10, 29), dt.date(2017, 11, 4))]
SPR = {'EURUSD': 8, 'GBPUSD': 11}   # tenths of a pip
def rows(p):
    out = {}
    for y in (2015, 2016, 2017):
        with open(os.path.join(ROOT, 'm59_data', f'{p}_M15_{y}.csv')) as f:
            next(f)
            for line in f:
                a = line.rstrip('\n').split(',')
                t = dt.datetime(int(a[0][0:4]), int(a[0][5:7]), int(a[0][8:10]), int(a[0][11:13]), int(a[0][14:16]))
                out[t] = (round(float(a[1]) * 100000), round(float(a[4]) * 100000))   # open, close in points
    return out
def legv(b, ts, pos, d, eh, em, xh, xm, buy, pair):
    e = dt.datetime(d.year, d.month, d.day, eh, em); x = dt.datetime(d.year, d.month, d.day, xh, xm)
    if e not in b: return None
    i = pos[e]
    if x in b: j = pos[x]; px = b[x][1]; xt = x
    else:
        j = i
        while j < len(ts) and ts[j] <= x: j += 1
        if j == len(ts): return None
        px = b[ts[j]][0]; xt = ts[j]
    for k in range(i + 1, j + 1):
        if (ts[k] - ts[k - 1]).total_seconds() > 3600: return None
    g = (px - b[e][0]) if buy else (b[e][0] - px)      # points
    pay = e if buy else xt
    sp = SPR[pair] * (2 if pay.hour in (23, 0) else 1)    # tenths of pip
    return g / 10.0, sp / 10.0
res = {}; allv = []
for pair in ('EURUSD', 'GBPUSD'):
    b = rows(pair); ts = sorted(b); pos = {t: i for i, t in enumerate(ts)}
    days = sorted({t.date() for t in ts if t.weekday() < 5})
    for d in days:
        e = legv(b, ts, pos, d, 9, 0, 15, 0, False, pair)
        if e is None: continue
        mm = any(a <= d <= z for a, z in MISMATCH)
        l = legv(b, ts, pos, d, 18, 0, 22 if mm else 23, 45, True, pair)
        if l is None: continue
        gross = e[0] + l[0]
        c14 = gross - (e[1] + 0.2 + 1.4) - (l[1] + 0.2 + 1.4)
        st = gross - (1.5 * e[1] + 0.6 + 1.4) - (1.5 * l[1] + 0.6 + 1.4)
        allv.append((pair, d.year, gross, c14, st))
m = lambda xs: sum(xs) / len(xs)
res['n'] = len(allv); res['n_by_year'] = {y: sum(1 for v in allv if v[1] == y) for y in (2015, 2016, 2017)}
res['gross_mean'] = m([v[2] for v in allv]); res['c14_mean'] = m([v[3] for v in allv]); res['stress_mean'] = m([v[4] for v in allv])
res['c14_by_year'] = {y: m([v[3] for v in allv if v[1] == y]) for y in (2015, 2016, 2017)}
main = json.load(open(os.path.join(ROOT, 'm59_results.json')))['results']
res['main'] = {'n': main['primary_C14']['n'], 'gross_mean': main['gross']['mean'], 'c14_mean': main['primary_C14']['mean'], 'stress_mean': main['stress']['mean'],
               'c14_by_year': {y: main[f'C14_{y}']['mean'] for y in (2015, 2016, 2017)}}
res['all_match'] = (res['n'] == res['main']['n'] and abs(res['gross_mean'] - res['main']['gross_mean']) < 1e-6 and abs(res['c14_mean'] - res['main']['c14_mean']) < 1e-6
                    and abs(res['stress_mean'] - res['main']['stress_mean']) < 1e-6 and all(abs(res['c14_by_year'][y] - res['main']['c14_by_year'][y]) < 1e-6 for y in (2015, 2016, 2017)))
json.dump(res, open(os.path.join(ROOT, 'm59_verify.json'), 'w'), indent=1, default=str); print(json.dumps(res, indent=1, default=str))
