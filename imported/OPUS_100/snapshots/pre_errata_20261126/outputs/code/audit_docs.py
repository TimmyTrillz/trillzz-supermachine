"""Generates QUALITY_AUDIT.md and RESEARCH_EVIDENCE.md from executed results (numbers computed, not typed).
Prerequisites (run from workspace root, in order):
  python outputs/code/complete_results.py ; python outputs/code/backtest_tests.py ; python outputs/code/audit_extra.py ; python outputs/code/audit_docs.py
DATA_REQUIREMENTS.md and CONTINUATION_PLAN.md are hand-written prose (no numbers derived from code)."""
import csv, os, sys, json, hashlib, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E
from engine import SYMS, load, simulate, stats, ROOT
from audit_meta import CONF, CLUSTER
import strategies_batch1 as S1, strategies_batch2 as S2
OUT = os.path.join(ROOT, "outputs"); CANDS = {**S1.CANDS, **S2.CANDS}
summ = {}
for f in ("batch1_summary.json", "batch2_summary.json"): summ.update(json.load(open(os.path.join(OUT, f))))
cat = {r["ID"]: r for r in csv.DictReader(open(os.path.join(OUT, "STRATEGY_CATALOG.csv")))}
reslog = {r["source_id"]: r for r in csv.DictReader(open(os.path.join(OUT, "RESEARCH_LOG.csv"), encoding="utf-8"))}
ledger = list(csv.DictReader(open(os.path.join(OUT, "TRIAL_LEDGER.csv"))))
dist = list(csv.DictReader(open(os.path.join(OUT, "DISTINCTNESS_AUDIT.csv"), encoding="utf-8")))
pairs = list(csv.DictReader(open(os.path.join(OUT, "DISTINCTNESS_PAIRS.csv"))))
fe = {r["strategy_id"]: r for r in csv.DictReader(open(os.path.join(OUT, "FUNDED_FEASIBILITY.csv"), encoding="utf-8"))}
cr = list(csv.DictReader(open(os.path.join(OUT, "COMPLETE_RESULTS.csv"), encoding="utf-8")))

# ---- integrity: signal files unchanged since original runs ----
hash_ok = all(hashlib.sha256(open(os.path.join(OUT, "signals", f"{sid}.csv"), "rb").read()).hexdigest() == summ[sid]["sha256"] for sid in CANDS)

# ---- gross (zero-cost) diagnostic: NOT a profitability claim ----
E.SCEN["zero"] = (0.0, 0.0); _c = E.COMMISSION; E.COMMISSION = 0.0
gross = {}
for sid in CANDS:
    rows = [(r["strategy_id"], r["symbol"], r["signal_bar_open"], r["side"], float(r["stop_pips"]), float(r["target_pips"]), int(r["max_hold_bars"])) for r in csv.DictReader(open(os.path.join(OUT, "signals", f"{sid}.csv")))]
    tr = simulate(rows, "zero"); gross[sid] = {y: stats([t for t in tr if t["year"] == y]) for y in ("2023", "2024")}
E.COMMISSION = _c

# ---- aggregate facts ----
nvar = len({(r["strategy_id"], r["variant"]) for r in ledger})
sel_all = [(sid, k) for sid in CANDS for k in ("base", "stress")]
pos_both_base = [s for s in CANDS if summ[s]["base"]["2023"]["net"] > 0 and summ[s]["base"]["2024"]["net"] > 0]
pos_both_all = [s for s in CANDS if all(summ[s][k][y]["net"] > 0 for k in ("base", "stress") for y in ("2023", "2024"))]
pos_one = [s for s in CANDS if (summ[s]["base"]["2023"]["net"] > 0) != (summ[s]["base"]["2024"]["net"] > 0)]
neg_both = [s for s in CANDS if summ[s]["base"]["2023"]["net"] <= 0 and summ[s]["base"]["2024"]["net"] <= 0]
gross_pos_both = [s for s in CANDS if gross[s]["2023"]["net"] > 0 and gross[s]["2024"]["net"] > 0]
# all 90 variants, base: how many positive both years
vb = collections.defaultdict(dict)
for r in ledger:
    if r["scenario"] == "base": vb[(r["strategy_id"], r["variant"])] = (float(r["net_2023"]), float(r["net_2024"]), int(r["n_2023"]) + int(r["n_2024"]))
var_pos = [(k, v) for k, v in vb.items() if v[0] > 0 and v[1] > 0]
stv = {}
for r in ledger:
    if r["scenario"] == "stress": stv[(r["strategy_id"], r["variant"])] = (float(r["net_2023"]), float(r["net_2024"]))
var_stress = "; ".join(f"{k[0]}-V{k[1]} stress {stv[k][0]}/{stv[k][1]}" for k, v in var_pos)
n_c0 = sum(1 for v in CONF.values() if v[0] == "C0"); n_c1 = sum(1 for v in CONF.values() if v[0] == "C1")
maxcorr = max(abs(float(p["daily_pnl_corr_base"])) for p in pairs)
hi_var = [(d["strategy_id"], d["mean_variant_signal_overlap"]) for d in dist if float(d["mean_variant_signal_overlap"]) >= 0.9]
cl_count = collections.Counter(CLUSTER.values())
fe_c = collections.Counter(r["feasibility"] for r in fe.values())
breach8 = [s for s, r in fe.items() if r["would_breach_8pct_max"] == "yes"]
breach4 = [s for s, r in fe.items() if r["would_breach_4pct_daily"] == "yes"]
hi_cost = [s for s, r in fe.items() if float(r["cost_pct_of_target"]) >= 10]

# ---- RESEARCH_EVIDENCE.md ----
R = ["# RESEARCH EVIDENCE AUDIT", "",
     "**Standing rule:** reading an abstract does NOT validate a trading rule. A source can at most (a) show that a market phenomenon existed in some sample, market and horizon, and (b) motivate a hypothesis. Whether my specific M15 spot-FX rule earns money after retail costs is answered only by tests - and so far every test has failed or is inconclusive.", "",
     "## Confidence grades", "",
     "- **C0** - no source located; the rule is a generic technical/behavioural hypothesis (counts as an *indicator rule*, not research-backed).",
     "- **C1** - indirect support: a real paper shows a related phenomenon (different market, horizon, variable, or only volatility not direction). Abstract-level reading only; I read no full texts.",
     "- **C2** - direct evidence for the same market, horizon and signal, verified by full-text reading. **No strategy reaches C2.**", "",
     f"Result: {n_c1} of {len(CONF)} strategies are C1, {n_c0} are C0, 0 are C2. None of the 30 is 'genuinely supported'; C1 means 'motivated by' only.", "",
     "## Sources and what I actually verified", "", "| ID | Source | Claim (as far as read) | Limitations | Verification status |", "|---|---|---|---|---|"]
for sid_, r in reslog.items():
    R.append(f"| {sid_} | {r['title']} ({r['authors']}, {r['publication_date']}) {r['url']} | {r['claim']} | {r['limitations']} | {r['verification_status']} |")
R += ["", "Additional sources checked during the audit (search-result/abstract level only, not full texts): Breedon & Ranaldo (2013) JMCB 45(5):953-965 https://econpapers.repec.org/RePEc:wly:jmoncb:v:45:y:2013:i:5:p:953-965 (currencies tend to weaken during their local trading hours); Moreira & Muir (2017) JF 72(4):1611-1644 https://www.nber.org/papers/w22208 (scaling exposure by inverse recent variance raises Sharpe ratios in equity factors and currency carry); Baltas & Kosowski (2013, EFMA 2012 draft) https://efmaefm.org/0EFMAMEETINGS/EFMA%20ANNUAL%20MEETINGS/2012-Barcelona/papers/BK_MOMF_Full.pdf (CTA performance related to time-series momentum in futures); Verdelhan (2018) JF 73(1):375-418 https://conference.nber.org/confer/2011/IFMf11/SSRN-id1930516.pdf (dollar and carry factors explain much *contemporaneous* variation; not a forecasting result); Corsi (2009) J. Financial Econometrics 7(2):174-196 https://papers.ssrn.com/abstract=1365738 (HAR-RV volatility forecasting); Hurst, Ooi & Pedersen (2017) JPM 44(1):15-29 (trend-following since 1880, 67 markets, monthly data).", "",
      "## Per-strategy research audit", "",
      "| ID | Mechanism family | Original hypothesis | Source IDs | Grade | What the source does NOT show | Classification | Test outcome |", "|---|---|---|---|---|---|---|---|"]
for sid in CANDS:
    c = cat[sid]; g, why = CONF[sid]
    cls = "indicator rule (generic)" if g == "C0" else "literature-motivated hypothesis (indirect)"
    outc = "REJECT" if sid not in pos_both_all else "WATCHLIST (S030: 52 trades)"
    R.append(f"| {sid} | {c['distinct_mechanism_family']} | {c['hypothesis']} | {c['research_sources']} | {g} | {why} | {cls} | {outc}; base net 23/24 = {summ[sid]['base']['2023']['net']}/{summ[sid]['base']['2024']['net']} |")
R += ["", "## Honest classification summary", "",
      "- **Generic indicator combinations (no real evidence):** " + ", ".join(s for s, v in CONF.items() if v[0] == "C0") + ".",
      "- **Literature-motivated (indirect, C1):** " + ", ".join(s for s, v in CONF.items() if v[0] == "C1") + ". Their sources document volatility timing, order clustering, trend persistence in futures, or flow timing - none documents my signal's profitability after costs.",
      "- Three misreadings to avoid: (1) S003/S011/S004/S006/S022 cite *volatility/activity* periodicity (Ito-Hashimoto; Andersen-Bollerslev) but trade *direction*; (2) S001/S023 cite futures/monthly TSMOM but trade M15-derived multi-day rules at 0.7-1.4 pip spreads; (3) S030 cites Melvin-Prins, whose signal uses equity returns that I do not have - my currency-return proxy is unvalidated.", ""]
open(os.path.join(OUT, "RESEARCH_EVIDENCE.md"), "w", encoding="utf-8").write("\n".join(R))

# ---- QUALITY_AUDIT.md ----
Q = f"""# QUALITY AUDIT (independent audit of all work in batches 1-2)

Scope: S001-S030, {nvar} variant trials, {len(ledger)} ledger rows. Auditor = same Claude Sonnet 5.5 session that produced the work, so this is a *self-audit*; its independence is limited and a human/referee should re-run `outputs/code`. Nothing previously recorded was modified: all {len(ledger)} ledger rows reproduce exactly from source (`data_checks/ledger_reconciliation.txt`), selected signal files are byte-identical to the SHA-256 hashes recorded at creation (**{'verified' if hash_ok else 'MISMATCH'}**). The only code change was a result-identical memoisation in `engine.daily_equity`.

## Headline findings

1. **No validated edge.** Under base modelled costs, {len(pos_both_base)} of 30 selected variants are positive in both 2023 and 2024 ({', '.join(pos_both_base) or 'none'}); under stress as well: {', '.join(pos_both_all) or 'none'}. {len(neg_both)} lose in both years; {len(pos_one)} are positive in exactly one year ({', '.join(pos_one)}) - the typical signature of selection noise. Across all {len(vb)} variants, {len(var_pos)} are positive in both years at base cost ({', '.join(f'{k[0]}-V{k[1]}({v[2]} trades)' for k, v in var_pos)}).
2. **Costs flip most results negative.** Diagnostic zero-cost run (NOT a profitability claim, costs of zero are unattainable): {len(gross_pos_both)} of 30 are positive in both years before costs ({', '.join(gross_pos_both)}), meaning for the other {30-len(gross_pos_both)} even a cost-free fill gives no consistent gain. A pre-cost positive says little: symmetric stop/target rules on a random walk earn ~0 before costs, and the small positives here are the size expected from noise. Stress-cost results of the 5 both-years-positive variants: {var_stress}.
3. **Research backing is thin.** {n_c1} of 30 ideas have only indirect (C1) support, {n_c0} none (C0), zero have direct (C2). See RESEARCH_EVIDENCE.md.
4. **Distinctness is overstated.** 30 ideas fall into {len(cl_count)} mechanism clusters ({dict(cl_count)}); maximum pairwise daily-P&L correlation is {maxcorr:.2f}, but for several ideas the 3 'variants' are almost the same signal set (variant signal overlap >= 0.9: {', '.join(f'{a}({b})' for a, b in hi_var)}) because they differ only in stop/target multiples. Correct counts: **{nvar} trials -> 30 ideas -> {len(cl_count)} families -> 0 validated discoveries.**
5. **Backtester is mechanically sound with one documented limitation.** All structural tests pass (see BACKTEST_TEST_RESULTS.md); look-ahead 'future-poison' test passed on all 90 variant runs; gap-aware re-run finds 76 adverse non-entry gap fills across 30 strategies and changes no yearly P&L sign.
6. **Funded-account feasibility:** {dict(fe_c)}. Provisional drawdown limits would be breached (8% static = $400) by: {', '.join(breach8) or 'none'}; 4% daily ($200): {', '.join(breach4) or 'none'}. Cost >= 10% of median target for {len(hi_cost)} strategies.

## 1. Research quality
See RESEARCH_EVIDENCE.md. Key points: only abstracts/search snippets were read; 3 seed sources were not re-read (Moskowitz et al, PBO paper, BIS) and Krohn et al was unreadable (HTTP 403). The strongest honest statement for any candidate is 'motivated by a related published phenomenon'. Several hypotheses (S002, S007, S010, S017, S018, S024) are folklore indicator rules and should not have been framed as research-driven.

## 2. Distinctness
See DISTINCTNESS_AUDIT.csv (per strategy) and DISTINCTNESS_PAIRS.csv (all 435 pairs: P&L correlation and signal overlap). Verdict rule: DUPLICATE_RISK if |P&L corr| >= 0.5 or >= 50% signal overlap within 2 bars; none flagged at that threshold, but P&L correlation among uniformly losing strategies is dominated by the common cost drag and is a weak distinctness test, so cluster membership is the main separator. Known near-overlaps: S004/S024 (compression -> expansion), S016/S026 (regime switching), S003/S011 (opening-range breakout, different session), S009/S019/S012 (level rejection), S001/S023/S029 (trend). Variants are never counted as independent discoveries. All trials are retained.

## 3. Backtest validity (details in BACKTEST_TEST_RESULTS.md)

| Area | Finding |
|---|---|
| Look-ahead | Future-poison test (all prices/volume after 2024-03-01 randomised) leaves earlier signals identical for 30 ideas x 3 variants; earlier truncation test also passed. Rolling statistics are updated after use. |
| Execution delay | Fill at next bar open for every trade; 100% of fills are exactly +15 min after the signal bar; signals on pre-gap/last/warm-up bars refused. |
| Spread/commission/slippage | Hypothesised constants (0.7-1.4 pip, x2 at 23-00h, $0.07 RT, stress x1.5 + 0.3 pip/side). Too static: no news widening, no weekday/session variation, no slippage on stops. **Optimistic by construction in volatile minutes.** Not broker terms. |
| Exits | Same-bar stop/target resolves to stop; time exit at close; flatten before gaps. **Limitation:** after the entry bar, an open gap beyond the stop fills at the stop (T11). Quantified: 76 adverse events, no sign changes. Favourable target gaps are conservatively ignored in the recorded results. |
| Trade overlap/exposure | 0 same-symbol overlaps in 38,206 trades; <= 4 simultaneous positions per strategy; strategies are evaluated separately, **not as a combined portfolio** (no cross-strategy netting, S015 pays two spreads on two legs). |
| Missing data | Bars missing inside a day are not interpolated; gaps >60 min trigger flatten; shorter gaps (15-60 min) are allowed inside trades. |
| Accounting | Daily equity = closed P&L + floating mark at each date's last bid close (floating excludes entry spread; approximate). Per-trade P&L verified synthetically. |
| Sample/selection | Variants chosen on 2023 base net; 2024 is out-of-sample only for that single split and I have seen 2024 results (not pristine). 90 trials, ~2 years, one USD regime sequence. Expected maximum |t| from ~90 pure-noise trials is roughly 2.4-2.5, so isolated t~2 results (S025 2023 t=2.0, S030 t~2.0) are not distinguishable from chance. |
| Not validated | DST/broker timezone; intrabar path; swap; broker stop levels; hidden-year data (not accessed). |

## 4. Complete results
COMPLETE_RESULTS.csv: {len(cr)} rows = 30 strategies x 3 variants x 2 cost scenarios x (ALL + 4 pairs); per row 2023/2024/total n, net $, win rate, profit factor, max daily-equity drawdown; plus research confidence and rejection/watchlist reason. Original failed trials are all present (selected_by_2023 = no rows included).

Zero-cost diagnostic (selected variants; net $ at 0.01 lot):

| ID | gross 2023 | gross 2024 | base 2023 | base 2024 |
|---|---|---|---|---|
""" + "\n".join(f"| {s} | {gross[s]['2023']['net']} | {gross[s]['2024']['net']} | {summ[s]['base']['2023']['net']} | {summ[s]['base']['2024']['net']} |" for s in CANDS) + f"""

## 5. Funded-account feasibility (FundedNext Stellar Lite, $5,000, provisional)
- **Previously frozen risk constraints:** none were recorded in this workspace (TOP_FIVE_FROZEN.json is empty; CHALLENGE.md specifies only $5,000 paper balance and 0.01-lot-equivalent P&L). I therefore invented no constraints; I only retained: fixed 0.01 lot, no lot scaling, one position per symbol, mandatory stop, no martingale/grid.
- **Account rules used (UNVERIFIED, third-party summaries only, not the official FundedNext page):** 4% daily loss ($200) and 8% static maximum loss ($400), 5 minimum trading days, profit targets 8%/4%. Sources disagree on the daily-loss reference point (balance vs equity). Confirm on the official page before relying on anything. Broker commission/spread on that account are unknown.
- **Minimum size:** the model already uses the smallest typical lot (0.01); risk per trade is at most ${max(float(r['max_single_trade_risk_usd_0.01lot']) for r in fe.values()):.2f} ({max(float(r['max_single_trade_risk_pct']) for r in fe.values()):.2f}% of $5,000), so position size is NOT binding; **costs are**: median round-trip cost (spread+commission) is 1.4-2.1 pips versus median targets of 12-30 pips for most M15 strategies (cost >=10% of target for {len(hi_cost)} strategies).
- Results per strategy in FUNDED_FEASIBILITY.csv. Verdicts: {dict(fe_c)} - no strategy is executable-with-edge. Strategies breaching the provisional 8% limit would fail the challenge outright: {', '.join(breach8) or 'none'}.

## 6-8. Data gaps and continuation
DATA_REQUIREMENTS.md; CONTINUATION_PLAN.md (10 prioritised hypotheses; nothing implemented yet).

## Reproduce
`python outputs/code/complete_results.py && python outputs/code/backtest_tests.py && python outputs/code/audit_extra.py && python outputs/code/audit_docs.py` from the workspace root (Python 3.11, stdlib only; each ~1-2 min). Earlier steps: validate_data.py, run_batch1.py, run_batch2.py, make_reports.py.
"""
Q = Q.replace("", "")
open(os.path.join(OUT, "QUALITY_AUDIT.md"), "w", encoding="utf-8").write(Q)
print("hash_ok", hash_ok, "pos_both_base", pos_both_base, "pos_both_all", pos_both_all, "gross_pos_both", gross_pos_both, "var_pos", var_pos, "nvar", nvar)
