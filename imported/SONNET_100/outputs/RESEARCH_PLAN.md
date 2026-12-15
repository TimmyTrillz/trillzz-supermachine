# Research plan (written before any strategy was tested)

**Model:** Sonnet 5.5 (see MODEL_LOG.md). **Data:** 4 USD-quote M15 BID CSVs, 2022-10-21..2024-12-31, no 2025+ rows (DATA_VALIDATION.md).

## Fixed protocol
1. Universe: 100 candidate IDs S001-S100 registered in CANDIDATE_REGISTRY.csv before testing. 10 are batch 1; ~79 PLANNED; 11 BLOCKED by missing data. Many PLANNED ideas may later be merged or dropped as not distinct - the final distinct count will be lower than 100 if so.
2. Each candidate has a small pre-declared parameter grid (<= 6 variants). Every variant is logged in TRIAL_LEDGER.csv, including losers. Idea count (10 so far) is distinct from parameter-trial count.
3. Period use: 2022 = warm-up only (no P&L). 2023 = core development: the ONLY period used to choose which variant of a candidate is kept ("selected config"). 2024 = chronological validation, reported per quarter with the config frozen; 2024 is not a pristine exam and the choice of which candidates to promote is also informed by it, so it is treated as contaminated for selection.
4. Causality: signals use only fully completed M15 bars; signal_bar_open is the last completed bar; fill at the NEXT bar open. Daily/H4 aggregates use only completed periods (day = broker calendar date, which is NY-close aligned).
5. Costs (modelled hypotheses, not broker terms): per-pair spread, slippage each side, rollover-hour widening, plus stress cases 1.5x and 2x. Bid-only data: longs buy at ask = bid+spread, shorts sell at bid and cover at ask.
6. P&L: 0.01 lot = USD 0.10 per pip, USD 5,000 paper balance, no notional scaling, no compounding.
7. Decision rule: a candidate is "survives dev" only if after-cost expectancy > 0 in BOTH 2023 and 2024 at base cost, positive at the 1.5x stress, >= 100 trades per year, and a bootstrap-style t-stat > 2 after a Bonferroni-style haircut for the number of variants tested. Otherwise rejected (kept in ledger).

## Prior expectation (stated upfront)
Given R05 (rule decay), R12 (efficient market context) and multiple-testing risk (R04, R13) the expected outcome is that most or all candidates fail after costs. A truthful empty TOP_FIVE list is an acceptable result.

## Batch plan
- Batch 1 (this session): S001-S010 implemented, tested, signals written.
- Batch 2+: S011-S089 in groups of ~10, by family; blocked ideas stay in EVIDENCE_GAPS.md.
