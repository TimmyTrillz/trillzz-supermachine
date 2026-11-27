# Updated final status (after batch 6: S004 month-end equity-hedging feasibility)

Date: 2026-11-20. Model: claude-opus-5-5 (system-stated; the user's `/status` row in MODEL_ID.md is still blank).

The previous version is in `outputs/archive_pre_batch6/UPDATED_FINAL_STATUS.md`.

## Decisions
| Status | IDs |
|---|---|
| Eligible for funded execution or the final holdout | **none** |
| RESEARCH ONLY | S011, S019 |
| REJECTED | S001-S003, S005-S010, S012, S013, S017, S018. S008's original results are INVALID |
| BLOCKED_DATA | **S004 (power gate failed in batch 6: Q1 events, Q3 equity data)**, S014, S015, S016 |
| BLOCKED (power gate failed; never implemented) | H1 weekend-reopen reversal |

## Batch 6 (S004)
1. **Source:**
   - The Melvin and Prins 2013 draft was read in full: mechanism, signal, 15:00-16:00 London window, 2004-12 sample,
     panel −0.0142 (10% → 14 bps), 72% next-day reversal.
   - The 2015 published version is paywalled and was not read.
   - The mechanism is distinct from the rejected S003 and S013.
2. **Equity data:** free licence-compatible daily data exists for **USD only** (FRED S&P 500, Nasdaq).
   - EUR: monthly averages only. AUD: month-end only. GBP and NZD: none found.
   - Samples are hashed and kept locally.
3. **Power gate:** sealed sha `19229553…`. **FAIL** on Q1 (24 independent month-ends < 60) and Q3 (equity coverage).
   - Cost is not the blocker: round trip 2.2-3.05 pips vs the paper's 8.5-17.7-pip extreme-month effect.
   - **Stopped before any event-study return.** No hypothesis frozen, no strategy.
4. **Incident:** one metadata probe returned 2026-10 monthly-average equity index values. They are not used, are
   disclosed, and a guard now refuses such requests. No FX holdout data was touched.

## Next highest-value action (owner decision)
Whether free pre-2023 intraday bid/ask history (HistData 2018-22, already terms-checked) may be used as a separately
sealed research sample. Event hypotheses (H1, S004) cannot be validated on 24 months.

Also still open: the actual Stellar Lite symbol specification (commission lot basis, swaps, minimum lot).

## Standing constraints (unchanged)
- **Risk limits:** P0 ($1,000) is the baseline; P1 is research only. $12.50 / $25 / $50 / $150.
- **Data and trading:** no 2025-26 FX prices; no live trading, accounts, payments, credentials or risk-limit changes.
- **Broker facts:** actual broker swaps and the commission lot basis remain **UNKNOWN**.
