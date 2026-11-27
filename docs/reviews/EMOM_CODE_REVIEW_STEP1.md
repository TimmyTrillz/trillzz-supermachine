# Reviewer: EMOM code review, step 1 (signals), commit 19366ae on codex/bot3-emom

**Verdict: CHANGES NEEDED.** The tests pass when run from the repo root (`python -m unittest discover -s emom/tests -t .`), but they don't cover the FRED date convention.

1. **LOOKAHEAD BUG: quarterly release timing.** `_released_value` makes a quarterly value available at `observation_date + 3 months`.
   - FRED dates quarterly observations at the quarter START (Q3 = 2023-07-01). The sealed rule is quarter END + 3 months, so Q3 becomes usable 2023-12-31.
   - The code makes Q3 usable from 2023-10-01, about 2 months early. Affected: CH IP and UNEMP; AU IP, RETAIL, CPI and PPI; all five NZ series.
   - **Fix:** quarterly available = quarter-start date + 6 months (equivalently, quarter end + 3 months). Add a test using FRED-style quarter-start dates.
2. **Monthly timing is correct:** at decision month-end t the code uses the month t−3 observation (FRED month-start dates + 3 months). Keep it, and add an explicit FRED-date test.
3. **USD/US must not be ranked.** `build_scores` ranks every country passed in. Ensure the US is excluded from the cross-section (USD is the base currency) and add a test that proves it.
4. Minor: remove the dead `component_growth` comprehension (`for lookback in ()`, never used).
