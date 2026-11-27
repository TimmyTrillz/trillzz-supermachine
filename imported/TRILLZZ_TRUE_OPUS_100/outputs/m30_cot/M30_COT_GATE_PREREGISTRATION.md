# Gate M30-COT: fade leveraged-fund crowding, weekly, Sleeve C (power-first; no returns)

Date: 2026-11-26. Model: claude-opus-5-5. The owner approved the CFTC download and this gate in chat ("1").
This file is sealed in `M30_COT_GATE_SEAL_SHA256.txt` before any number in this gate, or any COT count, is computed.

## Registry position
- **M30** ("leveraged-fund crowding in a hot market reverses") is **OPEN: inconclusive**. Arena D2-19 had only 3
  trades.
- **M29** (dealer inventory change, ARN-D2-12) is CLOSED. This gate uses only the **leveraged-funds** category, never
  dealer positions or changes in them.
- Distinct from M01/M03 (momentum): the signal is positioning, not past price.

## Mechanism (plain English)
- When hedge funds (CFTC "leveraged money") are unusually heavily positioned in a currency, few new buyers are left,
  and unwinding pushes the price the other way over the next week(s).
- References, **not read this session**: CFTC positioning studies of currency futures, e.g. Tornell and Yuan (2012),
  "Speculation and hedging in the currency futures markets", JFM; Klitgaard and Weir (2004), NY Fed.
- No effect size is assumed from the literature, so the binding test is power against the project ceiling.

## Data
- **Positions:** CFTC Traders in Financial Futures, futures only, 2006-2024 (`external_data/raw/cftc_tff/`, hashed in
  `MANIFEST.csv`). Markets are identified by CFTC contract code, not by name:
  - EUR 099741, GBP 096742, JPY 097741, CHF 092741, CAD 090741, AUD 232741, NZD 112741.
- **Prices:** MetaQuotes-Demo M15 bid, `external_data/mt5_demo/hist/`, 2010-2024. Nothing after 2024-12-31 is read.

## Signal definition (frozen now; used for counting here and for any later replay)
1. Crowding: `x_t = (Lev_Money_Long - Lev_Money_Short) / Open_Interest`, as of report Tuesday t.
2. `z_t` = (x_t - mean) / sd over the trailing 156 reports, current one included. At least 156 reports are needed.
3. **Timing (no look-ahead, including holiday-delayed releases):** the report as of Tuesday t is acted on at the open
   of the first M15 bar at or after **10:00 server time on Tuesday t+7**. The position is held until the same time on
   the following Tuesday. The normal release is Friday t+3 15:30 ET; holiday-delayed releases come by Monday t+6.
4. Each week, the eligible currencies are those with |z| >= 1.0. Trade the **3 with the largest |z|** (ties go in
   the order AUD, NZD, EUR, GBP, JPY, CHF, CAD), **against** the crowd:
   - z > 0 (funds long the currency) means sell the currency against USD;
   - z < 0 means buy it.
   - Pair mapping: EUR, GBP, AUD and NZD trade as XXXUSD (selling the currency = SELL pair). JPY, CHF and CAD trade as
     USDXXX (selling the currency = BUY pair).
5. Sleeve C: 0.01 lot, $50 planned risk, 4R target, time exit after 1 week.

## Computed in this gate (unconditional only; no signal x future return)
- **Per pair:** RMS of the weekly log return, Tuesday 10:00 to Tuesday 10:00 server time, 2010-2024.
- **Breadth:** the mean absolute pairwise correlation of those weekly returns, rho_bar.
- **Counts from COT data only:** k_w = number of eligible currencies each week, and n_w = min(k_w, 3) traded.
  - N_eff = sum over weeks of n_w / (1 + (n_w - 1) x rho_bar).
- **Cost per trade, in return units at each week's price:**
  - conservative spread (E table; USDCHF and USDCAD 1.5 pips);
  - slippage 0.3 pip per side;
  - C14 commission;
  - **7 swap charges** (Tuesday to Tuesday includes Wednesday x3), with demo debits charged and credits counted as 0,
    averaged over the long and short sides.
- **Sleeve C stop:** P(stop hit within a week) = 2 x Phi(-stop / weekly sd), with stop = ($50 - round-trip cost) /
  pip value.

## Multiple testing (binding)
- **31 hypotheses** have now been tested in this project (the 30 counted at the M01 gate, plus this one).
- One-sided alpha = 0.05 / 31. With 80% power, K = z(1 - alpha) + 0.842.
- Reported, not binding: K with all 70 cross-project tests counted.

## Pass rule (all must hold)
- **P1 (power):** S_req = K / sqrt(N_eff) + (mean cost / RMS) must be <= **0.15**.
- **P2 (sample):** N_eff must be >= **300** independent trades.
- **P3 (account):** the median Sleeve C P(stop hit within the week) across the 7 pairs must be <= **25%**.

## Decision
- **PASS** allows ONE locked replay of exactly the signal above, 2010-2024, under Sleeve C, with costs as in the M01
  replay. The replay gets its own seal before it runs.
- **FAIL** closes M30 at the weekly horizon on this data.
- These thresholds are not changed after the numbers are seen.
