# Updated final status (after batch 7: historical extension feasibility)

Date: 2026-11-20. Model: claude-opus-5-5 (system-stated; the user's `/status` row in MODEL_ID.md is still blank).

The previous version is in `outputs/archive_pre_batch7/UPDATED_FINAL_STATUS.md`.

## Decisions (no previous conclusion reversed)
| Status | IDs |
|---|---|
| Eligible for funded execution or the final holdout | **none** |
| RESEARCH ONLY | S011, S019 |
| REJECTED | S001-S003, S005-S010, S012, S013, S017, S018. S008's original results are INVALID |
| BLOCKED_DATA | **S004 (reconfirmed in batch 7)**, S014, S015, S016 |
| BLOCKED (power gate failed) | H1 weekend-reopen reversal |

## Batch 7
1. **Equity data, the binding gap:**
   - No free, licence-verified source gives **daily, local-currency** indices for the euro area, UK, Australia and New
     Zealand.
   - FRED's Nasdaq country indices exist, but are **USD-denominated**, have no stated close times, and require the
     owner's pre-approval for anything beyond personal use.
   - The S&P 500 on FRED carries a similar restriction.
   - **S004 stays BLOCKED_DATA** under its original preregistration. The search stops.
2. **Power with about 84 month-ends** (actual equity dispersion; the paper's effect assumed true):
   - the median relative equity move is 1.3-2.2%; a 10% month happened once in 84;
   - expected net per trade is +0.3 / +0.7 pips (EUR / GBP) and negative for AUD / NZD;
   - expected pooled t is about 1.35 against 3.34 needed.
   - **Not worth testing even if data existed.**
3. **2018-22 FX:**
   - 20 of the 240 pair-months S004 would need are cached (hashes verified);
   - **nothing downloaded** (no approved use; 220 files, about 3.2 GB).
   - It is labelled additional, partly examined development data, not a holdout.
4. **Time zone 2018-24:**
   - an independent FOMC clock test confirms the existing era rule: 2018 = New York time; 2019, 2021 and (weaker) 2022 =
     EU dates;
   - autumn mismatch weeks 2018-22 remain unverified.
5. **Next priorities:**
   - **Structural finding:** at 0.01 lot, costs are 23-39% of an hourly move but 1-3% of a weekly move.
   - **Ranked (none registered):** owner reads the platform specification; currency value (highest plausible after-cost
     value, probably underpowered); volatility overlay (risk study).

## Standing constraints (unchanged)
- **Risk limits:** P0 ($1,000) is the baseline; P1 is research only. $12.50 / $25 / $50 / $150.
- **Data and trading:** no 2025-26 FX prices; no live trading, accounts, payments, EA, credentials or risk-limit changes.
- **Broker facts:** actual broker swaps and the commission lot basis remain **UNKNOWN**.
