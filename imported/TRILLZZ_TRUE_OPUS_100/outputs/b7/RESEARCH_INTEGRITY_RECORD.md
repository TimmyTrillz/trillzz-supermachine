# Research integrity record (batch 7, Part E)

Date: 2026-11-20. Model: claude-opus-5-5.

## Previously examined data
See `HISTORICAL_EXTENDED_DATA_MANIFEST.md`, section "Previously examined datasets".

**Status of 2018-22 data:** additional development data, already partly seen. It is **not** a holdout.

## Previous gate results (unchanged)
| Item | Result |
|---|---|
| S004 batch-6 power gate (sha `19229553…`) | **FAIL** Q1 + Q3 → BLOCKED_DATA |
| Weekend-reopen gate (v12, sha `b4898025…`) | FAIL → blocked |
| S019 | RESEARCH ONLY |
| S018, S017 and others | REJECTED as recorded in TRIAL_LEDGER.csv |

## Data-access incidents
| # | Date | Incident | Status |
|---|---|---|---|
| 1 | 2026-11-20 (batch 6) | An ECB metadata probe without `endPeriod` displayed 2026-10 monthly-average equity index values. Not used | Guard added (`guard_url` refuses unbounded requests; tested). **No recurrence in batch 7**: all requests carried `coed`/`endPeriod` ≤ 2024-12-31 |

## Amendments and new information in batch 7
| # | Item | Effect on decisions |
|---|---|---|
| A1 | Owner authorisation of HistData 2018-22 as additional development data | Inventory only. No download, because S004 Q3 fails |
| A2 | Power reassessed for 84 months with actual equity dispersion (OECD monthly averages) and preserved thresholds | None: Q3 still fails; also shows the preserved Q4b ceiling is generous |
| A3 | Independent FOMC clock test 2018-22 | Confirms the existing `HISTDATA_V12` era rule. No convention changed |
| A4 | New sources examined: FRED Nasdaq country indices (USD-denominated, pre-approval required) and FRED/OECD monthly share prices | Rejected for the S004 signal. OECD used only for magnitudes |
| A5 | Coding bug fixed before use: the hourly power arithmetic stepped by 4 bars and mis-aligned hours (observation counts 905-4,444 instead of about 12,430) | Fixed to time-aligned hours. Only the hourly row of `horizon_power.json` changed |

## Modified S004 hypotheses
**None adopted.** Any future variant (USD-only signal, different index family, monthly-average signal) must be
registered as **new exploratory research**, never as confirmation of S004.

## Protected holdout
2025-2026 FX prices were never accessed. Every batch-7 request has an explicit upper date bound ≤ 2024-12-31.
