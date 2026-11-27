# US Employment Situation continuation study

**Verdict: reject for EA design.** The scheduled release family fails the sample-frequency gate on its calendar alone. After applying the frozen rules, continuation also had negative mean net returns. November 2026 onward remained sealed.

## Official calendar and frequency

The event is the BLS Employment Situation release at 08:30 US Eastern. The public BLS annual schedules and archive establish **45 actual publications** from 2 January 2023 through 30 October 2026. The calendar uses the revised release of September 2025 data on 20 November 2025, the November 2025 report on 16 December, and the revised January 2026 report on 11 February 2026. BLS did not publish a separate October 2025 report during the lapse. Dates reflect publication, including the prior December reference month in each January. [BLS archive](https://www.bls.gov/bls/news-release/empsit.htm) · [2023 calendar](https://www.bls.gov/schedule/2023/home.htm) · [2024 calendar](https://www.bls.gov/schedule/2024/home.htm) · [2025 calendar](https://www.bls.gov/schedule/2025/home.htm) · [2026 calendar](https://www.bls.gov/schedule/2026/home.htm) · [BLS revised dates](https://www.bls.gov/bls/2025-lapse-revised-release-dates.htm)

At the normal **12 releases per year**, 100 independent release dates take about **8.3 years** before eligibility filters. The development window yielded 11.75 publications per year. Four releases lacked the required five-pip initial move. The same **41 dates qualified** in both cost cases, or **10.70 per year** and about **9.34 years per 100** at the observed rate. That fails the frozen minimum of 50 eligible stressed releases per year.

## Primary 30-minute outcomes

The forecast follows the sign of the initial five-minute move. Entry is the first eligible quote from 08:45:01 Eastern. Return is measured 30 minutes after the actual entry. All values are signed pips in the forecast direction. Gross executable return includes the spread. Net additionally deducts the $14-per-lot round-trip commission and stress surcharge where applicable. Excursions are median maximum favorable and adverse moves on the executable liquidation quote.

| Group | Observations | Signed midpoint | Gross executable | Net | Favorable / adverse |
|---|---:|---:|---:|---:|---:|
| All eligible releases, baseline | 41 | -0.81 | -1.08 | **-2.48** | 10.10 / 11.10 |
| All eligible releases, stress | 41 | -0.97 | -1.21 | **-3.73** | 10.10 / 11.10 |
| Matched releases, baseline | 2 | -9.73 | -9.80 | -11.20 | 6.10 / 16.05 |
| Matched controls, baseline | 2 | +7.53 | +7.50 | +6.10 | 12.05 / 4.25 |
| Matched releases, stress | 2 | -9.73 | -9.80 | -12.23 | 6.10 / 16.05 |
| Matched controls, stress | 2 | +7.53 | +7.50 | +5.10 | 12.05 / 4.25 |

The **matched event-minus-control net increment** was **-17.30 pips baseline** and **-17.33 stressed**. The exact weekday, quarter and direction match plus the eight-pip initial-move window identified just two pairs, one in 2024 and one in 2025. The baseline had 124 eligible control dates and stress had 112 before matching. Thirty-nine eligible release dates had no qualifying match in either case. The two matched release dates were 8 March 2024 and 20 November 2025. The matching controls were 9 February 2024 and 9 October 2025. The early move magnitude differed by 2.35 pips on average.

| Publication year | BLS releases | Eligible | Gross executable, baseline | Net baseline | Net stress |
|---|---:|---:|---:|---:|---:|
| 2023 | 12 | 11 | +5.01 | +3.61 | +2.55 |
| 2024 | 12 | 10 | -2.41 | -3.81 | -4.93 |
| 2025 | 11 | 10 | -0.17 | -1.57 | -3.36 |
| 2026 through October | 10 | 10 | -7.35 | -8.75 | -9.81 |

## Dependence and uncertainty

- There were zero overlapping holding windows within each cost scenario because the design uses one morning decision per date and unique control dates. Baseline and stress use the same 41 eligible release dates, with a changed entry timestamp on four dates. Those scenarios share information.
- For all eligible release dates, the 95% quarter-cluster bootstrap interval for mean net was **-7.26 to +2.82 pips baseline** and **-8.52 to +1.58 pips stressed** across 16 quarters.
- The matched bootstrap has only **two quarters**. Its stressed event-net endpoints were -22.95 to -1.50 pips and the paired increment endpoints were -34.05 to -0.60 pips. With two clusters these merely reproduce the observed endpoints and cannot support reliable inference. The broader all-eligible sample also leaves the true mean uncertain.
- The event is the opening information cluster. The timestamp-only news proxy cannot isolate payroll information from simultaneous releases near 08:30, and actual FundedNext calendar and execution remain unverified. The spread gates apply at entry, and stress includes the existing adverse cost model. [MT5 historical tick interface](https://www.mql5.com/en/docs/python_metatrader5/mt5copyticksrange_py) · [FundedNext instrument conditions](https://fundednext.com/general-rules/cfds/symbols-and-conditions)

The frozen profitability, matching-depth and frequency requirements failed. No EA or challenge simulation was advanced. The $12.50 planned risk and original Stellar Lite gates remain the reference for any later build.

[Frozen protocol](PROTOCOL.md) · [Reproduction](README.md) · [Next prompt](NEXT-PROMPT.md)
