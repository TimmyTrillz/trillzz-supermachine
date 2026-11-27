"""M67 dollar carry power check - UNCONDITIONAL quantities only (no signal is combined with any return).
Equal-weight basket of the 7 CVM currencies vs USD, monthly returns, from cvm_long_run's sealed data definitions."""
import os, sys, math, json
from statistics import NormalDist
sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
src = open(os.path.join(HERE, "cvm_long_run.py"), encoding="utf-8").read().split("RES = {")[0]
g = {"__file__": os.path.join(HERE, "cvm_long_run.py"), "__name__": "c"}; exec(compile(src, "c", "exec"), g)
CUR, S, mi = g["CUR"], g["S_usd_per_foreign"], g["mi"]
def stats(a, b):
    legs = {c: [] for c in CUR}; basket = []
    for k in range(mi(a, 1), mi(b, 12) + 1):
        rs = []
        for c in CUR:
            p0, p1 = S(c, k - 1), S(c, k)
            if p0 and p1: r = math.log(p1 / p0); legs[c].append((k, r)); rs.append(r)
        if len(rs) >= 4: basket.append(sum(rs) / len(rs))
    rms = math.sqrt(sum(x * x for x in basket) / len(basket))
    # average pairwise correlation of legs (unconditional)
    d = {c: dict(v) for c, v in legs.items()}; cs = []
    for i, c1 in enumerate(CUR):
        for c2 in CUR[i + 1:]:
            ks = [k for k in d[c1] if k in d[c2]]
            if len(ks) < 24: continue
            x = [d[c1][k] for k in ks]; y = [d[c2][k] for k in ks]; mx, my = sum(x) / len(x), sum(y) / len(y)
            cs.append(sum((u - mx) * (v - my) for u, v in zip(x, y)) / math.sqrt(sum((u - mx) ** 2 for u in x) * sum((v - my) ** 2 for v in y)))
    rho = sum(cs) / len(cs)
    return dict(months=len(basket), basket_rms_pct=round(100 * rms, 2), avg_leg_corr=round(rho, 2))
M = 129                                     # 128 (M65) + M67
K = NormalDist().inv_cdf(1 - 0.05 / M) + 0.84
OUT = dict(M=M, K=round(K, 3))
for p, (a, b) in {"1976_2024": (1976, 2024), "2010_2024": (2010, 2024)}.items():
    s = stats(a, b)
    # one basket bet per month; the basket is a single dollar bet (legs share the USD leg), so N_eff = months
    mde = K / math.sqrt(s["months"])
    rms_pips = s["basket_rms_pct"] / 100 * 11000           # ~pips of a 1.10 pair per month
    turnover = 0.25                                        # dollar-carry sign flips rarely (assume <=1 round trip per 4 months per leg; conservative)
    cost = 3.2 * turnover / rms_pips                       # C14 ~3.2 pips round trip per leg
    lit = 0.8 / math.sqrt(12)                              # LRV 2014 annual Sharpe ~0.7-0.9 (literature, not read in full) -> per month
    s.update(mde_over_rms=round(mde, 3), cost_over_rms=round(cost, 4), mde_plus_cost=round(mde + cost, 3), power_pass=mde + cost <= 0.15,
             literature_per_month=round(lit, 3), literature_pass=lit >= mde + cost)
    OUT[p] = s
json.dump(OUT, open(os.path.join(ROOT, "outputs", "dev", "m67_power.json"), "w"), indent=1)
print(json.dumps(OUT, indent=1))
