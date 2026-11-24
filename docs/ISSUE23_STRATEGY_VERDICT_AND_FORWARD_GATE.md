# Issue #23 — freeze the three-strategy result and prioritize independent evidence

**Date:** 2026-11-24. **Status:** owner-reported one-day development evidence; validated after-cost alpha = NONE; funded deployment = NO-GO.

## Frozen facts and evidence quality

The LOCAL Windows Codex reported a real-data execution of 3 rule families x 3 slippage scenarios x 2 directions on a previously exposed one-day MetaQuotes-Demo AUDUSD tick tape (2026-11-23, 261,385 callbacks; expected SHA-256 `170539b7a5028daa3e37f8db6fd8541cb42c7ca8e03073a97daead01b73d0900`). Original 16 strategy software tests passed, 18 reported runs. The original private run JSON `issue22-development-batch.json` and original full-day ticks have **NOT** been directly inspected by this GitHub summary auditor.

The owner supplied all 18 rows. They are preserved without cherry-picking in `evidence/issue22-owner-reported-18-scenarios.json`. `research/issue22_summary_audit.py` validates numerical consistency, complete scenario matrix and exactly the modeled +$0.20 additional cost per trade for each +1 pip of slippage on EACH side at 0.01 lot. **Ten deterministic summary-audit tests passed** in GitHub Actions. This is a consistency audit of owner-reported totals, NOT independent verification of market data or fills.

## Frozen research decisions

| Mechanism | Original net @ 0 / 1 / 2 pips per side | Settled trades | Decision |
|---|---|---:|---|
| Failed 10-pip grid acceptance | -$0.55 / -$1.15 / -$1.75 | 3 | REJECT frozen variant for promotion |
| Negative 1-minute autocorrelation | -$1.88 / -$4.08 / -$6.28 | 11 | REJECT frozen variant for promotion |
| 3x quote-arrival acceleration | +$0.50 / +$0.10 / -$0.30 | 2 | LOW-PRIORITY WATCHLIST; no promotion |

Reversed controls are **all negative** at 0/1/2-pip slippage; original sample has only **one exposed day** and no independent follow-up. The activity signal's P/L slopes down $0.40 total per +1 pip/side for two trades; interpolated **break-even extra slippage = 1.25 pips PER SIDE**, conditional on the same two trade/exit prices. This is **not** a forward expectation or broker-latency measurement. Results do not establish any distribution of live stop losses: all trades exited by timeout, no stop or risk-halt occurred. Reported maximum drawdown was realized-only; floating equity drawdown and broader risk tails remain unmeasured.

A naïve extrapolation of 2 trades/day at +$0.05/trade gives +$0.10/day or $25 across 250 trading days, versus $400 phase-one target. This is **merely arithmetic based on one day** and not a statistically supported rate forecast. The capacity mismatch is serious even BEFORE the 2-pip stress turns negative.

## Work order, ranked by independent information gained per hour

**Priority 1 — executable-side cross-rate price discovery:** keep separate frozen Issue #21 AUDJPY/USDJPY/AUDUSD triangulation screen. First permitted completed prospective server-hour remains numeric `[1795564800,1795568400)`; source clock-to-UTC offset still unverified, live arrival latency unmeasured. Use native compiled V1.01 DEMO exporter ONLY after complete window with all three symbols; preserve original 3 SHA256 files; run existing 33 synthetic regressions AND first-hour read-only integrity validator. If the source quality passes, collect 24 uninterrupted prospective hours then run **unchanged** 250ms as-of + 1000ms delayed-direct-entry capacity screen. Do not modify parameters or use protected history. First-day output is capacity only, not alpha.

**Priority 2 — low-priority forward watchlist for quote-arrival:** keep the original frozen 3x last-minute quote count / median prior 10 contiguous completed minutes, >=2pip one-minute drift and <=0.6pip terminal spread, 1000ms delayed AUDUSD entry, 10-second maximum entry wait, 15-minute timeout/40pip adverse stop and the same 0.01-lot $0.14 commission and internal account limits. DO NOT alter thresholds based on Nov23 outcomes. Preregister:
- **20 wholly unseen future server trading days** as initial coverage check, with a minimum 1 independent-day aggregate per day even if no trade; zero-signal days included for capacity.
- Same timestamps but opposite direction control (already implemented) AND **activity-blind direction control** (alternating predetermined long/short at admitted event timestamps; retain spread, fill and risk gates).
- 0/1/2pip per-side slippage, use actual Bid/Ask, no optimizations; preserve daily original source SHA and audit publication timestamps. Do not inadvertently use Nov23 in the forward sample.
- Event count does NOT equal independent sample size. Report unweighted and trade-count weighted per-day net, raw trade count, trades per observed day, mean and median day return, max realized AND floating drawdown, cost stress, stop-gap losses and missing fills. Only after a substantial future independent-day sample (e.g. 60+ days) consider day-cluster uncertainty intervals; a handful of positive trades is not promotion.
- Stop research if after-cost expectancy cannot remain positive at the 2pip-side stress, if reversed/activity-blind controls are as good or better, if frequency cannot plausibly approach $400 at current cap, or if true broker timing cannot support assumed fills. Even sustained positive one-day development net is not alpha.

**Priority 3 — genuinely new mechanisms on separately authorised development data:** find original licensed 2017–2020 EV FX Bid/Ask development archives on the local Windows machine, if available. They are *already inspected* and may be used for development, **not pristine holdouts**. Avoid rehashing rejected H1 session-flow, D1 breakout, quote-pressure, H4 directional ranking and ETF proxies; preregister any genuinely new information driver and capacity/risk gates BEFORE looking at candidate returns. Keep the 2014–2016 and reserved 2021+ strategy holdouts sealed.

## Things that cannot be misreported

- Software `16/16` or reported-summary `10/10` are NOT market alpha tests.
- One day / two trades does not support an independent confidence interval.
- Nothing in this batch demonstrates FundedNext execution parity, whole-day original broker data completeness or verified wall-clock latency.
- Native V3 EA remains the recoverable virtual baseline, not a live funded robot.
- No change to 0.01 lot, $1,000 notional, $12.50/0.25% per-trade, $50 daily, $4,850 floor or one-position controls without explicit owner approval and verified rules.
