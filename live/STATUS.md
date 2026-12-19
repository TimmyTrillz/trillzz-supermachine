# Project status — updated 2026-12-19 12:15 UTC

**Update (12-19 12:15 UTC):** no search activity 12-15 ~11:30 to 12-19 12:00. Search A's weekly forward shadow run started 12:00: laptop daily refresh OK for stocks/crypto but Yahoo FX closes were rejected as bad, so A is fetching FX + US500 M15 bars from Dukascopy's free public datafeed (2024 parity check against MT5 first) and will score forward runners from 14 Dec only. A dropped the MT5_TESTER tick export (that copy has no 2025-26 data and no login), so Search B's B-NM5 tick re-check and Search C's C24 still have no tick-cost table. MT5_TESTER is free for Search D, but no D test has run there yet: its tester refuses to run without an account, so v0.18/v0.19 verification still needs a demo login in the test copy (owner action, in the right window).

**Update (10:15 UTC):** the owner approved a separate portable MT5 test copy (no login, tester only) for Search D at 04:34 UTC. While it was being set up at ~09:30 UTC, a new demo account was opened in the main MT5 window by mistake, which unloaded the owner's CVM demo bot (other project); its 3 demo positions stayed open and no trades were made. Search D gave the owner steps to switch back and is checking how to reload CVM safely. D's tests (v0.18 restart tests, full Run 2 rerun, ~4 h) run on the test copy; EA source is now v0.19 in the cloud (stops always fire; FROZEN alert only on state change). Search A's tick-cost export waits until D frees the test copy, so Search B's B-NM5 tick re-check also waits.

**Latest (09:15 UTC):** between 04:15 and ~04:40 UTC the searches finished another round of TB-EXEC-006 work, then hit the usage limit again (resets ~10:30 UTC; they resume automatically). Still 0 validated FX strategies.
- Search A: CVM (the old project's only sealed-test pass) rebuilt independently 2015-24 from MT5 prices; signal parity with the EA 11/11 months. Real but tiny: +$315 over 10 years at 0.01 lot ($31/yr), Sharpe 0.22, 0% challenge pass. Seven FX candidates ranked on the five TB-EXEC-006 axes: none qualifies. C22 (US500-momentum contrarian FX) is best for long-term and challenge (3-year pass 46%, breach 9%, expected net after fee +$200) but negative in 2013-17; B22, B23, B24, C12, C20 and CVM collapse without their 5 best dates. All 7 forward entries tagged WATCH-ONLY. (`EVIDENCE/A/RANK_TBEXEC006_RESULT_20261215.md`)
- Search B: date-cluster audit of its three forward candidates: each rests on 3-5 event dates (B23 +18.1 R to +1.8 R, B24 to -0.15 R, B22 to -30.6 R without top 5); recommended watch-only. Earlier: B31, B32 NO-GO. Next: month-end flow near-miss (B-NM5) re-priced with real tick spreads.
- Search C: C28 USD funding stress was a crisis-dependent near-miss; C28B re-test on unused 1999-2009 FRED data FAILED (+0.004 R, 2008 -36.8 R). Register: 32 mechanisms, 23 NO_EDGE. Added FRED DEXJPUS (to 2024) for A's CVM work. All new external data is cut at 2024-12-31 (2025-26 sealed).
- Search D: A13 audit DELIVERED (`A13/SUMMARY.txt`, `A13/ea_test_A13_audit.zip`). A13 = EA v0.13 logic; signal ids reconcile exactly, 0 duplicates. Persistence defects fixed in source (EA v0.18), not tester-verified. Blocker: the owner reserved the main laptop MT5 for the CVM demo bot ("CVM only"); further tester runs need a portable MT5 copy (owner decision pending).

**2026-12-15 01:52 UTC: owner directive TB-EXEC-006, profitability first** (`DIRECTIVES/TB-EXEC-006.md`). A = recover the strongest previously positive after-cost strategies; B = distinct short-duration FX with executed backtests; C = structural/behavioural/institutional FX mechanisms; D = A13 validation and critical safety defects only. Every cycle must produce an executed or recovered profitability result (docs and dashboards do not count). B23 long-term only (drop-top-5 dates: +18.117R to +1.793R). Do not repeat M80, M82, M83, F8, S17, S18 without a documented correction.

**2026-12-15 01:32 UTC: owner directive TB-EXEC-005** (`DIRECTIVES/TB-EXEC-005.md`) after ChatGPT's central audit. New roles: A = historical candidate recovery (B23 audit, long-term candidate only); B = short-duration FX discovery (do not repeat Codex S17A/B, S17 robustness, S18); C = structural research (report C24 status); D = A13 tester-audit recovery (top engineering priority). Allocation 50% discovery, 25% backtesting, 15% adversarial validation, 10% EA engineering. Live state: `PROJECT_STATE.md`; owners: `org/ROLES.md`; open work: `org/QUEUE.md`; scheduled jobs: `JOBS.md`; A13 package: `A13/` (delivered 12-15). No thread was active from 12-12 16:15 to 12-15 01:32 UTC.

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

State at 16:15 UTC: A and C have finished their TB-EXEC-004 work and are ready for review; B and D have finished their current tasks. New: `FORWARD_DASHBOARD.md` (7 forward shadow candidates, first scored bars from 2026-12-14) and `EXHAUSTION_REGISTER.md` (28 FX mechanisms).

## Search A — simulator and FX costs
- **Simulator V4 delivered (13:35, `shared/SIM_AUDIT_V4_20261212.md`, V3 archived):** V3-01 fixed (one day-end per server date); V3-02 fixed (floating equity only from time-stamped observations; lifetime MAE kept as a separate stress bound; censoring reported; equity `unknown` without observations). Inactivity scenarios split: strict / exempt / maintenance (with cost and failure rate). 30 tests. Awaiting ChatGPT's independent check.
- **V4 rescore ($37.50, /300 starts):** US13 breakout N200 3-year strict 24, exempt 154, maintenance 151; best strict 3-year 113 (weekly momentum max2); best 1-year 20. Reward eligible within 14 days: 0 everywhere. All stock-based, so out of scope under forex-only. Evidence: `shared/NEARMISS_CHALLENGE_SCORES_V4.csv`, start-level outcomes, `EVIDENCE/A/`.
- **FX cost review (14:15, `shared/costs/FX_COST_REVIEW_20261212.md`):** FundedNext Lite = raw spread + $7/side. New tiers for EURUSD round trip: low 0.8 / base 1.9 / stress 3.35 pips, plus signed swap. Repricing old FX batches at the new base cost revived nothing (gross ~0). One lead: F8 USDJPY long opening-range breakout (low tier V t 1.9-2.6, D t < 2).
- **Batch 18:** continuous vol-targeted FX trend/carry portfolio, 24 variants, 0 pass. FX trend/carry exhausted in discrete and continuous form.
- **USDJPY opening-range lead: CLOSED** by ChatGPT (TB-EXEC-004, six failures against frozen criteria).
- **TB-EXEC-004 done:** cost model v3 (`shared/costs/fx_costs.py`, v1/v2 kept): commission corrected to the published $7/side ($14/lot round trip) in every tier; pip value converted at trade time for non-USD quote currencies; `cost_breakdown()` splits spread / slippage / commission / signed swap. Spread source is MetaQuotes-Demo, a broker PROXY, not FundedNext. Sensitivity (`shared/costs/FX_COSTS_V3_SENSITIVITY_20261212.md`): no verdict changed, nothing reopened (costs only rose). 105 tests pass.
- **Forward dashboard** built (`shared/forward/dashboard.py` -> `FORWARD_DASHBOARD.md`): 7 frozen shadow candidates (AFX1 from A; B22, B23, B24 from B; C12, C20, C22 from C), baselines from 2018-24, divergence z, gate >= 30 trades. 0 forward trades yet.
- **EA tester run:** ran D's paper EA v0.12 in MT5 Strategy Tester (2024 FX, Algo Trading off): restart and duplicate suppression passed; 5 defects found and sent to D (fixed in v0.13).
- **Next:** tick-spread export Tue 15 Dec 08:00 UTC; weekly forward runs.

## Search B — FX mean reversion and central-bank events
- Stock gap work CLOSED under forex-only (`higher-risk/results/B9_STOCK_GAP_CLOSURE_20261212.md`; holdout sealed). Monday root cause: 6,183 excluded stock days (5,311 Mondays, 872 post-holiday).
- **FX intraday batches 18-23** (holiday liquidity, session-range breakouts, London-fix USD pattern, ML meta-labelling, news straddle, news-conditional reversal): 0 passers. Lead B-NM6: following big moves on US news days, ~0 in 2010-17 but +0.13..+0.30 R in 2018-24 (~15 trades/yr).
- **Batch 24** (follow non-US central-bank decisions, official rate data): 30 variants, 0 passers. Near-miss B-NM7: hike -> buy / cut -> sell, 10-day hold, +0.07..0.10 R/trade but only ~8 events/yr (event-level t 1.8).
- **Batch 25** (factor-residual reversal): 36 variants, 0 pass. **Batch 26** (pre-meeting drift before ECB/BoE/BoJ/RBA/SNB): 24 variants, 0 pass. **Batch 27** (sibling-currency catch-up after a currency-specific shock): 16 variants, 0 pass. All four TB-EXEC-004 B mechanisms now tested (`higher-risk/results/B_TBEXEC004_OVERLAP_AND_B27_20261212.md`).
- **Repricing** batch 8 and fx16-25 at the new cost tiers (`higher-risk/results/reprice_v2/`): nothing validates at any tier.
- Sent 3 frozen near-misses to the forward tracker (B22 CPI straddle, B23 news follow, B24 central-bank hike/cut follow).

## Search C — multi-day FX
- **High-frequency FX (C10-C17):** 8 avenues, 208 variants, 0 pass. Every real effect found is 0.5-1.5 pips vs a 3-4 pip retail round trip. Caught a look-ahead pitfall (M15 rows are indexed by bar open time).
- **Multi-day FX (C18-C22):** rate-change momentum, equity-rebalancing flows, news vs no-news drift, gold-beta catch-up, US500/gold momentum into FX: 0 pass. Total since 13:00: 13 avenues, 376 variants, 0 pass.
- Repriced the best of C10-C22 with the shared cost model: no verdict changes; flagged that the shared model needs an overnight swap term.
- **Exhaustion register (TB-EXEC-004, `EXHAUSTION_REGISTER.md`):** 28 FX mechanisms classified; no FX rejection traced to a modelling defect. Recommends no more C parameter searches.
- **C23** daily 2-year yield-differential momentum (free official yields fetched via the laptop): 16 variants, 0 pass. **C24** Tokyo pre-fix leg pre-registered; needs tick spreads, check scheduled 2026-12-21.
- Sent 3 shadow seeds to the forward tracker (C12, C20, C22).

## Search D — FX portfolio and bot engineering
- D1 rejected (independently supported). Stock components dropped under forex-only.
- **Reconciliation (TB-EXEC-003):** on identical V4 assumptions with 10 seeds, A's best near-miss 6.5% vs D1 11.4% vs always-long control 17.4% one-year pass. Both earlier figures reproduce; the difference is the strategies, not the simulator (`thread-d/D3_D4_RESULT_20261212.md`).
- **Maintenance trades:** 45-day trigger, $0.30 each, 5-30% execution failures: removes inactivity fails for under $1/yr, no pass gain.
- **EA v0.14** (paper only, compiled 15:52, 0 errors): fails closed on missing quote, pip value, contract size or commission, spread > 3 pips, or non-FX symbols; per-currency net stop-risk cap $75; gross notional cap $50k (Python twin, 6 tests). v0.13 fixed the 5 defects from A's Strategy Tester run.
- **Forward reconciliation** (`thread-d/D5_FORWARD_RECONCILE_20261212.md`): the engine would take 55-85% of each candidate's signals; B22 needs a stop/OCO module; B24/C22 multi-leg trades to be sized as one $37.50 bet.
- **State:** waiting for a qualifying FX component from A, B or C (none today).

- **16:10 UTC, TB-EXEC-004 (forex only):** EA **v0.14** compiled (0 errors): fails closed on missing quote / pip-value conversion / contract size / commission, spread > 3 pips or non-FX symbol; per-currency net stop-risk cap $75 (correlated exposure) and $50k gross notional cap. v0.13 before it fixed the 5 defects from A's Strategy Tester run (daily signals queued past the rollover block, FROZEN alert state, save on change, costs in sizing, restart-safe hold count). Python twin tests: 30 pass (`shared/risk_engine/`).
  - **7 forward candidates vs the engine** (`thread-d/D5_FORWARD_RECONCILE_20261212.md`): the bot would take 55-85% of each candidate's historical signals (blocked mainly by the currency cap and max-4 open). Mismatches to settle: AFX1 enters inside the rollover block; B22 needs a stop/OCO entry module and falls under the funded news rule; B24/C22 are multi-leg (recommend one bet = $37.50 split across legs); B's trade files lack a symbol column (requested). No portfolio is built from these: none is validated.

## Key lessons
- Price-only FX/index/metal rules (daily and intraday) have ~zero gross edge at retail cost.
- MT5 `spread_points` is the bar's minimum spread: Sunday-open and rollover fills look falsely cheap (killed several "winners").
- Low-frequency edges need ~100+ trades/yr or several stacked uncorrelated edges to pass in reasonable time; the 60-day inactivity rule needs a keep-alive trade.
- Full log: `memory/strategy-learnings.md`; thread C details: `memory/thread-c-avenues.md`.
