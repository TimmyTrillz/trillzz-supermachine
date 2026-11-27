---
name: trillzz-gate
description: Power-first gate for any new TRILLZZ FX hypothesis. Use BEFORE testing, freezing or computing returns for any new strategy idea, mechanism, gate or parameter set in a TRILLZZ project - checks the shared mechanism registry and DO_NOT_RETEST, computes the minimum detectable edge against costs, writes the preregistration and seals it by SHA-256. Triggers on "test this idea", "new hypothesis", "gate", "preregister", "seal", "try strategy X".
---

# TRILLZZ gate: kill bad ideas before they cost anything

Order is fixed. Do not compute any number from the new test's returns until step 5 is done.

## 1. Registry lookup (stop early)
Run:
```
python -I ~/.claude/skills/trillzz-gate/scripts/registry_lookup.py <keyword> [<keyword> ...]
```
It searches `C:/Users/joshp/Downloads/TRILLZZ_SHARED_REGISTRY/` (MECHANISMS.csv, DO_NOT_RETEST.csv, SHARED_REGISTRY.csv).
- Mechanism in DO_NOT_RETEST -> **STOP**. Tell the owner which tests closed it. A new parameter set, pair or
  timeframe on the same economic mechanism is not a new idea.
- BLOCKED by data -> name the missing data; stop unless the owner approves getting it.
- Not found -> it gets the next master ID (M61+). Say so explicitly.

## 2. Mechanism statement (one paragraph, plain English)
Who is forced to trade, when, why the price impact should persist, and the citation (paper read this session or
"not read"). If you cannot name a flow or risk premium, it is an indicator idea: say so and stop.

## 3. Power and cost (unconditional quantities only)
Compute WITHOUT combining any signal with a future return:
- `N_eff` = independent events in the allowed sample (2010-2024 MT5, time-of-day work 2015-2024 only;
  correct for overlap and cross-pair correlation).
- `RMS` = root-mean-square of the holding-window return in pips.
- `cost` = round-trip cost in pips from the `trillzz-costs` skill (C14 commission, conservative spread, slippage).
- `K` = z(alpha one-sided) + 0.84, alpha = 0.05 / (project-wide hypotheses tested so far). With ~25 tested, K = 3.72.
  Recount from the registry each time; K only goes up.
- `MDE` = K * RMS / sqrt(N_eff).
- **Pass:** MDE + cost <= 0.15 * RMS (per-trade Sharpe ceiling a realistic flow edge can reach), AND the
  literature effect size >= MDE + cost.
- Also report `cost / RMS`. Above ~0.25 the horizon is too short; suggest a longer horizon of the SAME mechanism.

## 4. Account feasibility (owner's limits, never relax)
Name the policy in the preregistration:
- **OWNER_2026_11_27** (default for everything new, owner-approved 2026-11-27; `risk/RISK_POLICY.md` and
  `risk/risk_policy.json` in the GitHub repo): $25 risk/trade incl. stressed costs, $50 aggregate open risk, $100
  daily incl. floating, $4,700 equity floor, $10,000 gross notional, $1,250 margin, 0.01/0.01 lot (assumption).
  Trades that don't fit at the minimum lot are skipped and logged `size_infeasible`.
- The policies below are **historical labels only** (for reading old results; never for new tests):
- **P0**: $1,000 notional cap, $12.50 risk/trade, $50 daily, $150 overall.
- **SLEEVE_C** (holds >= 5 trading days only): $50/trade, at most 3 open ($150 at risk), $100 daily, $300 overall,
  $5,000 notional, 0.01 lot, take-profit >= 3R (default 4R), max hold set in advance. Load it with
  `fxlab.risk_policies.get_policy("SLEEVE_C")`, which refuses if the seal no longer matches.
Floating equity is marked at bar extremes.
Estimate: share of trades whose natural stop exceeds $25 at 0.01 lot; swap cost over the hold (Wed x3);
expected $/yr at the literature edge. If the edge is real but the policy makes it worth < $50/yr, say so plainly:
that is an owner decision, not a research pass. A reward:risk ratio (3R/4R) never creates an edge by itself; judge
the mechanism, not the ratio.

## 5. Preregister and seal
Write `outputs/<round>/<NAME>_PREREGISTRATION.md` with: date, model ID, data and exact sample, frozen costs, K and
alpha, pass rule, what is computed, what is deliberately NOT computed, and "thresholds are not changed after the numbers
are seen". Then:
```
python -I ~/.claude/skills/trillzz-gate/scripts/seal.py outputs/<round>/<NAME>_PREREGISTRATION.md
```
It writes `<NAME>_SEAL_SHA256.txt` next to it and refuses to overwrite an existing seal. The gate script must
re-hash the preregistration and refuse on mismatch (see `src/mt5_expanded_gates.py::check_seal`).

## 6. Run and decide
- FAIL -> mechanism closed at this horizon; record it; no returns inspected; no rescue variants.
- PASS -> exactly ONE hypothesis may be frozen (strategy spec + signal file) before any return is looked at.
- Any post-seal change is an amendment (RA1, RA2...) disclosed in the report, never a silent edit.

## 7. Record
Append to `outputs/TRIAL_LEDGER.csv`, then use `trillzz-closeout` (it rebuilds the shared registry).
