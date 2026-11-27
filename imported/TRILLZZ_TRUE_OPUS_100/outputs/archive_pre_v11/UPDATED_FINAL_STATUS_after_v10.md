# Updated final status (after batch 5: carry research)

Date: 2026-11-20. Model: claude-opus-5-5 (system-stated; the user's `/status` row in MODEL_ID.md is still blank).

The previous version is in `outputs/archive_pre_v10/UPDATED_FINAL_STATUS_after_v9.md`.

## Counts
| Item | Count |
|---|---|
| Mechanism IDs registered | 19 (S001-S019) |
| Implemented strategies (frozen) | 12, plus the S008R reconstruction. S018 and S019 have no strategy file |
| Engines | v1-v8 plus the batch-4/5 study scripts; nothing earlier was modified |
| Tests | 89 passed, 5 strict xfails |

## Decisions
| Status | IDs |
|---|---|
| Eligible for independent holdout | **none** |
| RESEARCH ONLY | S011, **S019 (new: carry)** |
| REJECTED | S001-S003, S005-S010, S012, S013, S017, S018. S008 is rejected on corrected evidence; its original results are INVALID |
| BLOCKED_DATA | S004, S014, S015, S016 |

## Batch 5 (S019 carry): RESEARCH ONLY
- **Specification:** equally weighted four-currency carry vs USD, monthly, with a 3-business-day rate lag. Prior
  AUD/NZD exposure was declared.
- **Theoretical return** (spot + rate gap, 2000-2022): +3.44%/yr, Sharpe 0.45, p = 0.0247. It passes Holm at 0.025
  but not the project-wide threshold.
- **Failed gates:**
  - no value beyond USD exposure (p = 0.31);
  - executable proxy not significant (p = 0.11);
  - negative under the conservative swap;
  - FundedNext publishes no swap history.
- **2023-24:** −0.5%/yr theoretical.
- **Fit with the risk policy:** P0 cannot hold the basket. Under P1, stops are hit in 56-70% of positions. The worst
  month (Sep 2008) would lose about $414 on the P1 book.

## Broker facts still unconfirmed in readable official text
Stellar Lite leverage (1:100 stated only for generic Stellar and 2-Step; the tables are images), the $7 commission
(stated only for Stellar Instant, charged on open), minimum lot and step, spreads, and swap rates. Confirmed: no fixed
maximum lot, contract size 100,000, triple swap on Wednesday.

## Standing constraints (unchanged)
- **Risk limits:** P0 ($1,000) is the baseline; P1 is research and simulation only. $12.50 per trade / $25 aggregate
  planned stop risk / $50 daily / $150 overall.
- **Data and trading:** 2025-26 unopened; no live trading, credentials, paid data or broker access.
