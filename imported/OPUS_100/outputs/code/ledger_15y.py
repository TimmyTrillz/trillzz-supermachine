"""Append the 15-year register results to TRIAL_LEDGER.csv (idempotent) and write outputs/RESULTS_15Y.csv."""
import os, sys, csv, json
sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "outputs"); R = json.load(open(os.path.join(OUT, "results_15y", "results_15y.json")))
LED = os.path.join(OUT, "TRIAL_LEDGER.csv")
rows = list(csv.DictReader(open(LED))); cols = list(rows[0].keys())
if any(r["trial_id"].startswith("T15") for r in rows): sys.exit("15y rows already in ledger")
new = []; flat = []
spec = {"T15A": ("T15A", "20d breakout, 2xATR20 stop, 10d channel exit, 60d time exit, 8 syms 2010-2024", "|fixed|", "|SW1"),
        "T15B1": ("S034", "S034 V1c EU clock, out-of-time 2015-2022", "|", ""), "T15B2": ("S040", "S040 V1c EU clock, out-of-time 2015-2022", "|", "")}
for tid, (sid, desc, mid, sw) in spec.items():
    d = R[tid]; verdict = d["decision"]["verdict"]
    for scen in ("base", "stress"):
        for cn in ("C07", "C14"):
            key = f"{scen}{mid}{cn}{sw}"; g = d["grid"][key]; y = g["years"]
            decisive = scen == "base" and cn == "C14"
            new.append({c: "" for c in cols} | dict(trial_id=f"{tid}-{scen}-{cn}" + ("-SW1" if sw else ""), strategy_id=sid, variant="15y",
                        params=json.dumps(dict(desc=desc, commission_per_rt=float(cn[1:]) / 100, swap="SW1 -0.5pip/night x3 Wed" if sw else "none (intraday)",
                                               years=y, register_sha256=R["register_sha256"])), scenario=scen, signals=g["n"],
                        n_2023="", net_2023=y.get("2023", ""), n_2024="", net_2024=y.get("2024", ""), net_total=g["net"], pf_total=g["pf"],
                        net_by_pair=json.dumps(g.get("by_sym", {"EURUSD" if tid == "T15B1" else "GBPUSD": g["net"]})),
                        role="pre_registered_15y_decisive" if decisive else "pre_registered_15y_sensitivity",
                        decision_reason=(f"{verdict}: {g['pos_years']} positive years (need {d['decision']['need_years']}); twin p_RC {d['twin']['p_RC']:.3g}; P0 feasible {d['P0']['feasible']}" if decisive else f"sensitivity; verdict {verdict}")))
            flat.append([tid, scen, cn, "SW1" if sw else "none", g["n"], g["net"], g["pf"], g["pos_years"], json.dumps(y), verdict if decisive else ""])
with open(LED, "a", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=cols); [w.writerow(r) for r in new]
with open(os.path.join(OUT, "RESULTS_15Y.csv"), "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["test", "scenario", "commission", "swap", "trades", "net_usd_0.01lot", "pf", "positive_years", "net_by_year", "verdict_if_decisive"]); w.writerows(flat)
print("appended", len(new), "ledger rows ->", len(rows) + len(new))
