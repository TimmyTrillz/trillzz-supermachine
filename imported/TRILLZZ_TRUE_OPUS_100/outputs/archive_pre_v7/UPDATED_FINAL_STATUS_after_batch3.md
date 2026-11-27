# Updated final status (after batch 3)

Date: 2026-11-20. Model: claude-opus-5-5 (system-stated; user `/status` rows in MODEL_ID.md still blank).
Previous versions: `outputs/archive_pre_batch3/UPDATED_FINAL_STATUS_after_batch2.md` and `outputs/FINAL_STATUS.md`
(batch 1); both preserved.

## Counts
| Item | Count |
|---|---|
| Mechanism IDs registered | 17 (S001-S017) |
| Fully implemented as strategies and tested | 12 (S001-S003, S005-S013) |
| Tested as a pre-registered diagnostic only (failed, so no strategy) | 1 (S017) |
| Blocked by missing data | 4 (S004, S014, S015, S016) |
| Screened out before registration | 6 (X01-X06) |
| Primary + pre-registered variant configurations at BASE | 37 (36 + S017 primary diagnostic) |
| S018-S100 | not originated |

## Decisions
| Decision | IDs |
|---|---|
| Eligible for independent holdout | **none** |
| RESEARCH ONLY | S011 (clock-corrected v4: $122.60, day-t 2.11, p 0.052; breaches the $1,000 notional ceiling) |
| REJECTED | S001, S002, S003, S005, S006, S007, S008, S009, S010, S012, S013, **S017** |
| BLOCKED_DATA | S004, S014, S015, S016 |

## Engines
v1 (batch 1), v2 (batch 2), v3 (causal outage handling), v4 (clock exits), **v5 = v4 + overnight swap (batch 3)**. All
preserved; 38/38 tests pass.

## Batch 3 in one line
S017 (cross-pair Corwin-Schultz stress proxy, then a 3-day AUDUSD reversal):
- 10 independent events, and gross reversal negative in both years (-27.1 / -4.6 pips).
- No increment over matched controls (-8.5 pips, CI -37 to +26).
- Fails all 5 gates, so **REJECTED** (BATCH3_FINAL_VERDICT.md).

## Standing constraints (unchanged, never relaxed)
$5,000 provisional account; $1,000 aggregate notional ceiling; $12.50 per-trade risk budget; 0.01-lot minimum; no
holdout access; no live trading; no paid data or credits.

## Honest summary
After three batches, no strategy has shown reliable after-cost evidence on the 2023-24 development data. The one
literature-consistent effect (S011, FOMC-day dollar weakness) is under-powered, depends on two confounded days and
cannot be held within the notional ceiling.
