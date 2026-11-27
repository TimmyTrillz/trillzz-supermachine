# Final status (interim; updated after every batch)

- Batches completed: 1
- Mechanism IDs registered: 10; S011-S100 not yet originated
- Fully implemented and tested: 9 (S001, S002, S003, S005, S006, S007, S008, S009, S010)
- Conceptual only / blocked by missing data: 1 (S004)
- Distinct-mechanism count: 9 implemented (+1 blocked). Variants are NOT counted as strategies.
- Parameter configurations run (BASE): 27; total ledger rows incl. STRESS/ZERO: 64
- Uncensored primary-config trade count (BASE, 2023-24): 9261
- Data used: DATA/*_M15_BID_DEV_ONLY.csv only. 2022 warm-up only; signals and P&L 2023-01-01 to 2024-12-31. No 2025+ data was opened or sought.

## Decisions

- **BLOCKED_DATA**: S004
- **REJECT_DEV**: S001, S002, S003, S005, S006, S007, S009, S010
- **REJECT_VAL**: S008

## Failures / known issues

- No candidate passed the gates, so no profitability claim is made, and there is none to make.
- The broker timezone is inferred, not verified. Costs are assumptions.

## Merits referee holdout?

No. TOP_FIVE_FROZEN.json is empty.
