# Updated final status (after the v7 portfolio-integrity audit)

Date: 2026-11-20. Model: claude-opus-5-5 (system-stated; user `/status` rows in MODEL_ID.md still blank). Previous
versions are archived in `outputs/archive_pre_v7/`, `outputs/archive_pre_batch3/` and `outputs/FINAL_STATUS.md`.

## Counts
| Item | Count |
|---|---|
| Mechanism IDs registered | 17 (S001-S017) |
| Implemented strategies (frozen) | 12 |
| Diagnostic-only (rejected before implementation) | 1 (S017) |
| Blocked by data | 4 (S004, S014, S015, S016) |
| Screened out | 6 (X01-X06) |
| Engines | v1-v7 (all preserved). v7 = portfolio-integrity layer |
| Tests | 59 passed + 2 strict xfails (v6 defects preserved) |

## Decisions
| Status | IDs |
|---|---|
| Eligible for independent holdout | **none** |
| RESEARCH ONLY | S011 (rejected outright by the $1,000 portfolio rule as a four-leg basket; the v6 +$24.05 AUDUSD-only figure is a risk-filter diagnostic only) |
| REJECTED | S001-S003, S005-S010, S012, S013, S017 |
| BLOCKED_DATA | S004, S014, S015, S016 |

## Risk-compliant reality (v7, frozen policy unchanged)
- Every frozen strategy is either completely blocked (S003, S007, S011, S013) or negative after compliance. The
  exception is S008's +$9.36 from 3 single-leg remnants of an incomplete basket file, which amendment A1 removes.
- **Historical finding:** the frozen S008 signal file has contained 42 incomplete long/short baskets since batch 1
  (v1 overlap filter). Every S008 figure published earlier mixes spread trades with single-leg trades.

## Economic feasibility
One 0.01-lot AUDUSD or NZDUSD position at a time is all the policy permits: about $60-64 of annual dollar
volatility. An 8% target would need an annual Sharpe of about 6+ in a year, or 6-13 years at realistic Sharpe ratios.
See NEXT_RESEARCH_PRIORITY.md.

## Standing constraints (unchanged)
$5,000 account; $1,000 aggregate notional; $12.50 per-trade cash risk; 0.01-lot minimum; 2023-24 development data
only; no holdout, no live trading, no spending.
