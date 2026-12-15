# M85: finish the blocked QS08-C1 test (USDJPY H4 inside-bar breakout) with its ORIGINAL frozen rules

Date 2026-12-15. Model claude-opus-5-5. Sealed before any number from this engine is computed.

**Why it is recoverable:** SUPERMACHINE froze QS07-C1 before seeing USDJPY results. Its audit (2026-11-20) ended
"Full requested replay = BLOCKED BY UNAVAILABLE MARKET DATA". We hold continuous USDJPY M15 for 2010-2024.

**Already known:** QS08 evaluated 2021-01 to 2022-03 (loss), 2024-01 to 2025-04 (gain, 38 trades) and part of 2026
(loss). While reading that report, aggregate 2025-2026 results were seen; no 2025+ price was opened.
**Family disclosure:** M42 (range-compression breakout) is closed at session scale. This is completion of an existing
frozen test, not a new variant. The prior is therefore low.

## Rules (from QS07_C1_USDJPY_H4_INSIDE_BAR_BREAKOUT.json, unchanged)
- H4 inside bar: high strictly below and low strictly above the previous H4 bar (the mother bar).
- Long if close > EMA200 and ADX14 > 22; short if close < EMA200 and ADX14 > 22 (Wilder ATR/ADX).
- Stop-entry 1 pip beyond the mother high (long) or low (short), valid during the next H4 bar only; gaps fill at the worse
  open.
- Stop 1.2 x ATR14 from the fill; target 2 x the stop distance; maximum hold 72 hours; one position or order at a time.
- No entry from Friday 15:00 London; liquidate Friday 19:00 London.

**Implementation choices, fixed now:** H4 bars on the MT5 server grid (00, 04, ...); London = server - 2h; fills simulated
on M15 bars; ask = bid + spread; stop before target in the same bar; no target credited on the entry bar. The spec's
news veto cannot be applied (no calendar for the period); disclosed.

## Costs (0.01 lot)
- **FN (decides):** spread 0.35 pip, slippage 0.2 pip per leg, $0.14 commission, demo swap debits (long 0.1, short 0.6
  points a night, Wednesday x3).
- **STRESS (original spec):** spread 2.5 pips, 1 pip per leg, $0.10 commission, same swaps.

## Deciding sample: entries 2010-06-01 to 2020-12-31 (never evaluated for this rule)
PASS needs ALL (the original gates):
1. at least 100 trades in at least 100 distinct weeks;
2. net > 0 under FN and under STRESS;
3. profit factor >= 1.35 under STRESS;
4. one-sided 95% lower bound of mean R under FN > 0 (week-block bootstrap, 10,000 draws, seed 20261127).

2021-2024 is reported as information only. A FAIL closes it: no tuning, no other pair, no other timeframe.
