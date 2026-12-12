# Project status — updated 2026-12-12 13:44 UTC

**Goal:** a bot that passes the $5K FundedNext Stellar Lite challenge (P1 +$400, P2 +$200, $200 daily loss limit, $4,600 floor, no time limit), free data only.
**Overall:** ~72,000 variants tested across three lanes, **0 validated winners**. Nothing trades live.

**12:18 UTC redirect:** the owner shared an outside (ChatGPT) review. Each lane got a new focus, listed below. Every result must now report: net after costs, max drawdown, trades a month, pass-both odds, breach odds, inactivity-fail odds, median days to funded, and expected return after fees.

**Owner rule (13:41 UTC): FOREX ONLY. No stocks, indices, gold or crypto.** (Replaces the 12:51 "no crypto, forex first" rule.) Stock, index and crypto results below are kept as history only.

**13:00 UTC: owner directive TB-EXEC-002** (`DIRECTIVES/TB-EXEC-002.md`) sets the roles and the mandatory metrics (`REPORTING_STANDARD.md`). Objectives: after-cost profit, pass both phases, first payout within 14 calendar days, net cash after fees, long-term survival.

**13:22 UTC: owner directive TB-EXEC-003** (`DIRECTIVES/TB-EXEC-003.md`) after ChatGPT's V3 review (`REVIEW/TB04-V3/`, decision HOLD). Headline verdicts now live in `CENTRAL_REGISTER.md`. New asks: A delivers Simulator V4 fixing V3-01 (count each trading date once for the 3-day reward) and V3-02 (time-stamped floating equity, no future MAE), keeps V3, separates strict / exemption / maintenance-trade inactivity scenarios; B finishes the frozen unseen-stock test, then a new FX idea if rejected; C continues C10 (FX liquidity-shock reversal, Asian session); D integrates V4, models maintenance trades with full costs vs none, and reconciles A's 6.33% vs D's 11.5% one-year figures on identical assumptions.

Roles (one job each, from 13:41 UTC):
- **A** — simulator, FX execution costs and scoring (title "Search A: simulator audit and trend/carry"): Simulator V4 (V3-01, V3-02), realistic FX costs, scores all candidates.
- **B** — FX intraday ("Search B: FX intraday"): stock gap work closed.
- **C** — multi-day FX ("Search C: multi-day FX").
- **D** — FX portfolio and bot engineering ("Search D: combined portfolio and bot engineering").
- **ChatGPT** — independent review (TB04). Latest package `REVIEW/TB04-V3/`: HOLD.


## Search A — simulator, FX execution costs and scoring
- **Previous role (TB-EXEC-002, before forex-only):** fix TB04 diagnostics, investigate Monday exclusions, recalc candidates, continue distinct trend/carry. Preserve V2.
- **Done since TB-EXEC-002 (13:05):** reward cycle anchored to first funded trade with its own clock; MAE counted in floating, daily and total equity loss; trading-day rule is a setting (default: stricter reading); eligibility/request/approval/receipt recorded separately (approval and receipt = unknown); all 3 reward options modelled (standard 80%, 3-day 60%, on-demand 90%). All 5 ChatGPT TB04 probes now pass; 20 tests. Monday-exclusion check on lane A: none (missing Mondays are real US holidays). EA shell and risk engine handed to Search D.
- **Now:** recalculating every candidate with the mandatory report table (V2 kept for comparison). **Next:** publish code, hashes and decision log to `EVIDENCE/A/`.
- **Earlier (simulator v2, 12:45):** fixed the 6 flaws from the 12:18 review; v2 near-miss scores show pace, not breaches, is the problem (1-year pass <=6% for every candidate). Old C2 breach jump $25->$37.50 was a v1 artefact.
- **Research record:** batches 1-17 (~66,000+ variants), 0 validated. Batch 16 crypto out-of-universe trend NO-GO (lost to always-long control); batch 17 weekly FX carry/momentum/value composite NO-GO. FX daily/weekly considered exhausted.

## Search B — FX intraday
- **Role (13:41):** intraday FX edges only. The stock gap-continuation work below is CLOSED under the forex-only rule (history kept).
- **Previous role (TB-EXEC-002, before forex-only):** Monday root cause, frozen unseen-stock validation, executable prices, delayed entry, broad-market vs FundedNext-tradable kept separate; reject if prereg criteria fail; holdout stays sealed.
- **Monday root cause (13:02, `strategy-research/higher-risk/results/B9_MONDAY_ROOT_CAUSE_20261212.md`):** an FX rule skipping the first 4 h after the Sunday open also skipped every Monday and post-holiday day on stocks: 6,183 of 28,645 stock days (22%). Those days were mostly losers (Monday 2-day trades -0.3 to -0.7 R). Restored, the best version falls from +0.19 R to +0.03 R a trade. Every affected experiment rerun: none validates.
- **Also:** FX batches 16-17 (month-end London fix, Tokyo fix): 0 passers.
- **Now:** MT5 on the laptop exporting 82 S&P 100 stocks (unseen). **Next:** frozen unseen-stock test (base, stress, open-cost, late entry, top-winner and top-name removal), then the full reporting table; reject if it fails.

## Search C — multi-day FX
- **Role (13:41):** FX edges held over days. Its earlier high-frequency FX work (C10) is listed below.
- **Previous role (TB-EXEC-002, before forex-only):** distinct higher-frequency edges with an economic story: vol-regime transitions, overnight vs intraday, cross-market transmission, liquidity recovery after abnormal moves (crypto sessions SKIPPED by owner 13:01). FX first. No recycled M80/M36/month-end.
- **Done:** reran B's Monday-bug stock batches (B6, B8, B10-B13, B15): 0 validated, conclusions unchanged. Pre-registered C10 (FX liquidity-shock reversal + Asia-session decomposition, 40 variants) after a registry overlap check.
- **Now (13:09):** C10 on 17 FX pairs 2010-2024, 36 of 40 done: every variant gross ~0, net about -0.1 R. **Next:** cross-market transmission (index moves into FX intraday).
- **Earlier results:** C1 always-long index NO-GO; EMOM FAIL; C3 month-end NO-GO; C4 crypto funding NO-GO; C5 payoff structure NO-GO; C6 M80 rebuild NO-GO; C7 M36 macro surprise NO-GO (news priced within minutes); C9 VIX regime -> FX NO-GO. C8 independent re-implementation exposed B's Monday bug.

## Search D — FX portfolio and bot engineering
- **Role (13:41):** combine qualifying FX components only; stock/index components (K1, K2, K3, E1) are out of scope.
- **Previous role (TB-EXEC-002, before forex-only):** portfolio engine, marginal contribution, correlated losses, controls, central risk allocation, duplicate-order prevention, restart/state tests, inactivity costs. No martingale or risk escalation.
- **D1 combination (K1 gap follow + E1 pre-FOMC + K2 PEAD + K3 US13 breakout): REJECTED.** 11.5% 1-year pass vs 16.7% for a plain always-long control: it hides drift. Component correlations ~0.
- **D2 sizing grid (12 rules):** the guard keeps breaches ~0, but sizing can't fix slow streams; expected net after fee negative.
- **TB-EXEC-002 table** (`thread-d/D1_D2_RESULT_20261212.md`, `results/D_REPORT_TBEXEC002.csv`): keep-alive (~$0.25/trade) removes 9-60% of inactivity fails at no pass cost; first payout within 14 days = 0% for all.
- **Bot engineering:** risk engine spec v0.1 (`thread-d/RISK_ENGINE_SPEC_v0.1.md`); took over A's MT5 paper EA shell; EA v0.11 adds duplicate-order prevention (signal IDs) and restart-safe state, 8 Python tests pass, compiled on the laptop (0 errors). Not run yet; no live orders possible.
- **Next:** FX-first rebuild once any FX component is positive (none today); re-run on new components from A, B, C as they qualify.

- **13:50 UTC, TB-EXEC-003 + owner "forex only" (13:41):** stock components dropped from the bot; D waits for qualifying FX components. `thread-d/D3_D4_RESULT_20261212.md`:
  - Reconciliation on shared sim **v4**, same settings, 10 seeds x 1,000: A's best near-miss 6.5% (A reported 6.33%), D1 11.4% (D reported 11.5%), always-long control 17.4%. Both numbers are right; one is a single component, the other a portfolio. A's 25% breach was the v3 MAE-at-entry defect (5.9% on v4). Paired replay of 24 monthly starts: 7/24, 4/24, 5/24. Seed spread ~±2 pts. Combiner duplicate-row bug fixed (D1 changed ≤0.1 pt).
  - Maintenance trades priced (EURUSD 0.01, $0.30-0.60 + price noise, 5-30% failed attempts, 45-day trigger): inactivity failures drop from 9-52% to 0% for under $1/yr; pass odds unchanged (noise). Compared with no maintenance and with a hypothetical exemption.

## Key lessons
- Price-only FX/index/metal rules (daily and intraday) have ~zero gross edge at retail cost.
- MT5 `spread_points` is the bar's minimum spread: Sunday-open and rollover fills look falsely cheap (killed several "winners").
- Low-frequency edges need ~100+ trades/yr or several stacked uncorrelated edges to pass in reasonable time; the 60-day inactivity rule needs a keep-alive trade.
- Full log: `memory/strategy-learnings.md`; thread C details: `memory/thread-c-avenues.md`.
