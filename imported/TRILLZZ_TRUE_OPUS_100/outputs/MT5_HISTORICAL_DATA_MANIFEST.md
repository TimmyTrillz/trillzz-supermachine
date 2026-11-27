# MT5 demo-server historical data manifest

Date: 2026-11-24. Model: claude-opus-5-5.

## Source
| Item | Value |
|---|---|
| Provider | **MetaQuotes-Demo** (MetaQuotes Ltd.), via the owner's MT5 demo terminal (build 6327) |
| Exported by | `mql5/TRILLZZ_HistoryExport.mq5` v2 (read-only). Run on 2026-11-24 through `config/mt5/run_TRILLZZ_HistoryExport.ini` |
| Content | M15 **bid** OHLC, tick volume, `MqlRates.spread` (points; a bar-level stored value, **not** an execution tape), real volume |
| Window | 2010-01-01 00:00 .. **2024-12-31 23:59:59 server time (hard constant)**. 0 records after the cutoff were written or found |
| Files | 60 yearly chunks `external_data/mt5_demo/hist/<SYM>_M15_<YEAR>.csv` (4 pairs × 15 years), 85 MB, **1,487,450 bars** |
| Hashes | Per file in `outputs/mt5/HISTORY_MANIFEST.csv` (sha256), plus the terminal's `export_log.csv` |
| Resumable | Each chunk is written as `.part`, then renamed. Existing chunks are skipped on rerun. 0 leftover `.part` files |
| Licence | Data from a broker demo server; terms for redistribution were not checked. **Raw chunks stay local and are not included in the handoff**; the manifest, hashes and derived statistics are |

## Other MT5 exports (same server)
| File | Content |
|---|---|
| `external_data/mt5_demo/terminal_runs/history_availability.csv` | Counts and first/last times per symbol × timeframe × year, plus tick samples (no prices) |
| `external_data/mt5_demo/pilot/rates_*_M15_{201506,201903,202302,202405}.csv` | Pilot months |
| `external_data/mt5_demo/pilot/ticks_{EURUSD,AUDUSD}_20240513.csv` | One week of bid/ask ticks (183,836 and 181,541 quotes) |
| `TRILLZZ_spec_export_…csv`, `TRILLZZ_demo_costs_…csv`, `TRILLZZ_risk_tests_result.csv` | Phase 1 outputs |

## Provider identity of earlier project data (new finding)
The project's development candles (`DATA/*_M15_BID_DEV_ONLY.csv`, 2022-10..2024-12) are **byte-for-byte the
MetaQuotes-Demo M15 bars**. In all 8 overlapping pilot months (16,512 bars) the OHLC, tick volume and spread field are
100% identical (`outputs/mt5/project_vs_mt5_identity.json`). Earlier documents called the provider "undocumented"; it
is now established.

## Providers kept separate
| Provider | Data | Role |
|---|---|---|
| MetaQuotes-Demo | M15 bid bars 2010-2024 plus pilot ticks | Research history (this manifest) |
| HistData.com | Bid/ask ticks: March 2018-22 and the 2023-24 sample | Third-party quote and spread reference (own manifest, `HISTORICAL_DATA_SOURCE_AUDIT.md`) |
| Fed H.10 | Daily noon rates 1999-2022 | Earlier macro studies |

**No dataset merges two providers.** Every file and derived table names its provider.
