# Updated final status (after batch 4: rate-differential research)

Date: 2026-11-20. Model: claude-opus-5-5 (system-stated; the user's `/status` row in MODEL_ID.md is still blank).

The previous version is in `outputs/archive_pre_v9/UPDATED_FINAL_STATUS_after_v8.md`; older ones are in their archives.

## Counts
| Item | Count |
|---|---|
| Mechanism IDs registered | 18 (S001-S018) |
| Implemented strategies (frozen) | 12, plus the S008R reconstruction. S018 was rejected at the diagnostic stage; no strategy file exists |
| Engines | v1-v8, unchanged this round |
| Tests | 85 passed, 5 strict xfails |

## Decisions
| Status | IDs |
|---|---|
| Eligible for independent holdout | **none** |
| RESEARCH ONLY | S011 |
| REJECTED | S001-S003, S005-S010, S012, S013, S017, **S018 (new)**. S008 is rejected on corrected evidence; its original results are INVALID |
| BLOCKED_DATA | S004, S014, S015, S016 |

## Risk policy (owner decision of 20 Nov 2026)
- **P0 ($1,000)** remains the formal winner of the preregistered rule and the safety baseline.
- **P1 ($5,000)** is authorised for research and simulation only.
- **Stress test** (EXECUTION_FEASIBILITY_V9.md): a 5% gap on a full P1 book loses $250, breaching both the $50 daily
  and the $150 overall stop. Under that stress only a book of $1,000 or less stays within the daily stop. **P1 is not
  recommended for deployment.**
- **Unchanged limits:** $12.50 per trade, $25 aggregate planned stop risk (not a cap on realised loss), $50 daily,
  $150 overall, all-or-none baskets, floating-equity accounting.

## Broker terms
- Stellar Lite leverage is **not confirmed** (the official table is an image). **1:30 is assumed.**
- Minimum lot, step, commission, spreads and swaps are not published in readable text.
- EAs are allowed below $50k with an unstated fee.

## Batch 4 (S018 / H-RD)
- **Data:** official rate data, server-limited to 31 Dec 2024. Fed H.10 FX 2000-2022 serves as an independent
  pre-test.
- **Point in time:** each change is used only after its in-force date.
- **Preregistration:** sealed before any return was computed.
- **Result:** the 5-day signed drift was −0.057% (t −0.45). Four of five gates failed; the result was below the
  placebo median. **REJECTED.**
- **Carry level:** looks positive for AUD and NZD, but it is a secondary diagnostic, not a finding.
- **Surprises:** policy surprises are not identifiable with authorised free data.

## Standing constraints (unchanged)
2023-24 development data only for strategies; 2025-26 holdout unopened; no live trading, spending, accounts or broker
access; downloads limited to the authorised free official data ending by 2024.
