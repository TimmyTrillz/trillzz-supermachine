# Reviewer: EMOM readiness review #1, 2026-11-28

**Verdict: NOT READY. Neither implementation has the full ruling #7 yet.** No real run is permitted.

## Chat 3: `emom/runner.py`, commit 4a91176 (the reviewer re-ran 25/25 tests from a clean checkout: OK)
Correct:
- sealed-hash gates; the real run needs `--real-run-authorised` AND `--reviewer-ready`; refuses 2025+;
- path-consistent twins (ruling #6); causal signals; primary 2010–2022 and diagnostic windows;
- top-5 removal per closed position (ruling #7.2); no new baskets after a breach.

Blocking fixes:
1. **Late-starter EWMA (ruling #7.1).** Daily sub-strategy returns are zero-padded from 2005 until each signal exists (60-month lookbacks activate ~2010). The variance seed is the mean of the first 756 squared returns (≈0 for late starters), so a newly active sub-strategy gets an outsized inverse-vol weight for weeks.
   - **Fix:** weight 0 until a sub-strategy has a valid signal; its EWMA uses only its own active-period returns, seeded with its first active squared return.
   - Test: a strategy activating after the burn-in gets a normal-sized weight on its first day.
2. **Swap export hash (ruling #7.3):** abort unless `TRILLZZ_OPUS100_spec_all_1795722238.csv` = `3ec94c194e31b4e32424928890670e03189527dc33a0bad126735a5137b8c453`.
3. **Results (ruling #7.4):** add the annualised Sharpe and the monthly observation count for the primary window.

## BINDING RULING #8: alignment (ALL implementations)
- **FRED blank days:** DROP every date on which any of the 9 DEX series is missing. No forward fill, no fabricated prices. Record the dropped count. Weekday swaps still accrue on dropped weekdays, using the latest common mark.
- **Daily sub-strategy returns** for the EWMA use SIMPLE spot returns, oriented per quote convention.

## Comparison criteria for the two counted runs (fixed now, before results)
The verdict counts only if the two independent runs agree:
- same PASS/FAIL;
- primary stressed net within 15% of each other (or within $50 if |net| < $333);
- twin p on the same side of 0.05;
- primary trade counts within 5%.
Any larger gap → investigate and fix before ANY verdict, with no re-run of a single implementation to "pick" a result.

## Chat 4: blind runner
Pending the ruling #7 update. Ruling #8 matches its current design (it drops dates and uses simple returns); it only needs to confirm.
