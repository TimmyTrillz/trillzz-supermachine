"""Event studies / diagnostics for pre-registered S040, S041, S042 (PRE_REGISTERED_HYPOTHESES.csv; hash asserted). No backtests here.
Run from workspace root. 2023-2024 only."""
import os, sys, math, json, random, hashlib
from datetime import date, datetime, timedelta
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from engine import SYMS, load, PIP, BASE_SPREAD, ROOT, COMMISSION, PIP_USD
OUT = os.path.join(ROOT, "outputs")
H = open(os.path.join(OUT, "PRE_REGISTERED_HYPOTHESES.sha256")).read().split()[0]
assert hashlib.sha256(open(os.path.join(OUT, "PRE_REGISTERED_HYPOTHESES.csv"), "rb").read()).hexdigest() == H, "register modified"
rng = random.Random(20261119); NB = 5000
COST = {s: BASE_SPREAD[s] + COMMISSION / PIP_USD for s in SYMS}

def nth_sunday(y, m, n):
    d = date(y, m, 1)
    while d.weekday() != 6: d += timedelta(days=1)
    return d + timedelta(days=7 * (n - 1))
def last_sunday(y, m):
    d = date(y, m + 1, 1) - timedelta(days=1) if m < 12 else date(y, 12, 31)
    while d.weekday() != 6: d -= timedelta(days=1)
    return d
def us_dst(d): return nth_sunday(d.year, 3, 2) <= d < nth_sunday(d.year, 11, 1)
def uk_dst(d): return last_sunday(d.year, 3) <= d < last_sunday(d.year, 10)
def parse(s): return datetime.strptime(s, "%Y.%m.%d").date()
def london_to_broker_hour(d, london_hour): return london_hour - (1 if uk_dst(d) else 0) + (3 if us_dst(d) else 2)
def mean(x): return sum(x) / len(x) if x else float("nan")
def sd(x): m = mean(x); return math.sqrt(sum((v - m) ** 2 for v in x) / (len(x) - 1)) if len(x) > 1 else float("nan")
def t_(x): return mean(x) / (sd(x) / math.sqrt(len(x))) if len(x) > 2 and sd(x) > 0 else float("nan")
def boot(series, L=10, nb=NB):
    n = len(series); out = []
    for _ in range(nb):
        s = []
        while len(s) < n:
            k = rng.randrange(n - L + 1); s.extend(series[k:k + L])
        out.append(mean(s[:n]))
    out.sort(); return out
def ci(d, lvl): a = (1 - lvl) / 2; return round(d[int(a * len(d))], 3), round(d[int((1 - a) * len(d)) - 1], 3)
def summ(series, years):
    d = boot(series); lo95, hi95 = ci(d, .95); lo975, hi975 = ci(d, .975)
    return dict(n=len(series), mean=round(mean(series), 3), sd=round(sd(series), 3), t_naive=round(t_(series), 2), effect_size=round(mean(series) / sd(series), 3), share_pos=round(sum(1 for v in series if v > 0) / len(series), 3),
                ci95=[lo95, hi95], ci975=[lo975, hi975],
                y2023=dict(n=len([1 for y in years if y == "2023"]), mean=round(mean([v for v, y in zip(series, years) if y == "2023"]), 3), t=round(t_([v for v, y in zip(series, years) if y == "2023"]), 2)),
                y2024=dict(n=len([1 for y in years if y == "2024"]), mean=round(mean([v for v, y in zip(series, years) if y == "2024"]), 3), t=round(t_([v for v, y in zip(series, years) if y == "2024"]), 2)))
b0 = load("EURUSD")
DAYS = sorted({d for d in b0.date if "2023.01.01" <= d <= "2024.12.31" and parse(d).weekday() < 5})
RES = {}

# ============ S040 ============
S040 = {}
for sym in SYMS:
    b = load(sym); ser = []; yrs = []; dates = []
    for d in DAYS:
        h0 = london_to_broker_hour(parse(d), 16)
        i0, i1 = b.idx.get(d + " %02d:00:00" % h0), b.idx.get(d + " 23:00:00")
        if i0 is None or i1 is None: continue
        ser.append((b.o[i1] - b.o[i0]) / PIP); yrs.append(d[:4]); dates.append(d)
    r = summ(ser, yrs); r["break_even_pips"] = round(COST[sym], 2); r["primary"] = sym in ("EURUSD", "GBPUSD")
    r["support"] = dict(criteria=["2023>0", "2024>0", "95%CI_lower>0", "mean>=break_even"], passed=[r["y2023"]["mean"] > 0, r["y2024"]["mean"] > 0, r["ci95"][0] > 0, r["mean"] >= COST[sym]]) if r["primary"] else None
    if r["support"]: r["support"]["SUPPORTED"] = all(r["support"]["passed"])
    S040[sym] = r
RES["S040"] = S040

# ============ S041 ============
S041 = {"pairs": {}}; daily = {}
for sym in SYMS:
    b = load(sym); ser = []; yrs = []
    for d in DAYS:
        h0 = london_to_broker_hour(parse(d), 7)
        i0, i1, j0, j1 = b.idx.get(d + " %02d:00:00" % h0), b.idx.get(d + " %02d:30:00" % h0), b.idx.get(d + " 22:30:00"), b.idx.get(d + " 23:00:00")
        if None in (i0, i1, j0, j1): continue
        r1 = (b.o[i1] - b.o[i0]) / PIP
        if abs(r1) < 0.5: continue
        x = (1 if r1 > 0 else -1) * (b.o[j1] - b.o[j0]) / PIP
        ser.append(x); yrs.append(d[:4]); daily.setdefault(d, []).append(x)
    S041["pairs"][sym] = summ(ser, yrs)
dd = sorted(daily); dser = [mean(daily[d]) for d in dd]; dyr = [d[:4] for d in dd]
pool = summ(dser, dyr); pool["break_even_pips"] = round(mean([COST[s] for s in SYMS]), 2)
pool["support"] = dict(criteria=["2023>0", "2024>0", "95%CI_lower>0", "mean>=avg_break_even"], passed=[pool["y2023"]["mean"] > 0, pool["y2024"]["mean"] > 0, pool["ci95"][0] > 0, pool["mean"] >= pool["break_even_pips"]])
pool["support"]["SUPPORTED"] = all(pool["support"]["passed"]); S041["pooled_by_day"] = pool
RES["S041"] = S041

# ============ S042 ============
def window_rv(b, d, h0):
    i = b.idx.get(d + " %02d:00:00" % h0)
    if i is None or i + 23 >= b.n: return None
    if b.t[i + 23][:10] != d or b.t[i + 23][11:16] != "%02d:45" % (h0 + 5): return None
    s = sum(((b.c[k] - b.c[k - 1]) / PIP) ** 2 for k in range(i, i + 24))
    return math.log(s) if s > 0 else None
def ols(X, y):
    k = len(X[0]); A = [[sum(X[r][i] * X[r][j] for r in range(len(X))) for j in range(k)] for i in range(k)]
    bb = [sum(X[r][i] * y[r] for r in range(len(X))) for i in range(k)]
    for i in range(k):
        p = max(range(i, k), key=lambda r: abs(A[r][i])); A[i], A[p] = A[p], A[i]; bb[i], bb[p] = bb[p], bb[i]
        for r in range(i + 1, k):
            f = A[r][i] / A[i][i]
            for c in range(i, k): A[r][c] -= f * A[i][c]
            bb[r] -= f * bb[i]
    beta = [0.0] * k
    for i in range(k - 1, -1, -1): beta[i] = (bb[i] - sum(A[i][j] * beta[j] for j in range(i + 1, k))) / A[i][i]
    return beta
def r2(X, y, beta):
    yh = [sum(b_ * x for b_, x in zip(beta, row)) for row in X]; m = mean(y)
    return 1 - sum((a - b_) ** 2 for a, b_ in zip(y, yh)) / sum((a - m) ** 2 for a in y)
S042 = {}
asia_cache = {s: {} for s in SYMS}; eu_cache = {s: {} for s in SYMS}
for s in SYMS:
    b = load(s)
    for d in sorted({x for x in b.date if "2022.11.01" <= x <= "2024.12.31" and parse(x).weekday() < 5}):
        eu_cache[s][d] = window_rv(b, d, 9); asia_cache[s][d] = window_rv(b, d, 2)
for tgt in ("EURUSD", "GBPUSD"):
    days = [d for d in sorted(eu_cache[tgt]) if eu_cache[tgt][d] is not None]
    rows = []   # (date, y, d1, w5, asia, cross)
    for k in range(5, len(days)):
        d = days[k]
        if d < "2023.01.01" or asia_cache[tgt].get(d) is None: continue
        prev = [eu_cache[tgt][days[j]] for j in range(k - 5, k)]
        cr = [asia_cache[s].get(d) for s in ("AUDUSD", "NZDUSD")]
        if any(v is None for v in cr): continue
        rows.append((d, eu_cache[tgt][d], prev[-1], mean(prev), asia_cache[tgt][d], mean(cr)))
    out = {"n": len(rows)}
    for name, idx_extra in (("own_asia", 4), ("cross_asia(AUD+NZD)", 5)):
        X0 = [[1.0, r[2], r[3]] for r in rows]; X1 = [[1.0, r[2], r[3], r[idx_extra]] for r in rows]; y = [r[1] for r in rows]
        b0_, b1_ = ols(X0, y), ols(X1, y)
        dr2 = r2(X1, y, b1_) - r2(X0, y, b0_)
        # block bootstrap of b3 (paired rows)
        n = len(rows); L = 10; ds = []
        for _ in range(2000):
            idxs = []
            while len(idxs) < n:
                k = rng.randrange(n - L + 1); idxs.extend(range(k, k + L))
            idxs = idxs[:n]
            try: ds.append(ols([X1[i] for i in idxs], [y[i] for i in idxs])[3])
            except ZeroDivisionError: pass
        ds.sort(); lo, hi = ds[int(.025 * len(ds))], ds[int(.975 * len(ds)) - 1]
        byy = {}
        for yr in ("2023", "2024"):
            ri = [i for i, r in enumerate(rows) if r[0][:4] == yr]
            byy[yr] = round(ols([X1[i] for i in ri], [y[i] for i in ri])[3], 3)
        out[name] = dict(b_asia=round(b1_[3], 3), ci95=[round(lo, 3), round(hi, 3)], by_year=byy, delta_r2_insample=round(dr2, 4), har_coefs=[round(v, 3) for v in b0_], r2_har=round(r2(X0, y, b0_), 3))
        out[name]["SUPPORTED_criteria"] = all([byy["2023"] > 0, byy["2024"] > 0, lo > 0]) if name == "own_asia" else None
    S042[tgt] = out
RES["S042"] = S042
json.dump(RES, open(os.path.join(OUT, "data_checks", "diagnostics_new.json"), "w"), indent=1)
print(json.dumps({k: {s: (v["mean"], v["ci95"], v["y2023"]["mean"], v["y2024"]["mean"], (v.get("support") or {}).get("SUPPORTED")) for s, v in RES["S040"].items()} for k in ["S040"]}, indent=0)[:1500])
print("S041 pooled", pool["mean"], pool["ci95"], pool["y2023"], pool["y2024"], pool["support"]["SUPPORTED"], {s: (v["n"], v["mean"]) for s, v in S041["pairs"].items()})
print("S042", json.dumps(S042, indent=0)[:1600])
