# Pre-registered protocol for a large strategy search — 2026-12-12

Owner instruction (2026-12-12 01:46 UTC): "test however many strategies you need ... until we have multiple winning
strategies to choose from". This file fixes HOW winners are chosen, before any search result is seen, so that a large
search does not just find lucky noise. Written before any new symbol's data was opened.

## Data
MetaQuotes-Demo M15 exports 2010-2024 (all symbols in TRILLZZ_OPUS\hist) + TRZ_RESEARCH_R01 M15 (EURUSD, GBPUSD,
AUDUSD, NZDUSD, 2021-01..2026-10). Server clock UTC+2/+3 (EU DST). Hourly and 21:00-UTC daily bars built from M15.

## Periods
- D (discovery): 2010-01-01 .. 2017-12-31 (time-of-day rules: 2015-01-01 .. 2017-12-31 only)
- V (validation): 2018-01-01 .. 2024-12-31 — rules are scored here only after they pass D; never used for choosing
  parameters.
- H (holdout): 2025-01-01 .. 2026-10-30, only where data exists (the 4 R01 FX pairs). Opened once, only for finalists.
  Symbols without holdout data (gold, silver, indices, JPY/CAD/CHF pairs) can reach at most "VALIDATED, holdout
  pending" until 2025-26 data for them is obtained.

## Costs and sizing (unchanged from PREREG_FX_GOLD_20261212.md)
FX: $7/lot/side, spread max(bar spread, table), 0.3 pip slippage/side (+1 pip on stops), swaps from trillzz-costs
(-5 points both sides where unknown), triple Wednesday. Stress = spread x1.5, slip 0.5, stops +2 pips, swaps x1.5.
EURGBP table spread 1.5 pips. Gold $0.35/oz minimum round trip (stress $0.69). Silver XAGUSD: 0.01 lot = 50 oz;
cost = max(bar spread, $0.03/oz) + $0.005/oz slippage per side (stress x2). Indices US500/US30/DE40: costs and contract
size are NOT verified for FundedNext; assumed 1 contract unit per 0.1 lot, spreads US500 0.6 pt, US30 2.5 pt,
DE40 1.5 pt, slippage 0.25 x spread per side, no commission, swap -(price x 5%/360) per night per unit both sides.
Index results are labelled INDEX-COSTS-UNVERIFIED. Sizing: the owner's $25 risk cap; trades needing more at the
minimum lot are skipped (size_infeasible). Results in R = net $ / $25.

## Rule families (generated as a grid; every variant counted)
F1 Donchian breakout; F2 moving-average trend; F3 z-score / RSI mean reversion (with and without 200-day trend
filter); F4 N-day consecutive-move reversal; F5 volatility compression (NR4/NR7/inside day) breakout; F6 calendar
(day of week, turn of month); F7 hourly time-of-day drift windows; F8 session opening-range breakout (Asia/London/NY);
F9 cross-asset lead-lag (index or gold daily move -> FX next day); F10 gap fade/follow (weekly open, index overnight).
Each with ATR-based stop, target or time exit from a small fixed grid. Long and short tested separately.

## Selection rules (fixed now)
1. Discovery pass: >= 40 executed trades in D; mean net R (base) > 0; t >= 2.0.
2. Validation pass, among D-passers: mean net R > 0 at base AND stress; Benjamini-Hochberg false discovery rate
   q = 0.10 applied to one-sided validation p-values across ALL D-passers; >= 30 trades in V; >= 4 of 7 validation
   years positive.
3. Robustness: at least 60% of the variant's immediate parameter neighbours (one grid step in any one parameter)
   also have mean net R > 0 in V.
4. De-duplication: among survivors, keep the best of any group whose daily P&L correlation in V exceeds 0.6.
5. Holdout (where data exists): at most 10 finalists; pass = mean net R (base) > 0 over H. Opened once.
6. Every variant tested is logged with its D and V result (search ledger), including failures. The total number of
   variants is reported next to any winner.

## Labels
NO-GO; VALIDATED-HOLDOUT-PENDING (passes 1-4, no holdout data); RESEARCH-CANDIDATE (passes 1-5). None of these is
permission to trade: demo forward test, FundedNext symbol specs and MT5 parity remain required (docs/VALIDATION_GATES.md).
No paid data and no change to the $25 risk cap without the owner's explicit approval.
