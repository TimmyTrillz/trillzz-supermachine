# Reviewer: EMOM code review, step 3 (Chat 3), commit b4af688 on codex/bot3-emom

The reviewer ran 15/15 synthetic tests (from the repo root). Housekeeping 62a46c4 removed all `.bi5` files (0 remain).

**Verdict: CHANGES NEEDED (1 material, 1 minor).**

Correct: USD-base vs USD-quote pair direction and pip values; stop = 1.5σ(12m monthly log returns) × entry on daily closes; no re-entry until the next rebalance; size_infeasible; all six risk caps; causal `aggregate_as_of`; Wednesday ×3 swaps; stress = 2× swaps. Chat 3 correctly notes the $300 basket fallback can never trigger with ≤6 positions × $50. It is harmless; keep it.

## 1. MATERIAL: SEK/NOK costs understated about 10× (unit error)
`spread_pips = 3.0 * eurusd_spread_pips` gives 3 USDSEK pips ≈ $0.03 at 0.01 lot, about a tenth of the intended stress, because USDSEK/USDNOK trade near 10–11 against EURUSD near 1.1.

**BINDING RULING #5 (made before any returns; makes the test stricter):** for USDSEK and USDNOK, every pip-denominated cost parameter is converted from its EURUSD-equivalent basis points:
- `param_pips(SEK or NOK, t) = param_pips(EURUSD) × price(USDSEK or USDNOK, t) / price(EURUSD, t)` (both pip sizes are 0.0001);
- spread: 3× the EURUSD conservative spread; base slippage 0.3 and stop slippage 1.0 (EURUSD-equivalent); the −1.0 pip/night swap fallback (EURUSD-equivalent).
- Example: EURUSD 1.10, USDSEK 10.50 → spread ≈ 3 × 1.0 × 10.50 / 1.10 ≈ 28.6 USDSEK pips.
- MT5-sourced swaps stay as exported, in their own points. This ruling applies to both implementations.

## 2. Minor: stop slippage counted twice
`check_daily_stops` moves `exit_price` by 1.0 pip AND `round_trip_costs(stopped=True)` adds 1.0 pip of slippage again. Count it once: keep the exit-price adjustment and charge 0 extra slippage on `stop_exit`, or the reverse. Test it.
