"""DESCRIPTIVE (not a new trial; both legs already seen): ONE account running bot #1 (CVM, v6) + bot #2 (gold 12m trend)
together, 1976-2024, at $100k (CVM lots scale exactly x20 from the $5k replay; gold in whole ounces).
v6 danger 2.8%: CVM plans up to 3 x 0.8% = 2.4%, so the gold leg gets 0.4% ($400) to fit inside 2.8%.
(Approximation disclosed: CVM's and gold's floating losses are not cross-checked month by month.)"""
import os, sys, json, math
sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
s1 = open(os.path.join(HERE, "cvm_v6_test.py"), encoding="utf-8").read().split("OUT = {}")[0]
g1 = {"__file__": os.path.join(HERE, "cvm_v6_test.py"), "__name__": "v6"}; exec(compile(s1, "v6", "exec"), g1)
mi = g1["mi"]; POL6, CHK6 = g1["POLS"]["v6"]
G = g1["g"]; G["continuous"](mi(1976, 1), mi(2024, 12), POL6, CHK6); eq = G["EQ"][0]
CVM = {k1: 20 * (e1 - e0) for (k0, e0), (k1, e1) in zip(eq, eq[1:])}
s2 = open(os.path.join(HERE, "bot2_gold_backtest.py"), encoding="utf-8").read().split("OUT = {}")[0]
g2 = {"__file__": os.path.join(HERE, "bot2_gold_backtest.py"), "__name__": "b2"}; exec(compile(s2, "b2", "exec"), g2)
g2["RISK"] = 400.0
GOLD, _, _ = g2["run"](1976, 2024)
A = 100000.0
def report(ser, a, b):
    ks = [k for k in range(mi(a, 1), mi(b, 12) + 1)]; xs = [ser.get(k, 0.0) for k in ks]
    e = pk = mdd = 0.0
    for x in xs: e += x; pk = max(pk, e); mdd = max(mdd, pk - e)
    yrs = [sum(ser.get(mi(y, q), 0.0) for q in range(1, 13)) for y in range(a, b + 1)]
    roll10 = [sum(yrs[i:i + 10]) for i in range(len(yrs) - 9)]
    m = sum(xs) / len(xs); sd = math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1))
    return dict(total_pct=round(100 * e / A, 1), per_year_pct=round(100 * e / A / (len(xs) / 12), 2), worst_drawdown_pct=round(100 * mdd / A, 2),
                sharpe=round(m / sd * math.sqrt(12), 2), positive_years=f"{sum(y > 0 for y in yrs)}/{len(yrs)}",
                ten_year_windows_positive=f"{sum(r > 0 for r in roll10)}/{len(roll10)}",
                worst_10yr_pct=round(100 * min(roll10) / A, 1) if roll10 else None,
                years_at_least_1pct=f"{sum(y >= 0.01 * A for y in yrs)}/{len(yrs)}")
OUT = {}
COMB = {k: CVM.get(k, 0.0) + GOLD.get(k, 0.0) for k in set(CVM) | set(GOLD)}
for name, ser in (("bot1_cvm_v6", CVM), ("bot2_gold_0.4pct", GOLD), ("both_one_account", COMB)):
    OUT[name] = {p: report(ser, a, b) for p, (a, b) in {"1976_2024": (1976, 2024), "1976_2009": (1976, 2009), "2010_2024": (2010, 2024)}.items()}
ks = sorted(k for k in CVM if k in GOLD and mi(1976, 1) <= k <= mi(2024, 12)); xa = [CVM[k] for k in ks]; xb = [GOLD[k] for k in ks]
ma, mb = sum(xa) / len(xa), sum(xb) / len(xb)
OUT["monthly_correlation"] = round(sum((x - ma) * (y - mb) for x, y in zip(xa, xb)) / math.sqrt(sum((x - ma) ** 2 for x in xa) * sum((y - mb) ** 2 for y in xb)), 3)
json.dump(OUT, open(os.path.join(ROOT, "outputs", "portfolio_cvm_gold_v6.json"), "w"), indent=1)
for n, r in OUT.items():
    if isinstance(r, dict):
        for p, v in r.items(): print(f"{n:18s} {p}  {v}")
print("corr", OUT["monthly_correlation"])
