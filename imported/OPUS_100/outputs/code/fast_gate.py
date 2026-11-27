"""FINAL FAST-STRATEGY SEARCH: gate with UNCONDITIONAL quantities only (no signal ever combined with a future return's sign).
Data: MT5 M15 2010-2014 + 2023-2024 (DATA_EXT/mt5_demo_2010_2024). 2015-2022 is NOT read (asserted)."""
import os, sys, math, json
from datetime import datetime
sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); D = os.path.join(ROOT, "DATA_EXT", "mt5_demo_2010_2024")
YEARS = [2010, 2011, 2012, 2013, 2014, 2023, 2024]
PAIRS = ["EURUSD", "GBPUSD", "AUDUSD", "NZDUSD", "USDJPY", "USDCHF", "USDCAD", "EURGBP"]
SPREAD = {"EURUSD": 1.0, "GBPUSD": 1.4, "AUDUSD": 1.2, "NZDUSD": 1.6, "USDJPY": 1.0, "USDCHF": 1.5, "USDCAD": 1.5, "EURGBP": 1.5}
pip = lambda s: 0.01 if s.endswith("JPY") else 0.0001
def load(sym):
    t, o, c = [], [], []
    for y in YEARS:
        assert not (2015 <= y <= 2022)
        with open(os.path.join(D, f"{sym}_M15_{y}.csv")) as fh:
            next(fh)
            for line in fh:
                a = line.split(","); t.append(a[0]); o.append(float(a[1])); c.append(float(a[4]))
    return t, o, c
B = {s: load(s) for s in PAIRS}
cost = lambda s: SPREAD[s] + 0.6 + 1.4          # pips per round trip (C14 1.4 pips at USD-quote; same pip-equivalent used for all, disclosed)
def zup(p):
    lo, hi = 0.0, 10.0
    for _ in range(200):
        m = (lo + hi) / 2
        if 0.5 * math.erfc(m / math.sqrt(2)) > p: lo = m
        else: hi = m
    return (lo + hi) / 2
M = 129; K = zup(0.05 / M) + 0.8416
months = 12 * len(YEARS)
OUT = {"M": M, "K": round(K, 3), "years_used": YEARS}

# ---------- Idea A (M14): leader pair makes a big 15-min move, follower hasn't moved; hold follower 4 bars (1 hour) ----------
common = set(B["EURUSD"][0])
for s in PAIRS: common &= set(B[s][0])
ts = sorted(common); idx = {s: {t: i for i, t in enumerate(B[s][0])} for s in PAIRS}
ret = {s: [] for s in PAIRS}
for s in PAIRS:
    t, o, c = B[s]; ii = idx[s]
    ret[s] = [(c[ii[x]] - o[ii[x]]) / pip(s) for x in ts]
def corr(a, b):
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / math.sqrt(sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b))
A = {}
for y in PAIRS:
    lead = max((x for x in PAIRS if x != y), key=lambda x: abs(corr(ret[x], ret[y])))
    rx, ry = ret[lead], ret[y]; sx = math.sqrt(sum(v * v for v in rx) / len(rx)); sy = math.sqrt(sum(v * v for v in ry) / len(ry))
    ev = [i for i in range(len(ts) - 5) if abs(rx[i]) > 2 * sx and abs(ry[i]) < 0.5 * sy]
    fwd = [sum(ry[i + 1:i + 5]) for i in ev]                       # follower's next 4 bars (unsigned use only: RMS)
    rms = math.sqrt(sum(v * v for v in fwd) / len(fwd)) if fwd else float("nan")
    A[y] = dict(leader=lead, events=len(ev), events_per_month=round(len(ev) / months, 1), rms_1h_pips=round(rms, 2), cost_pips=cost(y), cost_over_rms=round(cost(y) / rms, 3))
evm = sum(v["events_per_month"] for v in A.values()); c_med = sorted(v["cost_over_rms"] for v in A.values())[4]
neff = sum(v["events"] for v in A.values()) / 2.0                 # same-bar events across pairs are correlated: assume breadth halves (disclosed)
OUT["A_M14_leadlag"] = dict(per_pair=A, events_per_month_all=round(evm, 1), median_cost_over_rms=c_med, N_eff=round(neff), S_req=round(K / math.sqrt(neff), 4),
                            gate_P1=(K / math.sqrt(neff) + c_med) <= 0.15, cost_rule_horizon_too_short=c_med > 0.25)

# ---------- Idea B (M27, Dao et al. 2016): Friday-close -> Monday-open gap; hold Monday open -> Tuesday close (<= 2 days) ----------
Bv = {}; wk_rets = {}
for s in PAIRS:
    t, o, c = B[s]; gaps = []; fw = []
    for i in range(1, len(t)):
        d0 = datetime.strptime(t[i - 1][:10], "%Y.%m.%d"); d1 = datetime.strptime(t[i][:10], "%Y.%m.%d")
        if (d1 - d0).days >= 2 and d0.weekday() == 4:                # weekend boundary
            g = (o[i] - c[i - 1]) / pip(s)
            j = i
            while j + 1 < len(t) and datetime.strptime(t[j + 1][:10], "%Y.%m.%d").weekday() <= 1 and (datetime.strptime(t[j + 1][:10], "%Y.%m.%d") - d1).days <= 1: j += 1
            gaps.append(g); fw.append((c[j] - o[i]) / pip(s)); wk_rets.setdefault(t[i][:10], {})[s] = (c[j] - o[i]) / pip(s)
    ag = sorted(abs(x) for x in gaps); thr = ag[int(0.75 * len(ag))]
    big = [k for k, g in enumerate(gaps) if abs(g) >= thr]
    rms_all = math.sqrt(sum(v * v for v in fw) / len(fw)); rms_big = math.sqrt(sum(fw[k] ** 2 for k in big) / len(big))
    Bv[s] = dict(weekends=len(gaps), median_abs_gap_pips=round(ag[len(ag) // 2], 1), top25pct_threshold_pips=round(thr, 1), big_gaps=len(big),
                 big_per_month=round(len(big) / months, 2), rms_hold_pips_big=round(rms_big, 1), cost_pips=cost(s), cost_over_rms=round(cost(s) / rms_big, 3))
# breadth across pairs on the same weekend
dates = sorted(d for d, v in wk_rets.items() if len(v) == 8); mat = [[wk_rets[d][s] for d in dates] for s in PAIRS]
C = [[corr(mat[i], mat[j]) for j in range(8)] for i in range(8)]; m_eff = 64 / sum(C[i][j] ** 2 for i in range(8) for j in range(8))
big_pm = sum(v["big_per_month"] for v in Bv.values()); c_med_b = sorted(v["cost_over_rms"] for v in Bv.values())[4]
neff_b = len(dates) * m_eff * 0.25                                   # top-quartile gaps only
OUT["B_M27_weekend_gap"] = dict(per_pair=Bv, big_gap_events_per_month_all=round(big_pm, 1), m_eff_same_weekend=round(m_eff, 2), median_cost_over_rms=c_med_b,
                                N_eff=round(neff_b), S_req=round(K / math.sqrt(neff_b), 4), gate_P1=(K / math.sqrt(neff_b) + c_med_b) <= 0.15,
                                meets_20_per_month=big_pm >= 20)
json.dump(OUT, open(os.path.join(ROOT, "outputs", "fast_gate_results.json"), "w"), indent=1)
print(json.dumps(OUT, indent=1))
