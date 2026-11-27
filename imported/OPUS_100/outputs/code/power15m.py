"""Power analysis for the sealed T15M mirror test, using ONLY 2010-2024 data already examined (T15A trades).
Reuses run15.py's definitions (the RUN section is not executed). Opens no 2025-2026 file. Writes outputs/mirror_gate/power.json."""
import os, sys, json, math, random
sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
seal = open(os.path.join(ROOT, "outputs", "mirror_gate", "T15M_SEAL_SHA256.txt")).read().split()[0]
import hashlib
assert hashlib.sha256(open(os.path.join(ROOT, "outputs", "mirror_gate", "T15M_PREREGISTRATION.md"), "rb").read()).hexdigest() == seal, "seal mismatch"
src = open(os.path.join(HERE, "run15.py"), encoding="utf-8").read().split("# ======================= RUN")[0]
sys.path.insert(0, HERE); g = {"__file__": os.path.join(HERE, "run15.py"), "__name__": "run15_defs"}; exec(compile(src, "run15_defs", "exec"), g)

gbp = g["gbp_daily_close"](); T = []
for s in g["SYMS8"]: T.extend(g["run_A_symbol"](s, gbp)[("base", "fixed")])
n = len(T); YEARS = 15.0; per_year = n / YEARS
assert all(x["exit_t"][:4] <= "2024" for x in T)

def opp_pips(x): return x["pips_short"] if x["side"] == "BUY" else x["pips_long"]
def usd(x, pips, comm, sw): return (pips - sw * x["swap_units"]) * x["pipval"] - comm
cases = {"decisive C14 + SW1": (0.14, 0.5), "C14, zero swap": (0.14, 0.0), "spread only (no commission, no swap)": (0.0, 0.0)}

def inv_upper(p):  # z with P(Z > z) = p
    lo, hi = 0.0, 10.0
    for _ in range(200):
        m = (lo + hi) / 2
        if 0.5 * math.erfc(m / math.sqrt(2)) > p: lo = m
        else: hi = m
    return (lo + hi) / 2
M = 98; z_a = inv_upper(0.01 / M); K = z_a + 0.8416
z_gate = inv_upper(0.05 / M); K_gate = z_gate + 0.8416

def design_effect(x_usd):
    daily = {}
    for x, v in zip(T, x_usd): daily[x["exit_t"][:10]] = daily.get(x["exit_t"][:10], 0.0) + v
    days = sorted(set(gbp) | set(daily)); xs = [daily.get(d, 0.0) for d in days]; L = len(xs); rng = random.Random(20261119); tots = []
    for _ in range(3000):
        tot = 0.0; m = 0
        while m < L:
            k = rng.randrange(L - 10 + 1); take = min(10, L - m); tot += sum(xs[k:k + take]); m += take
        tots.append(tot)
    mu = sum(tots) / len(tots); var_boot = sum((t - mu) ** 2 for t in tots) / (len(tots) - 1)
    m1 = sum(x_usd) / n; var_iid = n * sum((v - m1) ** 2 for v in x_usd) / (n - 1)
    return var_boot / var_iid

out = dict(seal=seal, trades_2010_2024=n, trades_per_year=round(per_year, 1), M=M, z_alpha=round(z_a, 3), K=round(K, 3), cases={})
for name, (comm, sw) in cases.items():
    xu = [usd(x, opp_pips(x), comm, sw) for x in T]
    mu = sum(xu) / n; sd = math.sqrt(sum((v - mu) ** 2 for v in xu) / (n - 1)); de = design_effect(xu)
    row = dict(mean_usd_per_trade=round(mu, 3), sd_usd_per_trade=round(sd, 2), total_usd_2010_2024=round(sum(xu), 2), design_effect=round(de, 2),
               t_in_sample=round(mu / (sd * math.sqrt(de / n)), 2))
    for lab, eff in (("full", mu), ("half", mu / 2)):
        if eff <= 0: row[f"{lab}_trades_needed"] = None; row[f"{lab}_years_needed"] = None
        else:
            N = de * (K * sd / eff) ** 2; row[f"{lab}_trades_needed"] = round(N); row[f"{lab}_years_needed"] = round(N / per_year, 1)
    out["cases"][name] = row

# holdout: 2025-01-01 to at most 2026-11-26 (~1.9 years); nothing is opened, only the calendar length is used
H_years = (23 + 26 / 30) / 12.0; Nh = per_year * H_years
dec = out["cases"]["decisive C14 + SW1"]; de = dec["design_effect"]
out["holdout"] = dict(max_years=round(H_years, 2), expected_trades=round(Nh), MDE_usd_per_trade=round(K * dec["sd_usd_per_trade"] * math.sqrt(de / Nh), 2),
                      expected_P0_admitted=round(84 / YEARS * H_years, 1))
# gate step 3 (unconditional quantities): RMS of the holding-window move and the round-trip cost, in pips
move = [(x["pips_long"] - x["pips_short"]) / 2 for x in T]
spread_cost = [-(x["pips_long"] + x["pips_short"]) / 2 for x in T]
comm_pips = [0.14 / x["pipval"] for x in T]; swap_pips = [0.5 * x["swap_units"] for x in T]
rms = math.sqrt(sum(m * m for m in move) / n); cost = (sum(spread_cost) + sum(comm_pips) + sum(swap_pips)) / n
neff = n / de
out["gate_step3"] = dict(RMS_pips=round(rms, 1), cost_pips=round(cost, 2), spread_pips=round(sum(spread_cost) / n, 2), commission_pips=round(sum(comm_pips) / n, 2),
                         swap_pips_SW1=round(sum(swap_pips) / n, 2), cost_over_RMS=round(cost / rms, 3), K_gate=round(K_gate, 3),
                         N_eff_2010_2024=round(neff), MDE_pips_2010_2024=round(K_gate * rms / math.sqrt(neff), 1),
                         N_eff_holdout=round(Nh / de), MDE_pips_holdout=round(K_gate * rms / math.sqrt(Nh / de), 1), ceiling_0_15_RMS=round(0.15 * rms, 1))
gs = out["gate_step3"]
gs["pass_2010_2024"] = gs["MDE_pips_2010_2024"] + gs["cost_pips"] <= gs["ceiling_0_15_RMS"]
gs["pass_holdout"] = gs["MDE_pips_holdout"] + gs["cost_pips"] <= gs["ceiling_0_15_RMS"]
json.dump(out, open(os.path.join(ROOT, "outputs", "mirror_gate", "power.json"), "w"), indent=1)
print(json.dumps(out, indent=1))
