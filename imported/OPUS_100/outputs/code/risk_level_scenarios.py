"""DESCRIPTIVE ONLY (no new trial, no verdict change): risk-level scenarios for the CVM + edge-2 combination from the sealed series.
Scaling all positions by L scales the monthly P&L by L (limits that would bind at higher L are ignored and listed instead)."""
import os, sys, json, math
sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
e2 = open(os.path.join(HERE, "edge2_replay.py"), encoding="utf-8").read().split("mon, segs = run()")[0]
g = {"__file__": os.path.join(HERE, "edge2_replay.py"), "__name__": "e2"}; exec(compile(e2, "e2", "exec"), g)
mon, _ = g["run"](); mi = g["mi"]                                     # edge 2, sized for $25k
src2 = open(os.path.join(HERE, "cvm_account_sizes.py"), encoding="utf-8").read().split("R = {p: continuous")[0]
src2 = src2.replace("    yrs = (k1 - k0 + 1) / 12.0; end = eq_m[-1][1]", "    return eq_m\n    yrs = (k1 - k0 + 1) / 12.0; end = eq_m[-1][1]")
g2 = {"__file__": os.path.join(HERE, "cvm_account_sizes.py"), "__name__": "a"}; exec(compile(src2, "a", "exec"), g2)
eq = g2["continuous"](mi(1976, 1), mi(2024, 12)); cvm5k = {k: e2_ - e1 for (k, e1), (_, e2_) in zip(eq, eq[1:])}   # CVM v5 at $5k
FEE = {5000: 32.99, 25000: 139.99}
def series(A, L):
    return {k: L * (cvm5k.get(k, 0.0) * A / 5000 + mon.get(k, 0.0) * A / 25000) for k in range(mi(1976, 1), mi(2024, 11) + 1)}
def score(ser, a, b, A, own_stop):
    ks = [k for k in sorted(ser) if mi(a, 1) <= k <= mi(b, 12)]; res = []
    floor = A * (1 - (0.06 if own_stop else 0.08))
    for s0 in range(len(ks)):
        phase, e, out = 1, A, ("RUNNING", None)
        for j in range(s0, len(ks)):
            e += ser[ks[j]]
            if e <= floor: out = ("FAIL", j - s0 + 1); break
            if phase == 1 and e >= A * 1.08: phase, e = 2, A; continue
            if phase == 2 and e >= A * 1.04: out = ("PASS", j - s0 + 1); break
        res.append(out)
    n = len(res); t = sorted(x[1] for x in res if x[0] == "PASS")
    q = lambda p: t[min(len(t) - 1, int(p * len(t)))] if t else None
    return dict(pass_share=round(sum(x[0] == "PASS" for x in res) / n, 3), fail_share=round(sum(x[0] == "FAIL" for x in res) / n, 3),
                pass_within_2_months=round(sum(1 for x in res if x[0] == "PASS" and x[1] <= 2) / n, 3), median_months=q(0.5), p90_months=q(0.9))
OUT = {}
for A in (5000, 25000):
    for L in (1.0, 1.5, 2.0, 3.0):
        breaks = []
        if L > 1: breaks.append(f"v5 per-trade cap ({0.8*L:.1f}% > 0.8%) and danger total ({2.4*L:.1f}% > 2.4%)")
        if 2.4 * L > 3.0: breaks.append(f"FundedNext funded 3% risk rule (planned risk {2.4*L:.1f}% > 3%)")
        row = dict(breaks=breaks or ["none"])
        for p, (a, b) in {"1976_2009": (1976, 2009), "2010_2024": (2010, 2024)}.items():
            ser = series(A, L); ks = [k for k in ser if mi(a, 1) <= k <= mi(b, 12)]
            yearly = 12 * sum(ser[k] for k in ks) / len(ks)
            firm = score(ser, a, b, A, own_stop=False); own = score(ser, a, b, A, own_stop=True)
            ev = firm["pass_share"] * yearly - firm["fail_share"] * FEE[A]
            row[p] = dict(firm_rules=firm, with_own_6pct_stop=own, avg_profit_per_year_usd=round(yearly, 0), ev_per_attempt_usd=round(ev, 0))
        OUT[f"{A}|x{L}"] = row
json.dump(OUT, open(os.path.join(ROOT, "outputs", "risk_level_scenarios.json"), "w"), indent=1)
print("size|risk  period     pass  fail  pass<=2mo  median  p90   $/yr   EV/attempt  (firm -8% rules)")
for key, row in OUT.items():
    for p in ("1976_2009", "2010_2024"):
        f = row[p]["firm_rules"]
        print(f"{key:10s} {p}  {f['pass_share']:.0%}  {f['fail_share']:.0%}  {f['pass_within_2_months']:.1%}  {f['median_months']}  {f['p90_months']}  {row[p]['avg_profit_per_year_usd']:.0f}  {row[p]['ev_per_attempt_usd']:.0f}")
    print("   breaks:", "; ".join(row["breaks"]))
