# Expanded-universe gates: partial results (sealed `8134f2b8…`)

Date: 2026-11-24. Model: claude-opus-5-5. No returns were computed.

| Gate | Status | Exact reason |
|---|---|---|
| **X1: Tokyo-fix USD demand in USDJPY** | **PENDING** | Needs the USDJPY M15 pilot and export. The MT5 terminal has been open since 17:57 under another session (its journal shows scripts `TrillzzThreePairDemoTickExportV1_1` and `TrillzzIssue21ReadOnlyPrecheck`, which are not part of this workspace). A startup-file run cannot start while another instance holds the data folder, and the other session's terminal was not closed |
| **X2: dollar-neutral G7 carry** | **FAIL (data, D2)** | No historical financing (broker swap) series exists for any account. The demo provides only today's swap snapshot, which is rate-revealing and not historical. This is the same blocker that left S019 RESEARCH ONLY. D1 (official policy rates for JP/CH/CA ≤ 2024) is obtainable but was not downloaded, because D2 already fails. Power (information only): even a literature Sharpe of 0.9 over 15 years gives an expected t of 0.9 × √15 = 3.49 < 3.72 |
| **X3: safe-haven rotation (JPY/CHF vs AUD/NZD/CAD)** | **FAIL (data, D)** | No licence-verified free daily equity-stress series was found (batch 7: FRED index series are "pre-approval required"; S&P 500 is personal use only). FX-price proxies are not allowed by the frozen rule |

## Demo availability for the new symbols (measured; no prices written)
| Symbol | M15 bars per year, 2010-2024 | Tick samples (1 h, each March) |
|---|---|---|
| USDJPY | 24,587-24,916, every year | 13 of 15 years (none 2010-2011) |
| USDCHF | 24,583-24,915, every year | 13 of 15 |
| USDCAD | 24,589-24,916, every year | 13 of 15 |
| EURGBP | 24,587-24,915, every year | **0 of 15**: no tick history returned |

**Superseded 2026-11-26:** X1 has now been computed: **FAIL** (needs 4.46 vs 2.41 pips). Final results in `outputs/EXPANDED_UNIVERSE_POWER_GATES.md`.
