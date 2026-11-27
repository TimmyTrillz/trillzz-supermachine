# EUR/USD US cash-open continuation study

**Verdict: reject for EA design.** Frequency and matching cleared the frozen gates. Following the first move after the equity open lost money before modeled commission and in every development year after costs. November 2026 onward remained sealed.

The study used the EUR/USD midpoint move from 09:30 to 09:45 New York time. A move of at least four pips set the direction. The forecast was scored 30 minutes after the first spread-eligible entry. Controls use the same 15-minute move rule in the later 10:30–10:45 slot. The protocol and NYSE calendar were frozen first. The preflight read formation and entry data, then hashed all statuses and matches before the separate forward-window read. [Exact frozen rules](PROTOCOL.md) · [NYSE trading hours](https://www.nyse.com/trade/hours-calendars)

## Calendar and preflight

There were **961** cash-open dates, including early-close dates with an ordinary morning opening. Counts were 250 in 2023, 252 in 2024, 250 in 2025 and 209 through October 2026. The fixture includes the January 2025 exceptional closure. [NYSE 2023–2025 calendar](https://ir.theice.com/press/news-details/2022/NYSE-Group-Announces-2023-2024-and-2025-Holiday-and-Early-Closings-Calendar/default.aspx) · [NYSE 2024–2026 calendar](https://ir.theice.com/press/news-details/2023/NYSE-Group-Announces-2024-2025-and-2026-Holiday-and-Early-Closings-Calendar/default.aspx) · [NYSE January 2025 closure notice](https://s2.q4cdn.com/154085107/files/doc_news/The-New-York-Stock-Exchange-Will-Close-Markets-on-January-9-to-Honor-the-Passing-of-Former-President-Jimmy-Carter-on-National-Day-of--IGCRS.pdf)

| Counts and coverage | Baseline | Stress |
|---|---:|---:|
| Preflight event entries | 349 | 331 |
| Preflight eligible controls | 503 | 464 |
| Preflight pairs and coverage | 305 / 87.4% | 284 / 85.8% |
| Events with a 30-minute outcome | 347 | 329 |
| Intact pairs and coverage of outcome-eligible events | 301 / 86.7% | 281 / 85.4% |
| Eligible events per year | 90.59 | 85.89 |
| Years for 100 eligible dates at this pace | 1.10 | 1.16 |

The freeze required 50 stressed events per year and 60% pair coverage in both scenarios. Missing exit quotes did not cause rematching.

## Outcomes and excursions

Returns are signed pips in the forecast direction. Gross executable P&L includes recorded bid/ask spread. Net deducts modeled commission and stress costs. Excursions are median maximum favorable and adverse moves on the liquidation quote.

| Group | N | Signed midpoint | Gross executable | Net | Median favorable / adverse |
|---|---:|---:|---:|---:|---:|
| All open events, baseline | 347 | -0.57 | -0.87 | **-2.27** | 6.60 / 7.20 |
| All open events, stress | 329 | -0.28 | -0.51 | **-3.03** | 6.60 / 7.00 |
| Matched open events, baseline | 301 | -0.76 | -1.07 | -2.47 | 6.50 / 7.20 |
| Matched later-slot controls, baseline | 301 | -0.88 | -1.17 | -2.57 | 5.20 / 6.60 |
| Matched open events, stress | 281 | -0.35 | -0.59 | -3.10 | 6.60 / 7.10 |
| Matched later-slot controls, stress | 281 | -0.94 | -1.15 | -3.65 | 5.30 / 6.60 |

The matched event-minus-control net increment was **+0.10 pips baseline** and **+0.55 pips stressed**. The stressed 95% quarter-bootstrap interval was **-0.98 to +2.17 pips**, leaving an uncertain advantage versus the later slot. The stressed all-event interval was **-4.55 to -1.52 pips**. Baseline all-event interval was -3.90 to -0.64 pips. The results use 16 calendar-quarter clusters.

| Year | Baseline dates | Baseline mean net | Stressed dates | Stressed mean net |
|---|---:|---:|---:|---:|
| 2023 | 110 | -2.10 | 110 | -3.16 |
| 2024 | 84 | -1.29 | 84 | -2.44 |
| 2025 | 86 | -3.32 | 68 | -3.07 |
| 2026 through October | 67 | -2.43 | 67 | -3.50 |

## Dependence and scope

There were zero overlapping holding windows within each cost scenario, including the unused control pool. There were six intact same-date pairs in each scenario. Calendar-quarter resampling keeps same-date records and within-quarter matches together. The baseline and stress event samples share 329 dates. The stressed mean absolute formation-size gap was 0.58 pips. The later-slot control occurs at a different clock time and can differ in liquidity, macro-calendar exclusions and flow. The paired increment is descriptive.

The archived news proxy and MetaQuotes-Demo quotes remain approximations of FundedNext's calendar and execution. The modeled commission is $14 round trip per standard lot. Stress uses the tighter spread gate, another 0.5 pip per side and half the observed entry spread. [MT5 historical tick interface](https://www.mql5.com/en/docs/python_metatrader5/mt5copyticksrange_py) · [FundedNext instrument conditions](https://fundednext.com/general-rules/cfds/symbols-and-conditions)

The frequency, match coverage and quarter-count gates cleared. The profitability, confidence-bound and year-repeatability gates failed. This remains an event study. The original $12.50 planned risk and Stellar Lite gates stay in place for any later EA.

[Reproduce](README.md) · [Next copy-paste prompt](NEXT-PROMPT.md)
