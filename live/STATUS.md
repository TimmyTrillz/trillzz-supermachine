# Project status — updated 2026-12-12 15:52 UTC

**Goal:** a bot that passes the $5K FundedNext Stellar Lite challenge (P1 +$400, P2 +$200, $200 daily loss limit, $4,600 floor, no time limit), free data only.
**Overall:** ~73,000 variants tested across three lanes, **0 validated winners**. Nothing trades live.

**12:18 UTC redirect:** the owner shared an outside (ChatGPT) review. Each lane got a new focus, listed below. Every result must now report: net after costs, max drawdown, trades a month, pass-both odds, breach odds, inactivity-fail odds, median days to funded, and expected return after fees.

**Owner rule (13:41 UTC): FOREX ONLY. No stocks, indices, gold or crypto.** (Replaces the 12:51 "no crypto, forex first" rule.) Stock, index and crypto results below are kept as history only.

**13:00 UTC: owner directive TB-EXEC-002** (`DIRECTIVES/TB-EXEC-002.md`) sets the roles and the mandatory metrics (`REPORTING_STANDARD.md`). Objectives: after-cost profit, pass both phases, first payout within 14 calendar days, net cash after fees, long-term survival.

**13:22 UTC: owner directive TB-EXEC-003** (`DIRECTIVES/TB-EXEC-003.md`) after ChatGPT's V3 review (`REVIEW/TB04-V3/`, decision HOLD). Headline verdicts now live in `CENTRAL_REGISTER.md`. New asks: A delivers Simulator V4 fixing V3-01 (count each trading date once for the 3-day reward) and V3-02 (time-stamped floating equity, no future MAE), keeps V3, separates strict / exemption / maintenance-trade inactivity scenarios; B finishes the frozen unseen-stock test, then a new FX idea if rejected; C continues C10 (FX liquidity-shock reversal, Asian session); D integrates V4, models maintenance trades with full costs vs none, and reconciles A's 6.33% vs D's 11.5% one-year figures on identical assumptions.

**15:50 UTC: owner directive TB-EXEC-004** (`DIRECTIVES/TB-EXEC-004.md`). ChatGPT closed the USDJPY F8 opening-range lead (six failures), confirmed V4 (31 tests) and the V3-01/V3-02 fixes, and found zero deployment-qualified FX strategies. New asks: A fixes the optimistic commission tier, adds time-stamped pip-value conversion for non-USD quote currencies, splits spread / slippage / commission / swap, checks which old decisions are sensitive, verifies Tuesday's tick-spread collection, and builds the forward dashboard (`FORWARD_DASHBOARD.md`) for the 7 frozen forward candidates. B: relative currency reactions after central-bank decisions, delayed cross-currency adjustment, multi-day reversal after currency-specific shocks, factor residuals. C: a mechanism-level exhaustion register (`EXHAUSTION_REGISTER.md`) before any more parameter searches. D: fail closed on missing cost inputs, account-wide and correlated-currency exposure limits, restart/disconnect/duplicate tests, reconcile the 7 forward candidates. Objectives kept separate: long-run profit, challenge completion, funded survival, first payout within 14 days.

Roles (one job each; forex only):
- **A** "Search A: simulator and FX costs" — Simulator V4, realistic FX execution costs, scoring.
- **B** "Search B: FX mean reversion and central-bank events" — 2-10 day FX mean reversion; multi-day moves after non-US central-bank decisions.
- **C** "Search C: multi-day FX" — other multi-day FX: rate-differential dynamics, flows, positioning, cross-asset signals into FX.
- **D** "Search D: combined portfolio and bot engineering" — FX portfolio and paper-only EA.
- **ChatGPT** — independent review (TB04). Latest package `REVIEW/TB04-V3/`: HOLD.

Note: A and B paused at 14:08 UTC on a usage limit that resets about 15:20 UTC; they resume on their own. C and D finished their current work and are waiting for qualifying FX components.

## Search A — simulator and FX costs
- **Simulator V4 delivered (13:35, `shared/SIM_AUDIT_V4_20261212.md`, V3 archived):** V3-01 fixed (one day-end per server date); V3-02 fixed (floating equity only from time-stamped observations; lifetime MAE kept as a separate stress bound; censoring reported; equity `unknown` without observations). Inactivity scenarios split: strict / exempt / maintenance (with cost and failure rate). 30 tests. Awaiting ChatGPT's independent check.
- **V4 rescore ($37.50, /300 starts):** US13 breakout N200 3-year strict 24, exempt 154, maintenance 151; best strict 3-year 113 (weekly momentum max2); best 1-year 20. Reward eligible within 14 days: 0 everywhere. All stock-based, so out of scope under forex-only. Evidence: `shared/NEARMISS_CHALLENGE_SCORES_V4.csv`, start-level outcomes, `EVIDENCE/A/`.
- **FX cost review (14:15, `shared/costs/FX_COST_REVIEW_20261212.md`):** FundedNext Lite = raw spread + $7/side. New tiers for EURUSD round trip: low 0.8 / base 1.9 / stress 3.35 pips, plus signed swap. Repricing old FX batches at the new base cost revived nothing (gross ~0). One lead: F8 USDJPY long opening-range breakout (low tier V t 1.9-2.6, D t < 2).
- **Batch 18:** continuous vol-targeted FX trend/carry portfolio, 24 variants, 0 pass. FX trend/carry exhausted in discrete and continuous form.
- **USDJPY opening-range lead: CLOSED** by ChatGPT (TB-EXEC-004, six failures against frozen criteria).
- **Next (TB-EXEC-004):** commission tier fix, pip-value conversion, cost split, sensitivity list, forward dashboard; tick-spread export Tue 15 Dec 08:00 UTC.

## Search B — FX mean reversion and central-bank events
- Stock gap work CLOSED under forex-only (`higher-risk/results/B9_STOCK_GAP_CLOSURE_20261212.md`; holdout sealed). Monday root cause: 6,183 excluded stock days (5,311 Mondays, 872 post-holiday).
- **FX intraday batches 18-23** (holiday liquidity, session-range breakouts, London-fix USD pattern, ML meta-labelling, news straddle, news-conditional reversal): 0 passers. Lead B-NM6: following big moves on US news days, ~0 in 2010-17 but +0.13..+0.30 R in 2018-24 (~15 trades/yr).
- **Batch 24** (follow non-US central-bank decisions, official rate data): 30 variants, 0 passers. Near-miss B-NM7: hike -> buy / cut -> sell, 10-day hold, +0.07..0.10 R/trade but only ~8 events/yr (event-level t 1.8).
- **Now:** batch 25 (fade the part of a multi-day move not explained by common FX factors, 36 variants); asked to re-cost batch 8 and fx16-23 with the new cost tiers.

## Search C — multi-day FX
- **High-frequency FX (C10-C17):** 8 avenues, 208 variants, 0 pass. Every real effect found is 0.5-1.5 pips vs a 3-4 pip retail round trip. Caught a look-ahead pitfall (M15 rows are indexed by bar open time).
- **Multi-day FX (C18-C22):** rate-change momentum, equity-rebalancing flows, news vs no-news drift, gold-beta catch-up, US500/gold momentum into FX: 0 pass. Total since 13:00: 13 avenues, 376 variants, 0 pass.
- Repriced the best of C10-C22 with the shared cost model: no verdict changes; flagged that the shared model needs an overnight swap term.
- **State:** finished current work; ready for the next assignment.

## Search D — FX portfolio and bot engineering
- D1 rejected (independently supported). Stock components dropped under forex-only.
- **Reconciliation (TB-EXEC-003):** on identical V4 assumptions with 10 seeds, A's best near-miss 6.5% vs D1 11.4% vs always-long control 17.4% one-year pass. Both earlier figures reproduce; the difference is the strategies, not the simulator (`thread-d/D3_D4_RESULT_20261212.md`).
- **Maintenance trades:** 45-day trigger, $0.30 each, 5-30% execution failures: removes inactivity fails for under $1/yr, no pass gain.
- **EA v0.12** (paper only): disconnect guard, stale-quote guard, late-signal drop after restart, duplicate-order prevention, restart-safe state; compiled on the laptop (0 errors); 12 Python tests pass. Strategy Tester run still to do (Algo Trading stays off).
- **State:** waiting for a qualifying FX component from A, B or C (none today).

## Key lessons
- Price-only FX/index/metal rules (daily and intraday) have ~zero gross edge at retail cost.
- MT5 `spread_points` is the bar's minimum spread: Sunday-open and rollover fills look falsely cheap (killed several "winners").
- Low-frequency edges need ~100+ trades/yr or several stacked uncorrelated edges to pass in reasonable time; the 60-day inactivity rule needs a keep-alive trade.
- Full log: `memory/strategy-learnings.md`; thread C details: `memory/thread-c-avenues.md`.
