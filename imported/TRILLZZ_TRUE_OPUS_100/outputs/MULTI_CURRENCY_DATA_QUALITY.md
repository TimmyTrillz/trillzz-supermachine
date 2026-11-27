# Multi-currency data quality (MetaQuotes-Demo, USDJPY, USDCHF, USDCAD, EURGBP)

Date: 2026-11-26. Model: claude-opus-5-5. Source: read-only MT5 scripts run on 2026-11-26 (terminal auto-updated to build 6331 before
the run). Pilot `run_TRILLZZ_HistoryPilot_new4.ini`, full export `run_TRILLZZ_HistoryExport_new4.ini`. Hard cutoff
2024-12-31 23:59:59 server time. Single provider (MetaQuotes-Demo); no other provider merged.

## Full export 2010-2024 (60 yearly files; SHA-256 in `external_data/mt5_demo/hist_new4_SHA256SUMS.txt`)
| Symbol | Files | Bars | After 2024 | Duplicates | Out of order | Off 15-min grid | OHLC errors | Missing weekday bars | Flat 1-tick bars | Jumps > 20 pips |
|---|---|---|---|---|---|---|---|---|---|---|
| USDJPY | 15 | 371,866 | 0 | 0 | 0 | 0 | 0 | 1,050 | 44 | 38 |
| USDCHF | 15 | 371,798 | 0 | 0 | 0 | 0 | 0 | 1,042 | 56 | 27 |
| USDCAD | 15 | 371,857 | 0 | 0 | 0 | 0 | 0 | 1,061 | 59 | 24 |
| EURGBP | 15 | 371,871 | 0 | 0 | 0 | 0 | 0 | 1,045 | 39 | 9 |

- Missing weekday bars are mostly holidays (about 70 per year per symbol, roughly 0.3% of slots).
- Jumps over 20 pips cluster where real events happened: USDJPY_M15_2024 (19), USDCHF_M15_2024 (7), USDJPY_M15_2023 (6), USDJPY_M15_2022 (6). The largest counts are the 2022-2024 yen moves (including the 2024 interventions); the 2015 files also show jumps, which fit the January 2015 SNB move. They are real market moves and are not removed.

## Server clock (most common last Friday bar, server time)
| Year | USDJPY | USDCHF | USDCAD | EURGBP |
|---|---|---|---|---|
| 2010 | 22:45 | 22:45 | 22:45 | 22:45 |
| 2011 | 23:00 | 23:00 | 23:00 | 23:00 |
| 2012 | 23:00 | 23:00 | 23:00 | 23:00 |
| 2013 | 22:45 | 22:45 | 22:45 | 22:45 |
| 2014 | 22:45 | 22:45 | 22:45 | 22:45 |
| 2015 | 23:45 | 23:45 | 23:45 | 23:45 |
| 2016 | 23:45 | 23:45 | 23:45 | 23:45 |
| 2017 | 23:45 | 23:45 | 23:45 | 23:45 |
| 2018 | 23:45 | 23:45 | 23:45 | 23:45 |
| 2019 | 23:45 | 23:45 | 23:45 | 23:45 |
| 2020 | 23:45 | 23:45 | 23:45 | 23:45 |
| 2021 | 23:45 | 23:45 | 23:45 | 23:45 |
| 2022 | 23:45 | 23:45 | 23:45 | 23:45 |
| 2023 | 23:45 | 23:45 | 23:45 | 23:45 |
| 2024 | 23:45 | 23:45 | 23:45 | 23:45 |

From 2015 the new symbols close at 23:45 server time, as the original four do (UTC+2/+3, EU rule). 2010-2014
differs and stays **unresolved**, so time-of-day gates use 2015-2024 only.

## EURGBP triangular consistency (EURGBP vs EURUSD / GBPUSD at the same server timestamp)
| Year file | Matched bars | Median (bp) | 99th pct (bp) | Max (bp) |
|---|---|---|---|---|
| EURGBP_M15_2010 | 24,684 | 1.60 | 3.37 | 13.3 |
| EURGBP_M15_2011 | 24,711 | 1.49 | 3.80 | 22.1 |
| EURGBP_M15_2012 | 24,704 | 1.36 | 3.55 | 12.8 |
| EURGBP_M15_2013 | 24,581 | 0.78 | 2.76 | 15.4 |
| EURGBP_M15_2014 | 24,580 | 0.69 | 2.86 | 22.5 |
| EURGBP_M15_2015 | 24,776 | 0.98 | 4.81 | 22.7 |
| EURGBP_M15_2016 | 24,897 | 0.99 | 5.49 | 65.9 |
| EURGBP_M15_2017 | 24,791 | 0.80 | 4.56 | 59.7 |
| EURGBP_M15_2018 | 24,812 | 0.76 | 5.12 | 19.3 |
| EURGBP_M15_2019 | 24,784 | 0.90 | 4.97 | 56.4 |
| EURGBP_M15_2020 | 24,901 | 0.79 | 6.09 | 39.6 |
| EURGBP_M15_2021 | 24,913 | 0.48 | 5.68 | 24.6 |
| EURGBP_M15_2022 | 24,912 | 0.46 | 7.23 | 25.0 |
| EURGBP_M15_2023 | 24,824 | 0.31 | 6.52 | 43.2 |
| EURGBP_M15_2024 | 24,897 | 0.73 | 6.32 | 28.1 |

Median below 2 bp in every year: the cross is internally consistent with the two USD legs.

## Bar spread field and pilot ticks
| Pilot file | Ticks | Zero-spread ticks | Median spread (pips) | 90th pct | 99th pct |
|---|---|---|---|---|---|
| ticks_EURGBP_20240513 | 146,175 | 45,008 | 0.2 | 0.4 | 4.3 |
| ticks_USDJPY_20240513 | 237,332 | 165 | 0.7 | 0.9 | 4.5 |

- The bar `spread` field is zero in up to 90% of pilot bars (recent years). It is **not used for costs**.
- EURGBP ticks were missing from the 1-hour March samples (0 of 15 years), but the May 2024 pilot window did return
  EURGBP ticks. This is a sampling or server-side gap, not evidence of a costless market.
- USDCHF and USDCAD tick history: 13 of 15 sampled years (none in 2010-2011).

**Verdict:** the M15 data for all four symbols is fit for unconditional (power) research from 2015-2024. It is not an
execution tape.
