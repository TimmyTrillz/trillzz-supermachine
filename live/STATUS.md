# Project status — updated 2026-12-12 12:52 UTC

**Goal:** a bot that passes the $5K FundedNext Stellar Lite challenge (P1 +$400, P2 +$200, $200 daily loss limit, $4,600 floor, no time limit), free data only.
**Overall:** ~71,000 variants tested across three lanes, **0 validated winners**. Nothing trades live.

**12:18 UTC redirect:** the owner shared an outside (ChatGPT) review. Each lane got a new focus, listed below. Every result must now report: net after costs, max drawdown, trades a month, pass-both odds, breach odds, inactivity-fail odds, median days to funded, and expected return after fees.

**Owner rule (12:51 UTC): no crypto until one or two bots are live. Forex comes first.**

Thread roles (one job each):
- **A** "Search A: build the EA and risk engine" — builds the MT5 EA shell and live FundedNext risk engine to D's spec; owns the challenge simulator.
- **B** "Search B: stock gap validation" — validates or kills the stock gap idea.
- **C** "Search C: high-frequency untested edges" — volatility regime, overnight vs intraday, month-end flows, cross-asset lead-lag (its crypto-sessions idea is parked by the owner rule); no portfolio work.
- **D** "Search D: combine strategies into one bot" — combines strategies into one bot and researches the bot layer: risk engine, sizing, keep-alive trades, filler components (new 12:44 UTC).

## "Search A: build the EA and risk engine"
- **Role (from 12:51 UTC):** daily/weekly FX research is exhausted, so A now builds the MT5 EA shell and the live FundedNext risk engine (daily loss monitor, equity floor, server-day reset, trading-day/inactivity tracking) to Search D's spec. Still finishing the simulator audit below.
- **Simulator audit (from 12:18):** audit and fix the shared challenge simulator (`strategy-research/shared/challenge_sim.py`) for the 6 flaws the review flagged: all positions hitting stops at once, daily losses not netted against wins, inactivity lumped in with breaches, monthly resampling distorting overlaps, no intraday floating equity, exit cutoff not enforced in replay. Add unit tests, explain why breaches jump from $25 to $37.50, then rerun challenge scores for all near-misses (including the portfolio Search D builds).
- **Done before:** batches 1-14 (~66,000 trend/carry variants), 0 validated; gold/silver pullback retest closed; paper-only forward tracker (`shared/forward/forward.py`) following A1 US13 long breakout, A2 crypto long breakout, B1 earnings-gap drift, first scored bars 2026-12-14.
- **Dropped:** crypto trend on new coins (owner rule: no crypto for now).

## "Search B: stock gap validation"
- **New focus:** validate the stock gap-continuation idea only, with no more tuning. All tests are locked in writing before unseen data arrives: unseen stocks, untouched periods, realistic open spreads/slippage, delayed entry, dropping top winners, dropping NVDA and other dominant names, correlated-loss runs, exact FundedNext sims on its 14 US + 6 EU stock CFDs (commission, 1:2 leverage), then MT5 forward test with no live orders.
- **Preview on the 13 known stocks (seen data, not evidence):** weak. With realistic open costs only the 2-day hold stays positive (~+0.10 R); dropping the top 5% of trades makes every version negative; dropping AMD, NVDA, BABA leaves ~0; worst drawdown exceeds the $400 challenge limit. The profit comes from a few big winners in a few names.
- **Now:** MT5 on the laptop is exporting ~120 unseen US stocks + 6 EU stocks (owner approved). Those decide the idea; if it fails, B will drop it.
- **Also done:** batches 12-15 (stock pairs, macro events, calendar days: 0 passers; small pre-FOMC drift near-miss); a gap-day ML filter trained and frozen for the unseen-stock test; a draft FundedNext risk-guard module.

## "Search C: high-frequency untested edges"
- **Role (from 12:45 UTC):** research higher-frequency edges no other thread covers: volatility regimes, overnight vs intraday returns, month-end flows, cross-asset lead-lag (its crypto-sessions idea is parked by the owner rule). The C2 near-miss portfolio has moved to Search D. Earlier C work (below) mined past research.
- **Results so far:** C1 always-long index NO-GO; EMOM sealed test FAIL; C3 month-end rebalancing NO-GO; C4 crypto funding crowding NO-GO; C5 challenge payoff structure NO-GO; C6 M80 single-leg rebuild NO-GO (no gross edge on AUDJPY/CADJPY; 4-leg version can't be sized at $37.50).
- **Was working on:** M36 macro surprises with a free ForexFactory consensus archive (2010 to Mar 2023) before the role change.

## "Search D: combine strategies into one bot"
- **Role (new, 12:44 UTC):** combine strategies and near-misses from A, B and C (up to ~10) into one bot aimed at passing the challenge, scored on A's fixed simulator with the standard metrics. Also researches the bot layer nobody else covers: risk engine, position sizing, keep-alive trades for the 60-day rule, and filler components.
- **Inherits:** C's pre-registered C2 near-miss portfolio (thread-c/PREREG_C2_NEARMISS_PORTFOLIO_20261212.md; review noted it underperformed its simple control and lacked the gap rule).
- **Now:** just started.

## Key lessons
- Price-only FX/index/metal rules (daily and intraday) have ~zero gross edge at retail cost.
- MT5 `spread_points` is the bar's minimum spread: Sunday-open and rollover fills look falsely cheap (killed several "winners").
- Low-frequency edges need ~100+ trades/yr or several stacked uncorrelated edges to pass in reasonable time; the 60-day inactivity rule needs a keep-alive trade.
- Full log: `memory/strategy-learnings.md`; thread C details: `memory/thread-c-avenues.md`.
