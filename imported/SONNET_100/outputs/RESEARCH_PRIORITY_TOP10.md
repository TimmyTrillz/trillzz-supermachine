# RESEARCH PRIORITY TOP 10 (distinct mechanisms)

> Ranking is for research prioritisation only. It is not evidence of profitability, and no item has a demonstrated after-cost edge.

Scoring (0-5 each, weights in brackets): evidence quality [0.30] (full-text FX peer-reviewed 5, abstract-level FX 3.5-4, analogy 1.5-2, none 0.5); data availability [0.15] (testable 5, proxy-only 2, blocked 0); estimated after-cost potential [0.20] ((published gross - cost)/cost x 2.5 capped; unknown = 1.5; blocked = 0.5); statistical power [0.15] (5 x min(1, effect-or-cost / MDE80)); executability on the $5,000 account [0.10] (intraday flat = 4, multi-day or swap = 3, blocked = 1); independence from tested mechanisms [0.10] (never tested 5, tested = 1, duplicate = 0). Only Class A-C mechanisms are ranked: D (implausible under costs) and E (unsupported/duplicate/tested-and-failed) are excluded by definition.

| Rank | Mech | Class | Mechanism | Score | Evidence | Data | After-cost | Power | Executability | Independence |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | M01 | B | W-shaped intraday USD pattern around the ECB and 4pm London fixes (European windows) incl. local-hours depreciation | 3.77 | 5 | 5 | 2.96 | 2.88 | 4 | 1 |
| 2 | M03 | B | Round-number order clustering: take-profit orders cluster AT round numbers (bounces) and stop-loss orders just beyond (accelerations) | 3.75 | 3.5 | 5 | 1.5 | 5 | 4 | 5 |
| 3 | M20 | B | Time-series / cross-sectional momentum at monthly horizons (and its daily-horizon variants) | 2.67 | 4 | 5 | 1.5 | 0.11 | 3 | 1 |
| 4 | M06 | C | Month-end / turn-of-month hedging flow at the London 4pm fix (equity-return-driven) | 2.52 | 3.5 | 2 | 1.5 | 0.45 | 3 | 5 |
| 5 | M07 | C | Macro announcement reaction (surprise = actual - consensus) | 1.9 | 4 | 0 | 0.5 | 0 | 1 | 5 |
| 6 | M08 | C | Carry: high-yield currencies earn a premium (exposed to global FX volatility) | 1.9 | 4 | 0 | 0.5 | 0 | 1 | 5 |
| 7 | M10 | C | Order-flow price impact (signed trades) | 1.9 | 4 | 0 | 0.5 | 0 | 1 | 5 |
| 8 | M12 | C | Tick-level microstructure / spread regimes | 1.75 | 3.5 | 0 | 0.5 | 0 | 1 | 5 |
| 9 | M15 | C | Dealer-published support/resistance levels (floor pivots as proxy) | 1.1 | 2 | 0 | 0.5 | 0 | 1 | 3 |
| 10 | M09 | C | Futures positioning (CFTC COT) extremes | 1.0 | 1 | 0 | 0.5 | 0 | 1 | 5 |

## Notes per item

### 1. M01 - W-shaped intraday USD pattern around the ECB and 4pm London fixes (European windows) incl. local-hours depreciation (Class B)
- **Plain English:** Big banks tend to buy and sell dollars around fixed daily "fixing" times. Research says the dollar drifts one way into those times and back after them. If it were big enough, you could ride it. Our own 2023-24 test found the drift much smaller than the paper and smaller than trading costs.
- **Status:** DISTINCT - TESTED in phase 3 as H1 (pre-registered): not supported net of cost
- **Why this class:** Plausible, best-evidenced mechanism, but the pre-registered test found gross 0.4-0.8 pips (pooled leg L CI99 excludes the published size); need a LONGER or different-period sample (not available) to judge (rule would give D)
- **Effect / power:** published gross 2.95; Detectable at 80% power if the published gross effect is real; net edge (gross minus cost) below MDE80; N=2036, independent N=692.0, MDE80=2.77 pips, cost=1.35 pips.

### 2. M03 - Round-number order clustering: take-profit orders cluster AT round numbers (bounces) and stop-loss orders just beyond (accelerations) (Class B)
- **Plain English:** Orders from traders pile up at round prices like 1.0800 (profit-taking) and just beyond them (stop-losses). That could make price bounce at round numbers or rush past them. The paper gives probabilities, not pips, so the size is unknown - but our data has enough events to measure it cheaply.
- **Status:** DISTINCT - not yet tested
- **Why this class:** Plausible; effect unknown or below detectable size: needs more/different development data or effect calibration
- **Effect / power:** published gross UNKNOWN; Effect UNKNOWN. Sample can resolve effects >= 0.94 pips (<= cost 1.42): cost-sized effects are detectable; N=7698, independent N=4174.0, MDE80=0.94 pips, cost=1.42 pips.

### 3. M20 - Time-series / cross-sectional momentum at monthly horizons (and its daily-horizon variants) (Class B)
- **Plain English:** Currencies that have been rising for months tend to keep rising (momentum). The good evidence is for monthly horizons over decades and many currencies; our 2 years and 4 pairs cannot test that.
- **Status:** DISTINCT; daily variants TESTED (S001, S011, S013, S014) and failed; monthly horizon untestable here
- **Why this class:** Plausible and well-published, but the monthly horizon needs more years/currencies than the 2.2-year, 4-pair sample
- **Effect / power:** published gross UNKNOWN; Effect UNKNOWN. NOT DETECTABLE WITH AVAILABLE DATA for effects <= cost (2.41) because MDE80 is 111.31 pips; N=104, independent N=41.3, MDE80=111.31 pips, cost=2.41 pips.

### 4. M06 - Month-end / turn-of-month hedging flow at the London 4pm fix (equity-return-driven) (Class C)
- **Plain English:** Pension and fund managers hedge currency at month-end, which might push prices before the 4pm fix. The paper needs stock-market returns we do not have, and two years give only about 22 month-ends - far too few.
- **Status:** DISTINCT but needs missing equity-return data
- **Why this class:** Direction depends on equity returns we do not have; calendar-only proxy has only ~48 pair-months
- **Effect / power:** published gross UNKNOWN; Effect UNKNOWN. NOT DETECTABLE WITH AVAILABLE DATA for effects <= cost (1.35) because MDE80 is 14.93 pips; N=88, independent N=27.4, MDE80=14.93 pips, cost=1.35 pips.

### 5. M07 - Macro announcement reaction (surprise = actual - consensus) (Class C)
- **Plain English:** Prices jump when economic news (jobs, inflation) differs from forecasts. Well documented, but we have no calendar of releases or forecasts.
- **Status:** DISTINCT, BLOCKED by data
- **Why this class:** Needs point-in-time release data
- **Effect / power:** published gross UNKNOWN; Not assessable: required data unavailable (blocked) or not a market mechanism.

### 6. M08 - Carry: high-yield currencies earn a premium (exposed to global FX volatility) (Class C)
- **Plain English:** Currencies with high interest rates tend to earn a premium (the "carry trade"). We have no interest-rate or swap data, and only four pairs.
- **Status:** DISTINCT, BLOCKED by data
- **Why this class:** Needs rates/swaps and a long, wide sample
- **Effect / power:** published gross UNKNOWN; Not assessable: required data unavailable (blocked) or not a market mechanism.

### 7. M10 - Order-flow price impact (signed trades) (Class C)
- **Plain English:** Net buying or selling pressure moves prices. Research is strong, but it needs real buy/sell trade data; our tick_volume does not say who was buying.
- **Status:** DISTINCT, BLOCKED by data
- **Why this class:** Needs genuine order flow
- **Effect / power:** published gross UNKNOWN; Not assessable: required data unavailable (blocked) or not a market mechanism.

### 8. M12 - Tick-level microstructure / spread regimes (Class C)
- **Plain English:** Look at individual price quotes and spreads second by second. Needs tick data that we do not have.
- **Status:** BLOCKED by data
- **Why this class:** Needs tick bid/ask
- **Effect / power:** published gross UNKNOWN; Not assessable: required data unavailable (blocked) or not a market mechanism.

### 9. M15 - Dealer-published support/resistance levels (floor pivots as proxy) (Class C)
- **Plain English:** Banks publish "support and resistance" price levels that traders watch. We would have to guess the levels with formulas, which is a different thing.
- **Status:** BLOCKED: faithful test needs published levels
- **Why this class:** Proxy only; faithful inputs missing
- **Effect / power:** published gross UNKNOWN; Not assessable: required data unavailable (blocked) or not a market mechanism.

### 10. M09 - Futures positioning (CFTC COT) extremes (Class C)
- **Plain English:** Track what big futures traders are holding each week (CFTC reports). We have no such data and found no source to verify the idea.
- **Status:** BLOCKED; no source verified
- **Why this class:** Needs positioning data; no source verified
- **Effect / power:** published gross UNKNOWN; Not assessable: required data unavailable (blocked) or not a market mechanism.

## What would move items up
- **M03 (rank 2)**: the only untested, source-backed mechanism that can be examined with current data. Its effect size is UNKNOWN; the sample can detect effects of about 0.94 pips or more. DRAFT (not registered, not authorised, Class B): an unconditional event study of the 8-bar return after touches (+-1 pip) of 50-pip round numbers, bounce vs continuation, 2023 vs 2024 and week-block CI. If the net-of-cost mean is positive with CI99 lower bound > 0 it would become Class A. No strategy is to be written before that.
- **M01 (rank 1)**: needs data from other periods (2018-2022 and earlier) or tick bid/ask to see whether the 2.9-3.8 pip published size exists at all in this broker data.
- **M20, M06**: need years of history and more currencies; no amount of M15 data from 2023-2024 helps.
- **M07, M08, M10, M12**: need the specific datasets listed in DATA_REQUIREMENTS.md.

## Why M02 (Tokyo fix) is not in the top 10
Published size about 1.97 pips is below the stressed cost, so it is Class D; it is excluded from ranking by rule (it would otherwise place third).
