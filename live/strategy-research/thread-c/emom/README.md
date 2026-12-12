# EMOM data pack (free FRED / OECD MEI data)

Built by the reviewer session on 2026-11-27 because FRED blocks automated downloads from the owner's laptop.
- **59 series**: 50 macro (5 variables × 10 economies) and 9 daily FX rates.
- Every file is hashed in `MANIFEST.csv`. Rows run 2000-01..2024-12; **no 2025+ rows** (checked when building).
- Variables follow Dahlquist & Hasseltoft (2020): activity = industrial production (IP), retail sales volume (RETAIL), unemployment rate (UNEMP, used inversely); inflation = CPI, PPI.

## Coverage (first → last observation; Q = quarterly)
| Country | IP | RETAIL | UNEMP | CPI | PPI |
|---|---|---|---|---|---|
| US | 2000-01→2024-04 | 2000-01→2023-12 | 2000-01→2024-12 | 2000-01→2024-12 | 2000-01→2022-12 |
| EA | 2000-01→2023-10 | 2000-01→2023-10 | 2000-01→2023-01 | 2000-01→2024-12 | 2000-01→2022-12 |
| JP | 2000-01→2024-03 | 2000-01→2024-01 | 2000-01→2024-12 | 2000-01→2021-06 | 2000-01→2022-04 |
| GB | 2000-01→2024-03 | 2000-01→2024-03 | 2000-01→2024-12 | 2000-01→2024-12 | 2008-12→2022-12 |
| CH | 2000-01→2023-10 (Q) | 2000-01→2024-03 | 2000-04→2024-10 (Q) | 2000-01→2024-12 | 2002-06→2022-12 |
| CA | 2000-01→2024-02 | 2000-01→2024-02 | 2000-01→2024-12 | 2000-01→2024-12 | 2000-01→2022-12 |
| AU | 2000-01→2023-10 (Q) | 2000-01→2024-01 (Q) | 2000-01→2024-12 | 2000-01→2024-10 (Q) | 2000-01→2023-01 (Q) |
| NZ | 2000-01→2023-10 (Q) | 2000-01→2023-10 (Q) | 2000-01→2024-10 (Q) | 2000-01→2024-10 (Q) | 2000-01→2022-07 (Q) |
| NO | 2000-01→2023-12 | 2000-01→2023-12 | 2000-01→2024-12 | 2000-01→2024-12 | 2000-01→2023-01 |
| SE | 2000-01→2023-12 | 2000-01→2023-09 | 2000-01→2024-12 | 2000-01→2024-12 | 2000-01→2023-02 |

FX daily (FRED H.10 noon buying rates, mid-market, not executable bid/ask): AUD=DEXUSAL, CAD=DEXCAUS, CHF=DEXSZUS, EUR=DEXUSEU, GBP=DEXUSUK, JPY=DEXJPUS, NOK=DEXNOUS, NZD=DEXUSNZ, SEK=DEXSDUS, all 2000-01-03 → 2024-12-31.

## Limitations (decide in the preregistration, before any returns are seen)
1. **The OECD MEI series were discontinued in 2022–2024.**
   - PPI ends 2022 for most economies (JP 2022-04, NZ 2022-07).
   - JP CPI ends 2021-06; EA unemployment ends 2023-01; IP and retail end 2023–2024.
   - With the 3-month lag, full-component signals exist only to about **2022-12**.
2. **Revised data, not vintages.** FRED/OECD MEI give the latest revised values. The paper's 3-month lag handles publication delay but **not revisions**, which is a look-ahead risk to disclose (likely shared with the paper's own data).
3. **Quarterly series** (CH IP and unemployment; AU IP, retail, CPI and PPI; NZ all five) must not be interpolated. Carry the latest released quarter forward, lagged so it is only used once it would have been published.
4. **GB PPI starts 2008-12**, so long lookbacks for GB PPI are unavailable until later. **EA IP and retail** are manufacturing and retail-trade volume indices (EA19 basis).
5. **FX rates are noon mid rates.** Costs must be added as stressed spread + C14 + swap (see the costs skill).

## Reviewer recommendation for the preregistration
- **Primary evaluation: 2010-01 → 2022-12** (13 years, full components). Power at Sharpe 0.57 ≈ 66%.
- **2023-01 → 2024-12:** diagnostic only, using an "available components" rule frozen in advance.
- **Missing component at month t:** the index = the average of the available components. If an index has no components, the country is excluded from that index's ranking that month.
