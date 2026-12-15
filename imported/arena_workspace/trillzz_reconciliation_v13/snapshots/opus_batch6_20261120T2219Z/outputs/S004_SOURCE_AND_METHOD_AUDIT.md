# S004 source and method audit: Melvin and Prins, equity hedging at the London 4 pm fix

Date: 2026-11-20. Model: claude-opus-5-5.

## What was read
| Version | Status |
|---|---|
| **Published:** Melvin, M. and Prins, J. (2015), "Equity hedging and exchange rates at the London 4 p.m. fix", *Journal of Financial Markets* 22, 50-72, doi:10.1016/j.finmar.2014.11.001 | **Not read** (paywalled; no purchase authorised). Bibliographic details from IDEAS/RePEc |
| **Draft:** "Equity hedging and exchange rates at the London 4pm Fix", Nov 2013, ECB Third FX Workshop (ecb.europa.eu conference page; author-distributed) | **Read in full**, including tables 1-3, the regressions, the conclusion and the appendix |

**How the draft was read:** a stdlib text extractor (`src/tools/pdf_text_stdlib.py`), because the web-fetch tool could
not decode it.

**Kept locally only, not redistributed:**
- the PDF: `external_data/literature/Melvin_Prins_2013_ECB_FX_workshop_draft.pdf`, sha256 `606a6c40…`;
- the extracted text.

**Where text was lost:** some equation symbols and a few sentence fragments were lost in extraction. Nothing below
relies on a lost passage, and no detail is filled in from memory.

**Caveat:** the published 2015 version may differ (sample end, specification, tables). Every statement below refers to
the **2013 draft**.

## Mechanism (draft §1-2)
1. **Who hedges:** international equity managers who hedge the currency exposure of foreign equity holdings. The most
   common practice is to adjust hedges **once a month, on the last business day**, at the WM/Reuters **4 pm London
   fix**, because the fix is their benchmark and banks guarantee execution at it.
2. **Protocol:**
   - the manager values holdings at the **equity close one day before month-end**;
   - computes the change since last month;
   - gives the hedge trades to the bank **an hour or more before** the fix.
3. **Direction:** if country *i*'s equities rose, foreign holders must sell more of currency *i* forward to stay
   hedged, so currency *i* is predicted to **depreciate** into the fix. The relationship between equity performance and
   the currency is negative.
4. **Theory:** an appendix adapts Hau and Rey (2006), replacing rebalancing with full hedging.

## Predictive variable, dependent variable and sample (draft §3, §5.1)
| Item | Draft specification |
|---|---|
| Equity signal | Log return of each country's **Datastream Total Market index** (TOTMKUS, TOTMKEM, TOTMKUK, TOTMKAU, TOTMKNZ, …) from the **first to the second-last day of the month**, close to close. The draft does not state price vs total-return treatment |
| Relative signal (panel) | Equity and currency returns are **demeaned against the cross-section** of the 10 countries. The USD return is minus the cross-sectional mean, so the USD is treated like any other currency |
| FX return | Log change of **5-minute TWAPs** from leading electronic brokerages, **15:00 to 16:00 London** on the last day of the month. A positive value means the currency strengthened |
| Currencies | USD, EUR, JPY, GBP, CAD, AUD, SEK, NOK, CHF, NZD |
| Sample | 2004-04-28 to 2012-12-31 (8.66 years, about 104 month-ends) |
| Main result | Panel slope **−0.0142** (p < 0.01), R² = 0.03, F = 25.5. A 10% relative equity appreciation gives about 14 bps of currency depreciation in the fix hour |
| Reversal (§5.2) | Next-day return from 16:00 to noon, regressed on the 15:00-16:00 return. Coefficient −0.339 on all days and −0.387 extra on month-ends, so about **72%** of the fix-hour move reverses by noon the next day |
| Supporting evidence | (i) Fix-window volatility rises with the absolute month-to-date equity return (Table 1; panel p = 0.03 for the month-end interaction). (ii) NBFI FX volume is 1.39× (NZ) to 2.36× (EU) higher on month-end days (Table 2). (iii) Month-end NBFI volume rises with absolute equity moves: significant for US, EU, JP and SE; **not** for GB (p 0.61) or **NZ** (negative coefficient, p 0.76); AU p 0.02 (Table 3) |
| Per-currency fix-hour regressions | **Not reported in the draft.** Only the panel result is given |

## Limitations (stated or evident)
- **Published version not read:** it may differ from the draft.
- **Panel-only main result:** no per-currency evidence for AUD, EUR, GBP or NZD direction.
- **Weak link for commodity currencies:** the draft cites Chaban (2009) finding the equity-FX link weak for AUD, CAD and
  NZD. NZ month-end flows do not respond to equity moves (Table 3).
- **Era:** the sample ends in 2012. The fix methodology changed after the 2013-15 fix investigations (the WM/R window
  was widened from 1 to 5 minutes in Feb 2015; this is from general knowledge and is **not stated in the draft**).
- **Pre-positioning:** the authors note that hedging flows are understood by the market and "should be at least
  partially priced in".
- **Not available to the project:** proprietary data (EBS/Reuters TWAPs, Datastream indices, NBFI flows).

## Distinct from the rejected fix-time strategies
| ID | What it tested | Relation to S004 |
|---|---|---|
| S003 (rejected) | USD weakens 1-2 h **after** the daily fix, on every day | Unconditional, daily, post-fix. S004 is conditional on **equity performance**, month-end only, **pre-fix** |
| S013 (rejected) | On month-end, the pre-fix move is partly reversed **after** the fix | Uses the price move itself as the signal. S004's signal is **external** (equity returns known a day earlier) and predicts the **direction** of the pre-fix move |
| S004 | Equity-hedging flow direction, from relative equity returns to the second-last day | Distinct flow mechanism with a predetermined signal |

The draft's §5.2 reversal result is the mechanism S013 tried to trade. It was rejected there and is **not** revisited.
