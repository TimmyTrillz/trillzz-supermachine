"""Audit pass: regenerate EVERY variant of S001-S030 (deterministic), simulate base+stress with the UNCHANGED engine,
write outputs/COMPLETE_RESULTS.csv (strategy x variant x pair x scenario), save every variant's signals to
outputs/signals_variants/, and reconcile totals against the original TRIAL_LEDGER.csv (which is never modified).
Run from workspace root: python outputs/code/complete_results.py"""
import csv, os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E
from engine import SYMS, simulate, stats, daily_equity, ROOT
import strategies_batch1 as S1, strategies_batch2 as S2
from audit_meta import CONF, STATUS_NOTE

OUT = os.path.join(ROOT, "outputs"); os.makedirs(os.path.join(OUT, "signals_variants"), exist_ok=True)
CANDS = {**S1.CANDS, **S2.CANDS}
summ = {}
for f in ("batch1_summary.json", "batch2_summary.json"): summ.update(json.load(open(os.path.join(OUT, f))))
ledger = {r["trial_id"]: r for r in csv.DictReader(open(os.path.join(OUT, "TRIAL_LEDGER.csv")))}
cat = {r["ID"]: r for r in csv.DictReader(open(os.path.join(OUT, "STRATEGY_CATALOG.csv")))}

def slice_stats(tr, year):
    t = [x for x in tr if year is None or x["year"] == year]
    s = stats(t); _, mdd, _ = daily_equity(t) if t else ([], 0.0, 0.0)
    return s, round(mdd, 2)

hdr = ["strategy_id", "variant", "params", "selected_by_2023", "mechanism_family", "pair", "scenario"]
for y in ("2023", "2024", "total"): hdr += [f"n_{y}", f"net_usd_{y}", f"win_rate_{y}", f"profit_factor_{y}", f"max_daily_dd_usd_{y}"]
hdr += ["research_confidence", "decision_status", "decision_reason"]
rows = []; recon = []
for sid, c in CANDS.items():
    for vi, p in enumerate(c["variants"], 1):
        sig = c["fn"](p)
        with open(os.path.join(OUT, "signals_variants", f"{sid}_V{vi}.csv"), "w", newline="") as fh:
            fh.write("strategy_id,symbol,signal_bar_open,side,stop_pips,target_pips,max_hold_bars\n")
            for r in sig: fh.write(",".join(str(x) for x in r) + "\n")
        sel = summ[sid]["chosen_variant"] == vi
        for sc in ("base", "stress"):
            tr = simulate(sig, sc)
            for pair in ["ALL"] + SYMS:
                t = tr if pair == "ALL" else [x for x in tr if x["sym"] == pair]
                row = [sid, vi, json.dumps(p), "yes" if sel else "no", c["family"], pair, sc]
                for y in ("2023", "2024", None):
                    s, mdd = slice_stats(t, y)
                    pf = s["pf"] if s["pf"] != float("inf") else "inf"
                    row += [s["n"], s["net"], s["win"], pf, mdd]
                dec = cat[sid]["validation_decision"].split(":")[0]
                row += [CONF[sid][0], dec if sel else "variant_not_selected (kept for audit)", STATUS_NOTE(sid, vi, sel, cat[sid]["validation_decision"])]
                rows.append(row)
            # reconcile vs original ledger
            L = ledger[f"{sid}-V{vi}-{sc}"]
            s23 = stats([x for x in tr if x["year"] == "2023"]); s24 = stats([x for x in tr if x["year"] == "2024"])
            ok = (s23["net"] == float(L["net_2023"]) and s24["net"] == float(L["net_2024"]) and s23["n"] == int(L["n_2023"]) and s24["n"] == int(L["n_2024"]))
            recon.append((f"{sid}-V{vi}-{sc}", ok, s23["net"], L["net_2023"], s24["net"], L["net_2024"]))
    print(sid, "done", flush=True)
with open(os.path.join(OUT, "COMPLETE_RESULTS.csv"), "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh); w.writerow(hdr); w.writerows(rows)
bad = [r for r in recon if not r[1]]
with open(os.path.join(OUT, "data_checks", "ledger_reconciliation.txt"), "w") as fh:
    fh.write(f"Re-run of all {len(recon)} ledger trials vs original TRIAL_LEDGER.csv (n and net for 2023/2024): mismatches = {len(bad)}\n")
    for r in bad: fh.write(str(r) + "\n")
print("rows", len(rows), "reconciled", len(recon), "mismatches", len(bad))
