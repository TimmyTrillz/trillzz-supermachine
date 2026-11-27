# T15M PRE-REGISTRATION: mirror of T15A (fade 20-day channel breaks)

- **Date:** 2026-11-26
- **Model:** claude-opus-5-5 (OPUS_100 workspace)
- **Status:** written and sealed **without opening any new data**. No return of this rule has been computed on any sample.

## Where this idea came from (read this first)
This idea was **not** formed before looking at the data. T15A (REGISTER_15Y.md, sha256 `f74375f2…dc1`) traded 20-day channel breakouts on 8 FX pairs over 2010–2024. It lost money, and it did worse than the same trades taken in random directions (z = −2.1). "Do the opposite" is therefore a hypothesis **suggested by 2010–2024**.

**This rule may never be tested on any data from 2010-01-01 to 2024-12-31.** It may only be tested on data that nobody in any TRILLZZ project has looked at: the 2025–2026 holdout, or bars that do not exist yet. Running it on 2010–2024 would only re-describe the observation that produced it.

## Registry position (trillzz-gate step 1)
No exact match in the shared registry. The nearest closed mechanisms are:
- M42: generic prior-extreme breakout (any session)
- M53: failed break of prior-day extreme reverses
- M45: daily-range exhaustion fade
- M25: multi-day reversal after market-wide stress
- M58: weekly USD-factor reversal

The opposite mechanism, M01 (multi-week time-series momentum), was closed on 2026-11-26 by T15A. If adopted, this idea would take the next master ID (M61+).

## Mechanism statement (gate step 2)
No forced flow or risk premium can be named for "20-day closing breaks in FX reverse over the following weeks". Possible stories exist: long-horizon value / PPP pull (M38, open, research only), central-bank smoothing, and range-bound low-volatility regimes in 2014–2021. None was read in a paper this session.

**By the gate's own rule, this is an indicator idea, not a mechanism.** This pre-registration is written because the owner asked for it. It does not override that classification.

## Rule (frozen; identical machinery to T15A, direction reversed)
- **Daily bars, valid days, ATR20 and entry timing:** exactly as in REGISTER_15Y Test A. Entry is at the first M15 bar at or after 01:00 broker time on the next valid day.
- **Direction and signal:** at the last bar of valid day d:
  - If close_d > the highest high of the 20 previous valid days → **SELL**.
  - If close_d < the lowest low of the 20 previous valid days → **BUY**.
- **Stop:** 2 × ATR20 from the entry fill, on the losing side. It is fixed and checked on every M15 bar. It is gap-aware, and SELL stops are checked on ask.
- **Exits:**
  - **Channel exit (profit side):** a SELL exits when a valid-day close is below the lowest low of the previous 10 valid days; a BUY exits when a valid-day close is above the highest high of the previous 10 valid days. The fill is at the first bar at or after 01:00 on the next valid day.
  - **Time exit:** after 60 valid days.
  - **Data end:** at the end of the sample.
- **Positions:** one per symbol; no new signal is read until the day after an exit; size 0.01 lot.
- **Pairs:** EURUSD, GBPUSD, AUDUSD, NZDUSD, USDJPY, USDCHF, USDCAD, EURGBP.
- **Warm-up:** the first 20 valid days of the new sample are warm-up only. Only the last 20 valid days of 2024 may be used, for the channel and ATR, and only as levels, never as returns.

## Frozen costs
- **Commission:** C07 = $0.07 and C14 = $0.14 per 0.01-lot round trip.
- **Spreads:** as in REGISTER_15Y, doubled at broker hours 23 and 0.
- **Stress:** spread × 1.5 plus 0.3 pip of slippage per side.
- **Swaps:**
  - SW0 = 0.
  - **SW1 = −0.5 pip per rollover, ×3 on Wednesday→Thursday (decisive).**
  - SW2 = −1.0 pip.
  - If real MetaQuotes-Demo swap rates for the sample are exported before the run, they are reported as a sensitivity only. SW1 stays decisive.

## Statistics and decision rule (fixed)
- **Random-twin null:** 20,000 twins (same entries and exits, random direction), seed 20261119. The larger of the empirical p and the analytic normal-tail p is used.
- **Block bootstrap:** 10-day moving blocks, 5,000 resamples.
- **Reality Check:** Bonferroni with **M = 98** (97 earlier configurations + this one): p_RC = min(1, 98 × p).
- **P0 replay:** as in REGISTER_15Y. Limits: $1,000 notional, $12.50 per-trade risk, $25 aggregate, $50 daily, $150 overall.
- **PASS only if ALL hold at base, C14, SW1:**
  1. Net > 0 overall, and net > 0 in at least 2/3 of the calendar half-years in the sample.
  2. p_RC < 0.01 against the random twin.
  3. The P0 replay admits at least 30 trades, never hits the $150 shutdown, and has net > 0.

  Otherwise **REJECT**. Thresholds are not changed after the numbers are seen.

## What is computed now, and what is not
- **Computed now, from 2010–2024 data already examined:** a power analysis (`MIRROR_POWER_ANALYSIS.md`). It uses T15A's trade-size distribution and the opposite-direction legs of T15A's own trades as the in-sample upper bound on the effect. It decides only whether a holdout test could ever reach p_RC < 0.01. It does not change this rule.
- **Not computed:** any return of this rule on 2025–2026 data. No 2025–2026 file is opened.
- **Running this test** requires a separate, explicit owner approval to open the holdout. The run is cancelled if the power analysis says the holdout cannot decide it.

Any change after sealing is an amendment (RA1, RA2…) and must be disclosed. It is never a silent edit.
