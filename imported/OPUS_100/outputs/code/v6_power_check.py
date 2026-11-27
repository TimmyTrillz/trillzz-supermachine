"""Power-first gate, unconditional quantities only (no signal is combined with any return).
For a strategy trading N per month on the 5 main pairs, holding H: RMS of the H-bar return (pips), cost (trillzz-costs),
MDE = K*RMS/sqrt(N_eff), gate pass = MDE + cost <= 0.15*RMS, and the v6 account requirement (net edge >= 0.20 SD per trade).
Data: DATA_EXT/mt5_demo_2010_2024 M15 bars, 2010-2024 only."""
import os, csv, math, json, sys
from statistics import NormalDist
sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
D = os.path.join(ROOT, "DATA_EXT", "mt5_demo_2010_2024")
PAIRS = {"EURUSD": 1.0, "AUDUSD": 1.2, "GBPUSD": 1.4, "NZDUSD": 1.6, "USDJPY": 1.0}       # conservative spreads (pips)
M_TESTS = 92                                    # registry: 56 mechanisms examined + OPUS_100: 36 strategy hypotheses (overlap not removed -> K honest/high)
K = NormalDist().inv_cdf(1 - 0.05 / M_TESTS) + 0.84
H = {"1h": 4, "4h": 16, "1d": 96, "5d": 480}
OUT = dict(M=M_TESTS, K=round(K, 3), pairs={})
for pr, spr in PAIRS.items():
    c = []
    for y in range(2010, 2025):
        with open(os.path.join(D, f"{pr}_M15_{y}.csv"), encoding="utf-8") as f:
            c += [float(r["close"]) for r in csv.DictReader(f)]
    pip = 0.01 if pr.endswith("JPY") else 0.0001
    pv = 0.10 if pr.endswith("USD") else 1000 * pip / c[-1]        # $ per pip at 0.01 lot (USDJPY at end-2024 level)
    cost = spr + 0.6 + 0.14 / pv
    row = dict(cost_pips=round(cost, 2))
    for lab, h in H.items():
        r = [(c[i + h] - c[i]) / pip for i in range(0, len(c) - h, h)]
        rms = math.sqrt(sum(x * x for x in r) / len(r)); row[lab] = dict(rms_pips=round(rms, 1), cost_over_rms=round(cost / rms, 3))
    OUT["pairs"][pr] = row
# Strategy at the v6 requirement: 20 trades/month (240/yr x 15 yrs = 3,600 trades; N_eff taken = N, the most generous case)
for n_month in (20, 40):
    N = n_month * 12 * 15; mde_over_rms = K / math.sqrt(N)
    res = {}
    for lab in H:
        cr = sum(OUT["pairs"][p][lab]["cost_over_rms"] for p in PAIRS) / len(PAIRS)
        need_gross = 0.20 + cr                         # account needs >= ~0.20 SD net per trade (V6_REQUIREMENTS.md)
        res[lab] = dict(mde_over_rms=round(mde_over_rms, 3), avg_cost_over_rms=round(cr, 3),
                        power_gate_pass=mde_over_rms + cr <= 0.15, account_needs_gross_over_rms=round(need_gross, 3),
                        account_need_within_realistic_ceiling=need_gross <= 0.15)
    OUT[f"strategy_{n_month}_per_month"] = res
json.dump(OUT, open(os.path.join(ROOT, "outputs", "dev", "v6_power_check.json"), "w"), indent=1)
print("M", M_TESTS, "K", round(K, 3))
for p, r in OUT["pairs"].items(): print(p, r)
for k in ("strategy_20_per_month", "strategy_40_per_month"):
    print(k); [print("  ", lab, v) for lab, v in OUT[k].items()]
