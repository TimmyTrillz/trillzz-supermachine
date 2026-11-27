# Reviewer: blind EMOM (Chat 4), code review step 3, 2026-11-27

Source: the code pasted by Chat 4 (`emom_blind/execution.py`, `test_execution.py`); 18/18 synthetic tests reported passing. It was written before ruling #5 reached Chat 4.

**Verdict: APPROVED, conditional on applying binding ruling #5** (SEK/NOK pip costs converted from EURUSD-equivalent basis points; see EMOM_CODE_REVIEW_STEP3.md). `SPREAD NOK/SEK = 3.0` pips and the −1.0 pip swap fallback are currently in native pips, about 10× too cheap for those two pairs.

Correct:
- Gross P&L sign and USD conversion for both quote orientations;
- stop on daily closes with no re-entry; the stop fill at the observed close with 1.0-pip slippage charged once;
- weekend 0 / Wednesday ×3 swaps, 2× in stress; MT5 points × point × units;
- per-position stressed risk including adverse swaps through the next rebalance;
- basket fallback; floor, daily loss vs midnight equity, notional and margin checks.

Implementation choices accepted (record them in the results):
1. All positions are closed and reopened at every month-end (extra costs; conservative; matches the other implementation).
2. After any recorded risk breach, no new baskets are opened. This is immaterial to the verdict because any breach = FAIL.
3. Broker-midnight marks are approximated from the available daily FRED noon data; disclose it.
