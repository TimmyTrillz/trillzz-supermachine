# Project status — updated 2026-12-12 13:06 UTC

**Goal:** a bot that passes the $5K FundedNext Stellar Lite challenge (P1 +$400, P2 +$200, $200 daily loss limit, $4,600 floor, no time limit), free data only.
**Overall:** ~71,000 variants tested across three lanes, **0 validated winners**. Nothing trades live.

**12:18 UTC redirect:** the owner shared an outside (ChatGPT) review. Each lane got a new focus, listed below. Every result must now report: net after costs, max drawdown, trades a month, pass-both odds, breach odds, inactivity-fail odds, median days to funded, and expected return after fees.

**Owner rule (12:51 UTC): no crypto until one or two bots are live. Forex comes first.**

**13:00 UTC: owner directive TB-EXEC-002** (`DIRECTIVES/TB-EXEC-002.md`) sets the roles and the mandatory metrics (`REPORTING_STANDARD.md`). Objectives: after-cost profit, pass both phases, first payout within 14 calendar days, net cash after fees, long-term survival.

Roles (one job each; thread titles: "Search A: simulator audit and trend/carry", "Search B: stock gap validation", "Search C: high-frequency untested edges", "Search D: combined portfolio and bot engineering"):
- **A** — simulator audit and trend/carry: fix TB04's 5 simulator diagnostics, Monday-exclusion investigation, recalc candidates, distinct trend/carry.
- **B** — stock gap validation: Monday root cause, frozen unseen-stock test, executable prices, reject if prereg fails.
- **C** — high-frequency untested edges: vol-regime transitions, overnight vs intraday, cross-market transmission, liquidity recovery (crypto sessions skipped).
- **D** — combined portfolio and bot engineering: portfolio engine, marginal contribution, correlated losses, risk allocation, restart/state tests, inactivity costs.
- **ChatGPT** — independent review (TB04). Latest package `REVIEW/TB04/`: decision **HOLD**, synthetic code audit only, all strategy metrics unknown.

Settled 13:01 UTC: the owner said skip crypto for now, so C's crypto-session item is SKIPPED until one or two bots are live.

## Search A — simulator audit and trend/carry
- **Role (TB-EXEC-002):** fix TB04 diagnostics: reward cycle anchored to first funded trade, eligibility scheduled independently of trades, floating equity/MAE accounting, minimum trading-day rule, separate eligibility/request/approval/receipt timestamps, three reward options; investigate Monday exclusions; recalc candidates; continue distinct trend/carry. Preserve V2.
- **Simulator audit (from 12:18):** audit and fix the shared challenge simulator (`strategy-research/shared/challenge_sim.py`) for the 6 flaws the review flagged: all positions hitting stops at once, daily losses not netted against wins, inactivity lumped in with breaches, monthly resampling distorting overlaps, no intraday floating equity, exit cutoff not enforced in replay. Add unit tests, explain why breaches jump from $25 to $37.50, then rerun challenge scores for all near-misses (including the portfolio Search D builds).
- **Done before:** batches 1-14 (~66,000 trend/carry variants), 0 validated; gold/silver pullback retest closed; paper-only forward tracker (`shared/forward/forward.py`) following A1 US13 long breakout, A2 crypto long breakout, B1 earnings-gap drift, first scored bars 2026-12-14.
- **Dropped:** crypto trend on new coins (owner rule: no crypto for now).

## Search B — stock gap validation
- **TB-EXEC-002 adds:** exact Monday-exclusion root cause, Monday counts/returns/costs before and after, list of every affected experiment.
- **New focus:** validate the stock gap-continuation idea only, with no more tuning. All tests are locked in writing before unseen data arrives: unseen stocks, untouched periods, realistic open spreads/slippage, delayed entry, dropping top winners, dropping NVDA and other dominant names, correlated-loss runs, exact FundedNext sims on its 14 US + 6 EU stock CFDs (commission, 1:2 leverage), then MT5 forward test with no live orders.
- **Preview on the 13 known stocks (seen data, not evidence):** weak. With realistic open costs only the 2-day hold stays positive (~+0.10 R); dropping the top 5% of trades makes every version negative; dropping AMD, NVDA, BABA leaves ~0; worst drawdown exceeds the $400 challenge limit. The profit comes from a few big winners in a few names.
- **Now:** MT5 on the laptop is exporting ~120 unseen US stocks + 6 EU stocks (owner approved). Those decide the idea; if it fails, B will drop it.
- **Also done:** batches 12-15 (stock pairs, macro events, calendar days: 0 passers; small pre-FOMC drift near-miss); a gap-day ML filter trained and frozen for the unseen-stock test; a draft FundedNext risk-guard module.

## Search C — high-frequency untested edges
- **Role (TB-EXEC-002):** genuinely distinct, higher-frequency edges with an economic story: volatility-regime transitions, overnight vs intraday decomposition, cross-market information transmission, crypto session behaviour (SKIPPED by owner 13:01), liquidity recovery after abnormal moves. Check the full historical registry first; no recycled M80, M36 or month-end ideas without a documented correction. Prioritise trade frequency plus positive net expectancy. Portfolio work moved to D.
- **Results so far:** C1 always-long index NO-GO; EMOM sealed test FAIL; C3 month-end rebalancing NO-GO; C4 crypto funding crowding NO-GO; C5 challenge payoff structure NO-GO; C6 M80 single-leg rebuild NO-GO (no gross edge on AUDJPY/CADJPY; 4-leg version can't be sized at $37.50).
- **Was working on:** M36 macro surprises with a free ForexFactory consensus archive (2010 to Mar 2023) before the role change.

## Search D — combined portfolio and bot engineering
- **Role:** combine A/B/C components into one bot (no standalone edge search); owns allocation/sizing, keep-alive, restart/duplicate-order design and (from 13:02) the MT5 EA shell + risk engine handed over by A (`strategy-research/shared/ea/`, `shared/risk_engine/`). Workspace `strategy-research/thread-d/`.
- **D1 portfolio (prereg `thread-d/PREREG_D1_PORTFOLIO_20261212.md`, sha 1f3ea8e2):** K1 stock gap follow + E1 pre-FOMC drift (US500/US30) + K2 PEAD + K3 US13 100-day breakout, $37.50, max 4 open, one per symbol, v2 guard + keep-alive. Components' daily returns are uncorrelated (|r| < 0.08). OOS 2022-24: +0.17 R/trade, 6.9 trades/month, ~$530/yr, max DD ~$520, **365-day pass 8%**, breach 0.1%, 3-year pass 45%, expected net after fee −$31 (1 yr). **NO-GO.** K3 is market drift (swapping it for an always-long control raises pass odds) and its 20-day holds crowd out K1; K2 adds nothing. Survivors K1 + E1 are ~0 in 2015/18-21 and positive only in 2022-24 (regime risk). Results `thread-d/results/D1_scores.csv`.
- **D2 sizing (prereg `PREREG_D2_SIZING_20261212.md`, sha fb543d7d):** 12 sizing rules (fixed $25-75, phase-aware, cushion-scaled, target taper, loss brake, vol targeting) under A's guard limits. Breach ~0% in all; best 365-day pass 21-23% (base) / ~11% (stress), expected net after fee negative for all on 2022-24. Sizing cannot fix a slow stream. `thread-d/results/D2_sizing.csv`.
- **Risk engine spec v0.1** sent to A: `thread-d/RISK_ENGINE_SPEC_v0.1.md` (fixed $ risk, no escalation, max open floor($150/risk), $150 total open risk, slot caps for long holds, keep-alive switch, signal-id + persisted state for duplicate prevention).
- **Next:** TB-EXEC-002 items (marginal contribution table, correlated-loss model, restart/disconnect tests, priced keep-alive vs none, first-payout-in-14-days metric), FX-first component set (owner rule).

## Key lessons
- Price-only FX/index/metal rules (daily and intraday) have ~zero gross edge at retail cost.
- MT5 `spread_points` is the bar's minimum spread: Sunday-open and rollover fills look falsely cheap (killed several "winners").
- Low-frequency edges need ~100+ trades/yr or several stacked uncorrelated edges to pass in reasonable time; the 60-day inactivity rule needs a keep-alive trade.
- Full log: `memory/strategy-learnings.md`; thread C details: `memory/thread-c-avenues.md`.
