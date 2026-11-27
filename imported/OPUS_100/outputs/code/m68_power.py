"""M68 power check - UNCONDITIONAL only (daily returns and costs; no volume signal is combined with any return).
Daily close at the 00:00 server boundary from MT5 M15 2010-2024, 8 pairs."""
import os, csv, math, json, random, sys
from statistics import NormalDist
sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
D = os.path.join(ROOT, "DATA_EXT", "mt5_demo_2010_2024")
PAIRS = {"EURUSD": 1.0, "AUDUSD": 1.2, "GBPUSD": 1.4, "NZDUSD": 1.6, "USDJPY": 1.0, "USDCAD": 1.4, "USDCHF": 1.4, "EURGBP": 1.4}  # conservative spreads (pips); CAD/CHF/EURGBP set at 1.4
close = {}
for p in PAIRS:
    d = {}
    for y in range(2010, 2025):
        for r in csv.DictReader(open(os.path.join(D, f"{p}_M15_{y}.csv"), encoding="utf-8")):
            d[r["server_time"][:10]] = float(r["close"])          # last M15 close of each server day
    close[p] = d
days = sorted(set.intersection(*[set(v) for v in close.values()]))
pip = {p: (0.01 if p.endswith("JPY") else 0.0001) for p in PAIRS}
ret = {p: [(close[p][b] - close[p][a]) / pip[p] for a, b in zip(days, days[1:])] for p in PAIRS}
n = len(days) - 1
rms = {p: math.sqrt(sum(x * x for x in ret[p]) / n) for p in PAIRS}
pv = {p: 0.10 if p.endswith("USD") else (0.10 / close[p][days[-1]] if p.startswith("USD") and not p.endswith("JPY") else (1000 * 0.01 / close[p][days[-1]] if p.endswith("JPY") else 0.127)) for p in PAIRS}
cost = {p: PAIRS[p] + 0.6 + 0.14 / pv[p] for p in PAIRS}
# leg-level standardised returns and their correlations
z = {p: [x / rms[p] for x in ret[p]] for p in PAIRS}
P = list(PAIRS); C = []
for i in range(len(P)):
    for j in range(i + 1, len(P)):
        C.append(sum(a * b for a, b in zip(z[P[i]], z[P[j]])) / n)
avg_abs_corr = sum(abs(c) for c in C) / len(C)
M = 130; K = NormalDist().inv_cdf(1 - 0.05 / M) + 0.84
lit = 1.82 / math.sqrt(252)                     # GRS 2017 RevL daily, CLS volume, 31 pairs, BEFORE retail costs
OUT = dict(days=n, M=M, K=round(K, 3), daily_rms_pips={p: round(v, 1) for p, v in rms.items()}, cost_pips={p: round(v, 2) for p, v in cost.items()},
           avg_cost_over_rms_per_leg=round(sum(cost[p] / rms[p] for p in P) / len(P), 3), avg_abs_leg_corr=round(avg_abs_corr, 2),
           literature_sd_per_day_gross=round(lit, 3), designs={})
for legs in (2, 4):                              # 1 long + 1 short, or 2 + 2, per day
    neff = n * legs / (1 + (legs - 1) * avg_abs_corr)
    mde = K / math.sqrt(neff); c = OUT["avg_cost_over_rms_per_leg"]
    OUT["designs"][f"{legs}_legs_per_day"] = dict(N_eff=round(neff), mde=round(mde, 3), mde_plus_cost=round(mde + c, 3),
                                                  power_pass=mde + c <= 0.15, literature_pass=lit >= mde + c)
json.dump(OUT, open(os.path.join(ROOT, "outputs", "dev", "m68_power.json"), "w"), indent=1)
print(json.dumps(OUT, indent=1))
