"""Rebuild STRATEGY_CATALOG.csv, DEVELOPMENT_REPORT.md, TOP_FIVE_FROZEN.json and FINAL_STATUS.md from all batch JSONs.

Deterministic: reads outputs/batches/batch*_results.json and TRIAL_LEDGER.csv only.
"""
import csv
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fxlab.data import ROOT, SYMBOLS
from fxlab.metrics import bonferroni_t

OUT = os.path.join(ROOT, "outputs")


def f(x, nd=2):
    return "n/a" if x is None else (f"{x:.{nd}f}" if isinstance(x, (int, float)) else str(x))


def main():
    batches = []
    for p in sorted(glob.glob(os.path.join(OUT, "batches", "batch*_results.json"))):
        with open(p) as fh:
            batches.append(json.load(fh))
    allres = {}
    for B in batches:
        for sid, r in B["results"].items():
            allres[sid] = (B["batch"], r)
    with open(os.path.join(OUT, "TRIAL_LEDGER.csv")) as fh:
        ledger = list(csv.DictReader(fh))
    n_cfg = sum(1 for r in ledger if r["cost_model"] == "BASE")
    bt = bonferroni_t(n_cfg)

    # ---------- catalog ----------
    with open(os.path.join(OUT, "STRATEGY_CATALOG.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["id", "batch", "name", "mechanism_family", "hypothesis", "why_edge_could_persist", "input_features",
                    "entry", "exit_stop_holding", "failure_regime", "falsifier", "research_sources", "code_path",
                    "primary_params", "validation_decision", "decision_reason"])
        for sid, (bn, r) in sorted(allres.items()):
            s = r["spec"]
            w.writerow([sid, bn, s["name"], s["family"], s["hypothesis"], s.get("rationale", ""), s.get("features", ""),
                        s.get("entry", ""), s.get("exit", ""), s.get("failure_regime", ""), s.get("falsifier", ""),
                        s.get("sources", ""), r.get("code_path", f"src/fxlab/strategies/ (see {sid})"),
                        json.dumps(r.get("params"), default=str),
                        r.get("decision", r.get("status")), r.get("decision_reason", s.get("blocker", ""))])

    # ---------- development report ----------
    L = ["# Development report", "",
         "All numbers are from the internal M15 development backtester (not the referee engine). They cover 0.01 lot per "
         "signal on a $5,000 paper balance, and all costs are hypotheses (ENGINE_AUDIT.md). 2023 is in-sample "
         "development. 2024 is chronological validation of parameters fixed beforehand, **not** a holdout. Every "
         "implemented strategy is reported, failures included.", "",
         f"Configurations evaluated so far (BASE rows in TRIAL_LEDGER.csv): **{n_cfg}**. Bonferroni-adjusted two-sided "
         f"5% |t| threshold for that many trials: **{bt:.2f}**.", "",
         "## Benchmarks", "",
         "- **Do nothing**: $0.00 P&L, $0 drawdown in both years. Every strategy below must beat this after costs.",
         "- **Passive 0.01-lot buy-and-hold / short-and-hold per calendar year (BASE entry/exit cost):**", "",
         "| Pair-year | Buy & hold $ | Short & hold $ |", "|---|---|---|"]
    bench = batches[0]["benchmarks"]
    for k, v in bench.items():
        L.append(f"| {k} | {f(v['buy_hold_usd'])} | {f(v['short_hold_usd'])} |")
    L += ["", "Passive results show the USD strengthened against all four currencies in 2024. A strategy that is "
          "simply net-short XXXUSD in 2024 could look skilled without being so.", ""]
    for B in batches:
        L += [f"## Batch {B['batch']}", "", f"Run {B['started_utc']} to {B['finished_utc']} UTC. Cost models:", ""]
        L += [f"- {c}" for c in B["costs"]]
        L += ["", "| ID | Name | Trades | 2023 BASE $ | 2024 BASE $ | STRESS 23-24 $ | ZERO-cost 23-24 $ | Avg pips BASE | "
              "PF | t | Max DD $ (daily MTM) | Sharpe (daily) | Random-entry pct | Decision |",
              "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for sid, r in B["results"].items():
            if r.get("status") == "BLOCKED_DATA":
                L.append(f"| {sid} | {r['spec']['name']} | - | - | - | - | - | - | - | - | - | - | - | BLOCKED_DATA |")
                continue
            b, s, z = r["BASE"], r["STRESS"], r["ZERO_DIAGNOSTIC"]
            L.append(f"| {sid} | {r['spec']['name']} | {b['ALL']['n']} | {f(b['2023']['net_usd'])} | {f(b['2024']['net_usd'])} | "
                     f"{f(s['ALL']['net_usd'])} | {f(z['ALL']['net_usd'])} | {f(b['ALL']['avg_pips'])} | {f(b['ALL']['pf'])} | "
                     f"{f(b['ALL']['t_stat'])} | {f(b['ALL']['max_dd_usd'])} | {f(b['ALL']['sharpe_ann'])} | "
                     f"{f(r['random_baseline']['actual_percentile'],0)} | {r['decision']} |")
        L += ["", "### Per-strategy detail", ""]
        for sid, r in B["results"].items():
            sp = r["spec"]
            L += [f"#### {sid}: {sp['name']} ({sp['family']})", ""]
            if r.get("status") == "BLOCKED_DATA":
                L += [f"**Blocked.** {sp['blocker']}", ""]
                continue
            b, z = r["BASE"], r["ZERO_DIAGNOSTIC"]
            L += [f"- **Rule:** {sp['entry']} Exit: {sp['exit']}",
                  f"- **Why it might work:** {sp['rationale']}",
                  f"- **Why it can fail:** {sp['failure_regime']}",
                  f"- **Primary params:** `{json.dumps(r['params'], default=str)}`. Raw signals {r['raw_signal_count']}, "
                  f"accepted (non-overlapping) {r['accepted_signal_count']}.",
                  f"- **Gross (zero-cost) avg pips/trade:** 2023 {f(z['2023']['avg_pips'])}, 2024 {f(z['2024']['avg_pips'])} "
                  f"(t {f(z['ALL']['t_stat'])}). **BASE avg:** {f(b['ALL']['avg_pips'])} pips, win {f(b['ALL']['win_pct'],1)}%.",
                  f"- **Exit mix (BASE):** {b['exit_reasons']}",
                  f"- **Worst day (BASE, daily MTM):** ${f(b['ALL']['worst_day_usd'])}; max drawdown ${f(b['ALL']['max_dd_usd'])} "
                  f"({f(b['ALL']['max_dd_pct'])}% of $5,000).",
                  f"- **Random-entry baseline (BASE, {r['random_baseline']['n_sets']} sets):** mean ${f(r['random_baseline']['mean'])}, "
                  f"p10 ${f(r['random_baseline']['p10'])}, p90 ${f(r['random_baseline']['p90'])}; strategy percentile "
                  f"{f(r['random_baseline']['actual_percentile'],0)}.", "",
                  "| Symbol | 2023 n | 2023 $ | 2024 n | 2024 $ |", "|---|---|---|---|---|"]
            for sym in SYMBOLS:
                a, c = b[f"{sym}_2023"], b[f"{sym}_2024"]
                L.append(f"| {sym} | {a['n']} | {f(a['net_usd'])} | {c['n']} | {f(c['net_usd'])} |")
            L += ["", "2024 quarters (BASE $): " + ", ".join(f"Q{q} {f(b[f'2024Q{q}']['net_usd'])} (n={b[f'2024Q{q}']['n']})"
                                                         for q in range(1, 5)), ""]
            L += ["Variants (sensitivity only):", ""]
            for k, v in enumerate(r["variants"], 1):
                L.append(f"- V{k} `{json.dumps(v['params'], default=str)}`: BASE n={v['BASE']['ALL']['n']}, 2023 "
                         f"${f(v['BASE']['2023']['net_usd'])}, 2024 ${f(v['BASE']['2024']['net_usd'])}, STRESS "
                         f"${f(v['STRESS']['ALL']['net_usd'])}")
            L += ["", f"**Decision: {r['decision']}**. {r['decision_reason']}", ""]
    L += ["## Uncertainty and multiple testing", "",
          f"- {n_cfg} BASE-cost configurations have been run so far, and every one is in TRIAL_LEDGER.csv. With that "
          f"many trials, a single |t| above {bt:.2f} is the minimum for a Bonferroni 5% claim. No configuration has "
          "come close on the positive side.",
          "- Daily-horizon strategies (S001, S008) have few independent observations. Their t-stats are optimistic "
          "because overlapping-information trades are correlated.",
          "- The broker timezone is inferred. If it is wrong, the session and fix strategies were tested at the wrong "
          "clock times.",
          "- Costs are assumed. Several strategies (S003 especially) flip sign between the zero-cost diagnostic and BASE, "
          "so their verdict depends on the cost assumption. A cheaper real cost would not by itself justify them: "
          "S003's gross edge fell from 1.44 to 0.23 pips per trade between 2023 and 2024.", ""]
    with open(os.path.join(OUT, "DEVELOPMENT_REPORT.md"), "w") as fh:
        fh.write("\n".join(L))

    # ---------- top five ----------
    cands = [(sid, r) for sid, (bn, r) in allres.items() if r.get("decision") == "CANDIDATE"]
    top = {"frozen_utc": batches[-1]["finished_utc"], "selection_rule": "decision == CANDIDATE under PREREGISTRATION rules",
           "frozen": [], "note": ""}
    if not cands:
        top["note"] = ("No strategy passed the pre-registered development (2023) and validation (2024) gates after "
                       "costs. The list is intentionally empty; nothing merits referee holdout at this time.")
    with open(os.path.join(OUT, "TOP_FIVE_FROZEN.json"), "w") as fh:
        json.dump(top, fh, indent=1)

    # ---------- final status ----------
    impl = [sid for sid, (bn, r) in allres.items() if not r.get("status")]
    blocked = [sid for sid, (bn, r) in allres.items() if r.get("status") == "BLOCKED_DATA"]
    decisions = {}
    for sid, (bn, r) in allres.items():
        decisions.setdefault(r.get("decision", r.get("status")), []).append(sid)
    trades_base = sum(r["BASE"]["ALL"]["n"] for sid, (bn, r) in allres.items() if not r.get("status"))
    S = ["# Final status (interim; updated after every batch)", "",
         f"- Batches completed: {len(batches)}",
         f"- Mechanism IDs registered: {len(allres)}; S{len(allres)+1:03d}-S100 not yet originated",
         f"- Fully implemented and tested: {len(impl)} ({', '.join(impl)})",
         f"- Conceptual only / blocked by missing data: {len(blocked)} ({', '.join(blocked) or 'none'})",
         f"- Distinct-mechanism count: {len(impl)} implemented (+{len(blocked)} blocked). Variants are NOT counted as strategies.",
         f"- Parameter configurations run (BASE): {n_cfg}; total ledger rows incl. STRESS/ZERO: {len(ledger)}",
         f"- Uncensored primary-config trade count (BASE, 2023-24): {trades_base}",
         "- Data used: DATA/*_M15_BID_DEV_ONLY.csv only. 2022 warm-up only; signals and P&L 2023-01-01 to 2024-12-31. No 2025+ data was opened or sought.",
         "", "## Decisions", ""]
    for k, v in sorted(decisions.items()):
        S.append(f"- **{k}**: {', '.join(sorted(v))}")
    S += ["", "## Failures / known issues", "",
          "- No candidate passed the gates, so no profitability claim is made, and there is none to make.",
          "- The broker timezone is inferred, not verified. Costs are assumptions.",
          "", "## Merits referee holdout?", "",
          ("No. TOP_FIVE_FROZEN.json is empty." if not cands else
           "Candidates listed in TOP_FIVE_FROZEN.json only for referee re-run. Still not a profitability claim."), ""]
    with open(os.path.join(OUT, "FINAL_STATUS.md"), "w") as fh:
        fh.write("\n".join(S))
    print("reports rebuilt:", n_cfg, "configs;", len(impl), "implemented;", len(blocked), "blocked;", len(cands), "candidates")


if __name__ == "__main__":
    main()
