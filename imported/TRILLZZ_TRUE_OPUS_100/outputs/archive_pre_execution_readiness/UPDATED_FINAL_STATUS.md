# Updated final status (after batch 8: currency-value feasibility gate)

Date: 2026-11-20. Model: claude-opus-5-5 (system-stated; the user's `/status` row in MODEL_ID.md is still blank).

The previous version is in `outputs/archive_pre_batch8/UPDATED_FINAL_STATUS.md`.

## Decisions (no previous conclusion reversed)
| Status | IDs |
|---|---|
| Eligible for funded execution or the final holdout | **none** |
| RESEARCH ONLY | S011, S019 |
| REJECTED | S001-S003, S005-S010, S012, S013, S017, S018. S008's original results are INVALID |
| BLOCKED_DATA | S004, S014, S015, S016 |
| BLOCKED (power gate failed) | H1 weekend reopen; **currency value (batch 8; not given a strategy ID)** |

## Batch 8: currency value
**Verdict: B, insufficient power.** It is also economically incompatible with the account (C). Details in
VALUE_FINAL_GATE.md.

- **Research:**
  - MSSS's value premium is cross-sectional (22 currencies). With the fundamental adjustment it can't be rebuilt
    point-in-time.
  - The unadjusted signal predicts for about 1 year.
- **Power:**
  - Expected t is at most 1.9, against 3.66 needed. The four pairs carry only 1.35 effective pairs of information
    (correlation 0.66).
  - No horizon (3-36 months) qualifies.
- **Account:**
  - A $12.50 stop is hit with about 90% probability within 3 months.
  - Swaps (S3) exceed $12.50 after about 8 months.
  - $400 would take about 10 years before swaps and is negative after swaps.
- **Not done:** no returns tested, no strategy, no EA, no new ID.

## Recommendation
**Stop low-powered macro strategy discovery** until there are better data, a broader currency universe (10 or more), or
verified broker specifications (commission basis, swaps, minimum lot).

## Standing constraints (unchanged)
- **Risk limits:** P0 ($1,000) is the baseline; P1 is research only. $12.50 / $25 / $50 / $150.
- **Data and trading:** no 2025-26 market data; no live trading, payments, accounts, credentials or risk-limit changes.
- **Broker facts:** actual broker swaps and the commission lot basis remain **UNKNOWN**.
