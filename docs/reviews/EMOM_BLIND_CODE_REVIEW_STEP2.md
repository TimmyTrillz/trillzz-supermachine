# Reviewer: blind EMOM (Chat 4), code review step 2, 2026-11-27

Source: the code pasted by Chat 4 (`emom_blind/signals.py`, `aggregation.py`, tests); 9/9 synthetic tests reported passing.

**Verdict: APPROVED for step 2.**
- Step-1 bug fixed: `country_component_means` averages each country's own available components (regression test AUD 1.2 and 0.6 → 0.9).
- DEX quote orientation is correct: DEXUSAL/USEU/USUK/USNZ are USD per unit (return = end/start − 1); DEXCAUS/SZUS/JPUS/NOUS/SDUS are units per USD (return = start/end − 1).
- Causal: returns only through `as_of`; a rebalance at a close applies from the next close-to-close return.
- Burn-in is 36 months from the first rebalance (the other implementation uses 756 trading days: equivalent in substance). EWMA is seeded with the first squared return (vs a burn-in mean square elsewhere); with λ 0.94 the seed's effect decays within weeks, so this is immaterial after a 3-year burn-in. Note it in the comparison.

## Notes for the real run (step 4/5)
1. **FRED blank days** ("." on US holidays) would make `sub_strategy_returns` raise. Build `dex_closes` only on dates where all 9 series have values; record the count of dropped dates.
2. **Performance:** `trend_combo` recomputes the full return history at every month-end, roughly O(n²). Correct, but possibly hours. An incremental EWMA is optional.
