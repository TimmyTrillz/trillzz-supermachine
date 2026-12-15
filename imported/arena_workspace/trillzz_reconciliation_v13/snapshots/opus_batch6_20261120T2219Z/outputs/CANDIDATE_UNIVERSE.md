# Candidate universe and ID registry

IDs are assigned to mechanisms **before** testing, in batches. An ID is never reused, and its specification is never
changed after its results are seen. A later fix gets a NEW ID that references the old one.

Idea count and parameter-trial count are tracked separately. TRIAL_LEDGER.csv lists every configuration run.

## Batch 1: registered 2026-11-20, before any strategy P&L was computed
| ID | Mechanism family | Status at registration |
|---|---|---|
| S001 | Trend persistence (time-series momentum, multi-day) | to implement |
| S002 | Intraday momentum (London-open half hour -> late session) | to implement |
| S003 | Benchmark fixing / dealer inventory (post-London-fix USD reversal) | to implement |
| S004 | Month-end equity-hedge rebalancing flow | **BLOCKED_DATA** (needs equity indices) |
| S005 | Compression -> expansion at the London liquidity arrival (Asian-range breakout) | to implement |
| S006 | Low-liquidity Asian-session reversion (liquidity provision) | to implement |
| S007 | Cross-pair relative value (AUD vs NZD spread reversion) | to implement |
| S008 | Cross-sectional currency momentum (4 currencies) | to implement |
| S009 | Time-of-day segmentation (home currency weak in home hours) | to implement |
| S010 | Order clustering at round numbers (big-figure rejection) | to implement |

## Batch 2: registered 2026-11-20, before any batch-2 P&L was computed (engine v2)
| ID | Mechanism family | Status at registration |
|---|---|---|
| S011 | Monetary-policy uncertainty premium (FOMC-day short USD) | to implement |
| S012 | Macro-news transmission (US 08:30 ET shock continuation) | to implement |
| S013 | Month-end fix temporary price pressure (pre-fix move reversal) | to implement |
| S014 | Carry / interest differential | **BLOCKED_DATA** |
| S015 | Commodity terms-of-trade (AUD/NZD) | **BLOCKED_DATA** |
| S016 | Safe-haven / risk-off USD | **BLOCKED_DATA** |

Screened out without consuming an ID: X01-X06 (see BATCH2_RESEARCH_EVIDENCE.md).

## Batch 3: registered 2026-11-20, before any batch-3 return was computed (engine v5)
| ID | Mechanism family | Status at registration |
|---|---|---|
| S017 | Liquidity-provision premium after cross-pair stress (proxy), AUDUSD 3-day reversal | diagnostic first (BATCH3_FROZEN_REGISTER.md) |

## S018-S100: not yet originated
These slots are reserved. Each later batch registers its IDs here, with mechanism and sources, before running. If fewer
than 100 genuinely distinct mechanisms can be supported, the final count and the gaps will be stated in FINAL_STATUS.md.
No slot is filled with parameter variants of an earlier ID.

## Batch 4: registered 2026-11-20 15:51Z, before any batch-4 return was computed (outputs/v9/V9_PREREGISTRATION.md)
| ID | Mechanism family | Status |
|---|---|---|
| S018 | Policy-rate-differential change drift (H-RD), all four pairs, 5-day hold after the change is in force | **REJECTED** (4 of 5 gates failed; RATE_DIFFERENTIAL_EVENT_STUDY.md). No strategy file was created |
S019-S100 are not yet originated.

## Batch 5: registered 2026-11-20 16:15Z, before any batch-5 carry return was computed (outputs/CARRY_FROZEN_REGISTER.md)
| ID | Mechanism family | Status |
|---|---|---|
| S019 | Equally weighted 4-currency carry vs USD, monthly (Burnside et al.) | **RESEARCH ONLY**: theoretical return positive (C1), but not beyond USD exposure, not executable, no broker swap history. No strategy file |
S020-S100 are not yet originated.
