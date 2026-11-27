"""DESCRIPTIVE ONLY (no new trial, no verdict change, live EA stays on v5): the sealed CVM signals replayed as one continuous $5k
account under ACCOUNT_C v5 vs v6 (challenge reading: realised losses not counted), plus a rolling-start FundedNext Stellar Lite
scorecard (8% then 4%, firm 8% max loss) on the replayed month-end equity. Disclosure: v6 was chosen after a 3% danger-total
diagnostic had been seen, so this is not an independent test of v6."""
import os, sys, json
sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
src = open(os.path.join(HERE, "cvm_account_sizes.py"), encoding="utf-8").read().split("R = {p: continuous")[0]
src = src.replace("def continuous(k0, k1):", "def continuous(k0, k1, POL=None, CHK=None):\n    POL = POL or POL5; CHK = CHK or RP.check_entry_v5")
src = src.replace('POL5["per_trade_max"]', 'POL["per_trade_max"]').replace("RP.check_entry_v5(POL5, st,", "CHK(POL, st,")
src = src.replace("        if halted or k > mi(2024, 11): continue", "        nmax[0] = max(nmax[0], len(pos))\n        if halted or k > mi(2024, 11): continue")
src = src.replace("    yrs = (k1 - k0 + 1) / 12.0; end = eq_m[-1][1]", "    nmax[0] = max(nmax[0], len(pos)); EQ[0] = eq_m\n    yrs = (k1 - k0 + 1) / 12.0; end = eq_m[-1][1]")
g = {"__file__": os.path.join(HERE, "cvm_account_sizes.py"), "__name__": "a", "nmax": [0], "EQ": [None]}; exec(compile(src, "a", "exec"), g)
RP, mi = g["RP"], g["mi"]
POLS = {"v5": (g["POL5"], RP.check_entry_v5), "v6": (RP.get_policy("ACCOUNT_C_V6", 5000.0, "USD"), RP.check_entry_v6)}
A, FEE = 5000.0, 32.99

def scorecard(eq_m):
    mon = [(k, e1 - e0) for (_, e0), (k, e1) in zip(eq_m, eq_m[1:])]; res = []
    for s0 in range(len(mon)):
        phase, e, out = 1, A, ("RUNNING", None)
        for j in range(s0, len(mon)):
            e += mon[j][1]
            if e <= A * 0.92: out = ("FAIL", j - s0 + 1); break
            if phase == 1 and e >= A * 1.08: phase, e = 2, A; continue
            if phase == 2 and e >= A * 1.04: out = ("PASS", j - s0 + 1); break
        res.append(out)
    n = len(res); t = sorted(x[1] for x in res if x[0] == "PASS"); q = lambda p: t[min(len(t) - 1, int(p * len(t)))] if t else None
    return dict(starts=n, pass_share=round(sum(x[0] == "PASS" for x in res) / n, 3), fail_share=round(sum(x[0] == "FAIL" for x in res) / n, 3),
                never_finished_share=round(sum(x[0] == "RUNNING" for x in res) / n, 3),
                pass_within_2_months=round(sum(1 for x in res if x[0] == "PASS" and x[1] <= 2) / n, 3), median_months_to_pass=q(0.5), p90_months_to_pass=q(0.9))

OUT = {}
for v, (POL, CHK) in POLS.items():
    for p, (a, b) in {"1976_2009": (1976, 2009), "2010_2024": (2010, 2024)}.items():
        g["nmax"][0] = 0
        r = g["continuous"](mi(a, 1), mi(b, 12), POL, CHK); r["max_positions_held"] = g["nmax"][0]
        r["challenge_rolling_start"] = sc = scorecard(g["EQ"][0])
        r["ev_per_5k_attempt_usd_rough"] = round(sc["pass_share"] * r["per_year_usd"] - sc["fail_share"] * FEE, 0)
        OUT[f"{v}|{p}"] = r
os.makedirs(os.path.join(ROOT, "outputs", "cvm_long"), exist_ok=True)
json.dump(OUT, open(os.path.join(ROOT, "outputs", "cvm_long", "cvm_v6_test.json"), "w"), indent=1)
print("policy|period      $/yr   %/yr  worstDD$  maxPos  pass  fail  never  pass<=2mo  median  p90")
for k, r in OUT.items():
    s = r["challenge_rolling_start"]
    print(f"{k:16s} {r['per_year_usd']:6.0f} {r['per_year_pct']:5.2f} {r['worst_drawdown_usd']:8.0f} {r['max_positions_held']:6d}  {s['pass_share']:.0%}  {s['fail_share']:.0%}  {s['never_finished_share']:.0%}  {s['pass_within_2_months']:.1%}  {s['median_months_to_pass']}  {s['p90_months_to_pass']}  halted={r['halted_by_own_6pct']}")
