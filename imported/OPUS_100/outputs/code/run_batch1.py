"""Runs batch 1: all variants of S001-S010, appends EVERY variant to TRIAL_LEDGER.csv, selects variant by 2023 base
net P&L only (min 20 trades in 2023), writes signals + trades for the chosen variant. Run from workspace root."""
import csv, os, sys, json, hashlib, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E
from engine import SYMS, load, simulate, stats, daily_equity, write_signals, ROOT
import strategies_batch1 as S

OUT = os.path.join(ROOT, "outputs"); os.makedirs(os.path.join(OUT, "trades"), exist_ok=True)
LEDGER = os.path.join(OUT, "TRIAL_LEDGER.csv")
cols = ["trial_id", "strategy_id", "variant", "params", "scenario", "signals", "n_2023", "net_2023", "exp_pips_2023", "t_2023",
        "n_2024", "net_2024", "exp_pips_2024", "t_2024", "net_total", "pf_total", "net_by_pair", "role", "decision_reason"]
new = not os.path.exists(LEDGER)
done = set()
if not new:
    done = {r["trial_id"] for r in csv.DictReader(open(LEDGER))}
fh = open(LEDGER, "a", newline=""); w = csv.DictWriter(fh, cols)
if new: w.writeheader()

summary = {}
for sid, c in S.CANDS.items():
    t0 = time.time(); results = []
    for vi, p in enumerate(c["variants"], 1):
        rows = c["fn"](p)
        res = {}
        for sc in ("base", "stress"):
            tr = simulate(rows, sc)
            y = {yr: stats([t for t in tr if t["year"] == yr]) for yr in ("2023", "2024")}
            res[sc] = (tr, y)
        results.append((vi, p, rows, res))
    # selection on 2023 BASE net only
    elig = [r for r in results if r[3]["base"][1]["2023"]["n"] >= 20]
    best = max(elig, key=lambda r: r[3]["base"][1]["2023"]["net"]) if elig else None
    for vi, p, rows, res in results:
        for sc in ("base", "stress"):
            tr, y = res[sc]; tot = stats(tr)
            bp = {s: round(sum(t["net"] for t in tr if t["sym"] == s), 2) for s in SYMS}
            role = "selected_by_2023" if (best is not None and vi == best[0]) else "not_selected"
            if best is None: reason = "REJECT: <20 trades in 2023 for all variants"
            elif role == "selected_by_2023": reason = "highest 2023 base net among variants (2024 not used for selection)"
            else: reason = "lower 2023 base net than selected variant"
            tid = f"{sid}-V{vi}-{sc}"
            if tid in done: continue
            w.writerow(dict(trial_id=tid, strategy_id=sid, variant=vi, params=json.dumps(p), scenario=sc, signals=len(rows),
                            n_2023=y["2023"]["n"], net_2023=y["2023"]["net"], exp_pips_2023=y["2023"]["exp_pips"], t_2023=y["2023"]["t"],
                            n_2024=y["2024"]["n"], net_2024=y["2024"]["net"], exp_pips_2024=y["2024"]["exp_pips"], t_2024=y["2024"]["t"],
                            net_total=tot["net"], pf_total=tot["pf"], net_by_pair=json.dumps(bp), role=role, decision_reason=reason))
    fh.flush()
    # persist chosen (or first variant if none eligible so a signal file always exists)
    pick = best if best else results[0]
    vi, p, rows, res = pick
    write_signals(sid, rows)
    tr = res["base"][0]
    with open(os.path.join(OUT, "trades", f"{sid}_trades_base.csv"), "w", newline="") as f2:
        ww = csv.writer(f2); ww.writerow(["sid", "sym", "side", "signal_bar_open", "entry_bar", "exit_bar", "reason", "pips", "net_usd"])
        for t in tr: ww.writerow([t["sid"], t["sym"], t["side"], t["sig_t"], t["entry_t"], t["exit_t"], t["reason"], round(t["pips"], 2), round(t["net"], 3)])
    eq, mdd, endbal = daily_equity(tr)
    pairs = {s: {yr: stats([t for t in tr if t["sym"] == s and t["year"] == yr]) for yr in ("2023", "2024")} for s in SYMS}
    summary[sid] = dict(family=c["family"], chosen_variant=vi, params=p, eligible=best is not None, n_variants=len(results),
                        base={yr: res["base"][1][yr] for yr in ("2023", "2024")}, stress={yr: res["stress"][1][yr] for yr in ("2023", "2024")},
                        per_pair=pairs, max_daily_dd_usd=round(mdd, 2), end_balance=round(endbal, 2),
                        n_signals=len(rows), exits={k: sum(1 for t in tr if t["reason"] == k) for k in {t["reason"] for t in tr}},
                        sha256=hashlib.sha256(open(os.path.join(OUT, "signals", f"{sid}.csv"), "rb").read()).hexdigest())
    json.dump(summary, open(os.path.join(OUT, "batch1_summary.json"), "w"), indent=1)
    b = summary[sid]["base"]; s_ = summary[sid]["stress"]
    print(sid, "V%d" % vi, "n23/24", b["2023"]["n"], b["2024"]["n"], "net23/24 base", b["2023"]["net"], b["2024"]["net"],
          "stress", s_["2023"]["net"], s_["2024"]["net"], "t", b["2023"]["t"], b["2024"]["t"], "dd", summary[sid]["max_daily_dd_usd"], "%.0fs" % (time.time() - t0), flush=True)
fh.close()
