# Historical extended-data manifest (batch 7)

Date: 2026-11-20. Model: claude-opus-5-5.

**Authorisation:** free HistData FX bid/ask, 2018-01-01..2022-12-31, as **additional development data**.

**Not a holdout:** 2018-2022 March files were already examined (v11 spread study, v12 time-zone audit). They are
**not** untouched and are not labelled independent validation.

## What S004 would need
| Item | Count |
|---|---|
| Month-end fix hours 2018-2022 | 60 months × 4 pairs = **240 pair-month files** (each fix hour sits inside that month's monthly tick file) |
| Already cached (hash re-verified) | **20**: March 2018-2022 × 4 pairs (`outputs/b7/HISTDATA_2018_2022_INVENTORY.csv`) |
| Missing | **220**, about **3.2 GB** |
| Downloaded in batch 7 | **None.** The more important gap, the equity data (Q3), cannot be filled (EQUITY_SOURCE_FEASIBILITY.md), so the FX download would serve no approved test. Part B says not to download blindly |

## Cached 2018-2022 FX files (unchanged; hashes in `external_data/raw_ticks/HISTDATA_MANIFEST.jsonl`)
| Pair | Months cached | Coverage and gap records |
|---|---|---|
| AUDUSD, EURUSD, GBPUSD, NZDUSD | 2018-03, 2019-03, 2020-03, 2021-03, 2022-03 | QC per file in `outputs/v12/ticks_v12/TICK_QC.csv`. Intraweek gaps over 10 min in `outputs/v12/HISTDATA_MISSING_INTERVALS.csv` (source and UTC stamps) |

- **Location:** raw files stay **local only**; HistData states no redistribution licence.
- **Time zone:** the era-aware `HISTDATA_V12` conversion (HISTDATA_2018_2024_TIMEZONE_AUDIT.md).

## New data retrieved in batch 7 (all with explicit server-side upper bounds)
| Source | Series | Range | Purpose | Kept |
|---|---|---|---|---|
| FRED (OECD MEI) | SPASTT01US/EZ/GB/AU/NZ M661N | 2017-12..2024-12 (`coed=2024-12-31`) | Power estimate only: monthly averages | Local only; sha256 in `external_data/raw/equity/EQUITY_MANIFEST.jsonl` |
| FRED (probe only, nothing saved) | NASDAQ AU/NZ/GB/EU/NZ35 index probes | 2024-12-23..2024-12-31 | Existence check | Not saved |
| Federal Reserve website | FOMC calendars 2018-2022 | dates only | Clock test | Cited, not downloaded |

## Previously examined datasets (integrity record)
| Data | Status |
|---|---|
| Project M15 BID 2022-10-27..2024-12-31 | Development; examined throughout |
| HistData 2023-24 sample, plus 4 EURUSD audit months | Examined (v11, v12) |
| HistData March 2018-2022 | Examined (v11 spreads, v12 time zone, batch-7 FOMC clock test) |
| Fed H.10 1999-01..2022-09; official policy rates to 2024-12-31 | Examined (v9, v10) |
| FRED SP500 / NASDAQCOM samples 2024-Q4; ECB Euro Stoxx 50 monthly 2024-Q4 | Batch 6 samples |
| **2025-2026 FX prices** | **Never accessed.** The batch-6 incident (2026-10 monthly-average equity values shown by an unbounded ECB probe) is recorded in `outputs/s004/DATA_ACCESS_INCIDENT_LOG.md`. No recurrence in batch 7 |
