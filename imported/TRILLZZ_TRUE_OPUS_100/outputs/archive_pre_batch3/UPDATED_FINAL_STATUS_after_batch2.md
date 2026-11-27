# Updated final status (after batch 2)

Date: 2026-11-20. Model: claude-opus-5-5 (system-stated; user `/status` confirmation pending in MODEL_ID.md).
Batch-1 status as originally written: `outputs/FINAL_STATUS.md` (unchanged), with an archive copy in `outputs/archive_batch1/`.

## Counts
| Item | Count |
|---|---|
| Mechanism IDs registered | 16 (S001-S016) |
| Fully implemented and tested | **12** (S001-S003, S005-S013) |
| Blocked by missing data (conceptual only) | 4 (S004 equity hedging, S014 carry, S015 commodity ToT, S016 safe-haven) |
| Screened out before registration (no ID) | 6 (X01-X06, BATCH2_RESEARCH_EVIDENCE.md) |
| Distinct implemented mechanisms | 12. Variants are not counted |
| Parameter configurations evaluated at BASE (primaries + pre-registered variants) | 36 |
| Post-hoc exploratory configurations (placebos) | 2 |
| Information-only re-simulations (batch 1 under engine v2) | 9 |
| Total TRIAL_LEDGER.csv rows (all cost models, nothing deleted) | 99 |
| Uncensored primary-config trades, 2023-24 | 9,552 (batch 1: 9,261 under v1; batch 2: 291 under v2) |
| Bonferroni two-sided 5% \|t\| threshold for 36 configurations | 3.20 |
| S017-S100 | not originated. Batch 2 found only 3 testable, well-supported, non-duplicate mechanisms; padding was refused |

## Data and sample
DATA/*_M15_BID_DEV_ONLY.csv only. 2022 was used for warm-up only. All signals and P&L run from 2023-01-01 to
2024-12-31. No 2025+ prices were opened or sought. The only 2025-dated item seen was a BIS press release (context,
no prices) and an unrelated 2025 row in the Fed calendar page, which was not used.

## Decisions
| Decision | IDs |
|---|---|
| CANDIDATE (referee holdout only) | **S011** |
| WATCHLIST | none |
| REJECT_DEV | S001, S002, S003, S005, S006, S007, S009, S010, S013 |
| REJECT_VAL | S008, S012 |
| BLOCKED_DATA | S004, S014, S015, S016 |

## Engine
- v1 (batch 1) preserved; v2.0 (batch 2) adds data-hole exits, stale-quote rejection, explicit gross/net/commission
  units, and an account layer. 18/18 tests pass (ENGINE_V2_TEST_REPORT.md).
- The S003 cost record reconciles to the cent. There was one units inconsistency in v1 reporting (pip stats
  excluded commission); it is documented, not rewritten.
- Broker timezone UTC+2/+3 on EU DST rules: supported by FOMC and payroll timing (15/16 FOMC days, all 3 discriminating
  dates). Not verified by broker documentation.

## Failures and known issues
- 11 of 12 implemented mechanisms failed after costs. Most batch-1 ideas had near-zero gross edge, and those with a
  gross edge (S003, S005, S012) had one smaller than a ~2-pip round-trip cost.
- S011's pass rests on 16 events with concentrated profits; day-level t 2.22 < 3.20.
- Several literature sources could only be read at abstract level (Evans 2018, Krohn et al. WP, Dao WP);
  this is marked per source in RESEARCH_LOG.csv.
- Costs and swap are hypotheses; there is no broker cost schedule.

## Does any candidate merit referee holdout?
**S011 only**, as a narrowly specified, frozen hypothesis test (TOP_FIVE_FROZEN.json), not as a profitable system. If
the referee's holdout FOMC days do not show the same sign at the day level, S011 should be rejected.
