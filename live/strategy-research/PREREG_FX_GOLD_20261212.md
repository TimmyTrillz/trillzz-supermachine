# Pre-registration: three cost-aware candidates (XAUUSD + USD FX) — 2026-12-12

Written and hashed BEFORE any price data for this study was downloaded or inspected.
Author: Claude (thread "Find a strategy that survives FundedNext costs"). Status of every candidate: UNTESTED.

## 0. Why these three, and the cost frame
- At the owner's $25 risk per trade (risk/RISK_POLICY.md, OWNER_2026_11_27), FundedNext round-trip cost is small
  relative to risk *only if the stop is wide*: FX ~3.1 pips base / 4.8 stress at 0.01 lot = $0.31-0.48, i.e. 1-2% of R
  for a 150-250 pip stop; gold $0.35/oz decision cost = 1.5-3% of R for a $12-24 stop. Past failures were small-move
  trades (e.g. M80 ~$0.46 gross/trade). So every candidate below uses stops at or near the $25 budget.
- Every candidate is outside the closed families in research/combined_attempt_register.csv, or is a different trigger
  of an OPEN item (H2 = new trigger for M23 "risk-off shock -> USD up vs AUD", verdict OPEN/inconclusive).
- No parameter will be tuned. Each spec runs once, exactly as written.

## 1. Data (to be downloaded after this file is hashed)
Dukascopy hourly BID and ASK candles, GMT, 2008-01 .. 2026-11, symbols XAUUSD EURUSD GBPUSD AUDUSD NZDUSD USDJPY
USDCAD USDCHF. Raw .bi5 files kept unmodified with SHA256 manifest. Daily bars are built from hourly bars with the
day ending 21:00 UTC (≈ New York 17:00 in summer; fixed 21:00 UTC all year for simplicity, stated in advance).
Indicators use mid closes = (bid+ask)/2 of completed bars only. Fills: long enters at ASK open of the entry
bar, exits at BID; short the reverse. Stops/targets are checked on the hourly bar's BID (long) / ASK (short) low/high;
if stop and target both hit in the same hour, the STOP is assumed first.

## 2. Periods (fixed now)
- Warm-up: 2008-01 .. 2009-12 (indicators only, no trades).
- Period A (development-blind): 2010-01-01 .. 2017-12-31.
- Period B (validation): 2018-01-01 .. 2024-12-31.
- Period C (holdout, never opened by this project): 2025-01-01 .. 2026-11-30. Opened ONLY for candidates that pass A
  and B; opened once.

## 3. Costs (decision = "base"; "stress" must also be reported)
- FX commission $7 per lot per side ($0.14 per 0.01-lot round trip). Spread = max(actual Dukascopy bid/ask at fill,
  conservative table: EURUSD 1.0, AUDUSD 1.2, GBPUSD 1.4, NZDUSD 1.6, USDJPY 1.0, USDCAD 1.6, USDCHF 1.6 pips),
  enforced by widening the fill price. Slippage 0.3 pip per side; stop exits +1.0 pip.
  Swaps per night (points; 10 points = 1 pip) from trillzz-costs: AUDUSD long +6.3 / short -14.8, EURUSD -0.7/-1.0,
  GBPUSD -0.2/-2.2, NZDUSD +2.8/-6.7; pairs without a table value: -5.0 points both sides. Triple on Wednesday.
  A night is charged when a position is open across 21:00 UTC.
- XAUUSD: 0.01 lot = 1 oz. Base round trip = max(actual Dukascopy spread + 0.0036% of notional, $0.35/oz). Stress =
  $0.69/oz. Slippage on stop exits +$0.10/oz. Swap per night: long -(price x 6.5%/360), short -(price x 2.0%/360),
  i.e. both sides pay (conservative; FundedNext publishes no gold swap history). Triple on Wednesday.
- Stress FX: spread x1.5, slippage 0.5 pip/side, stops +2 pips, swaps x1.5.

## 4. Sizing and risk (OWNER_2026_11_27, $5k)
Always 0.01 lot. Dollar risk at the stop (incl. base costs) must be <= $25, else the signal is SKIPPED and logged
`size_infeasible` (never shrunk). Each candidate is evaluated alone (no cross-candidate position limit). Results reported in R (P&L / $25) and in dollars at 0.01 lot.

## 5. Candidates

### H1 XAU-UPTREND-DIP — long gold dips inside a long-run uptrend (multi-day)
Mechanism: short-horizon reversal in commodity futures after liquidity-driven selling, combined with gold's
structural bid (official-sector buying) when the long trend is up.
- Signal (evaluated at each 21:00 UTC daily close): close > SMA(200 daily closes) AND 3-day close-to-close return
  <= -1.5 x stdev of 3-day returns over the prior 250 days (non-overlapping not required).
- Entry: open of the first hourly bar whose open time is >= 23:00 UTC after the signal close (skips the rollover
  spread).
- Stop = entry - 1.0 x ATR(14, daily); target = entry + 1.5 x ATR(14); time exit at the 21:00 UTC close of the 5th
  trading day after entry. One position at a time; no new signal while open.
- size_infeasible if 1.0 x ATR14 x 1 oz + costs > $25.

### H2 RISKOFF-AUD — joint safe-haven bid predicts AUD weakness (multi-day; new trigger for M23)
Mechanism: risk-off episodes are slow-moving deleveraging; a day where BOTH gold and JPY are bid together is a
cleaner risk-off marker than either alone; carry currencies keep underperforming for several days.
- Signal at the 21:00 UTC close: XAUUSD daily return >= +1.0 x its 60-day stdev AND USDJPY daily return <= -1.0 x its
  60-day stdev AND AUDUSD daily return < 0.
- Trade: SHORT AUDUSD at the first hourly bar opening >= 23:00 UTC. Stop = entry + 1.25 x ATR(14) of AUDUSD; target =
  entry - 1.5 x ATR(14); time exit at the 21:00 UTC close 3 trading days later. One position at a time.

### H3 XAU-SESSION-MOMENTUM — London-morning direction continues into New York afternoon (intraday)
Mechanism: intraday time-series momentum (Gao, Han, Li & Zhou 2018 for equities; late-day trading by informed and
hedging flow). Not yet tested on gold in this project (M02 tested FX sessions only).
- Signal: r1 = mid at 13:00 UTC / mid at 07:00 UTC - 1, using hourly opens. Trade only if |r1| >= 0.5 x stdev of
  daily (21:00-21:00) returns over the prior 60 days.
- Trade at the 13:00 UTC bar open in the sign of r1. Stop = $12 per oz from entry (fixed); no target; exit at the
  19:00 UTC bar open (before the COMEX-close/rollover period). Monday-Friday; skip if the 07:00 or 13:00 bar is missing.

## 6. Pass rules (all must hold; fixed now)
For each candidate, using BASE costs unless stated:
1. Mean net R per trade > 0 in Period A AND in Period B, separately.
2. Combined A+B: t-stat of mean net R >= 2.4 (Bonferroni for 3 candidates at ~5%), and a year-block bootstrap
   (10,000 draws) 95% lower bound of mean net R > 0.
3. STRESS costs: combined A+B mean net R > 0.
4. At least 60% of calendar years 2010-2024 with positive net P&L (years with < 3 trades excluded from the count).
5. At least 30 executed (non-infeasible) trades in each of A and B.
If 1-5 pass: open Period C once. Holdout passes if mean net R (base) > 0. Final verdict line:
STATUS = NO-GO | RESEARCH-CANDIDATE (A, B and C pass; still needs demo forward test, MT5 parity, FundedNext symbol spec).

## 7. What gets reported regardless
Trade counts incl. size_infeasible by year, gross vs net per trade in $ and R, cost per trade, stress table, worst
day, max drawdown in $, and the challenge arithmetic (net $/month vs the $50-100/month target in TARGET.md).
