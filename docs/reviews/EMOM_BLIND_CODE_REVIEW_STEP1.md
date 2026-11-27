# Reviewer: blind EMOM implementation (Chat 4), code review step 1, 2026-11-27

Source: the code pasted by Chat 4 (`emom_blind/signals.py`, `emom_blind/test_signals.py`; laptop workspace, not on Git).

**Verdict: CHANGES NEEDED (1 bug).**
- Quarterly timing: **correct** (FRED quarter-start + 2 → quarter end, + 3 → usable; Q3 2023 usable Dec 2023).
- Monthly t−3: correct. US excluded: correct. Tie-break by currency code matches the other implementation.
- **BUG, per-country averaging:** in `signal_month`, `combined[c] += z / len(standardized)` divides by the number of components available ANYWHERE in the cross-section, not by the number available for country c. A country missing one component gets its score shrunk toward zero.
  - The sealed rule says "each index is the average of available components" per country.
  - **Fix:** divide by that country's own count of available components. Add a test where one country lacks exactly one component.

Blind-replication note: the two implementations failed in different places (Chat 3: quarterly timing; Chat 4: per-country averaging). Each team is told only its own bug.
