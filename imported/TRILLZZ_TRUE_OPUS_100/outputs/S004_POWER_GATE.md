# S004 power gate: result = FAIL (stopped before any event-study return)

Date: 2026-11-20. Model: claude-opus-5-5.

**Preregistration:** `outputs/s004/S004_POWER_GATE_PREREGISTRATION.md`
- sha256 `19229553…`, sealed 22:14:11Z, before any S004 FX statistic;
- `src/s004_power_gate.py` refuses to run if the hash differs (tested).

**Output:** `outputs/s004/s004_power_gate.json`, `FIX_HOUR_SPREADS.csv`.

**Computed:** counts, coverage, spreads and the RMS of fix-hour FX returns. **No equity signal was combined with any FX
return. No strategy or event-study return exists.**

## Result
| Condition | Result | Detail |
|---|---|---|
| **Q1 independent events ≥ 60** | **FAIL** | 24 month-ends in 2023-24. The four pairs on one month-end are one event |
| Q2 pre-fix FX prices | pass | Project bars cover broker 17:00-17:45 (= 15:00-16:00 London) on 100% of the 96 event × pair cells. HistData bid/ask is available on 6-8 sampled month-ends per pair |
| **Q3 equity coverage** | **FAIL** | Free licence-compatible daily data for USD only. None for EUR, GBP, AUD or NZD (S004_EQUITY_DATA_PROVENANCE.md) |
| Q4a cost < ceiling | pass | See the table below |
| Q4b power with 24 months | pass (EUR, GBP), fail (AUD, NZD) | Passes only against the generous 10%-move ceiling. With typical monthly equity moves it would not |

**Decision (preregistered): STOP.**
- No hypothesis frozen.
- No event study run.
- No strategy implemented.
- No pre-2023 FX or further equity data acquired.

## Fix-hour numbers (2023-24; event days = last UK business day; 15:00-16:00 London)
| Pair | RMS fix-hour return | Spread entry / exit (median) | Round-trip cost BASE | Ceiling (10% equity move = 14 bps) | MDE, 24 months | Independent months needed |
|---|---|---|---|---|---|---|
| EURUSD | 18.9 pips | 0.2 / 0.2 | 2.2 | 15.1 | 12.9 | 24 |
| GBPUSD | 20.0 | 1.0 / 0.85 | 2.9 | 17.7 | 13.7 | 21 |
| AUDUSD | 13.8 | 1.0 / 1.1 | 3.05 | 9.3 | 9.4 | 55 |
| NZDUSD | 12.6 | 1.1 / 1.0 | 3.05 | 8.5 | 8.6 | 60 |

## How to read this (beginner level)
- **Cost is not the blocker.** At the paper's generous "extreme month" size (a 10% equity move gives a 14 bps currency
  move: 15 pips on EURUSD), the effect is several times the 2-3 pip trading cost.
- **But a typical month is much smaller than 10%.** With a 3% relative equity move the paper's estimate is about
  4.5 pips on EURUSD. A detectable edge with 24 months must exceed about 13 pips. So **24 month-ends cannot
  distinguish a real typical effect from noise**. That is why Q1 requires at least 60 independent month-ends.
- **2023-24 alone is not adequate** (Q1).
- **Is pre-2023 intraday FX history needed?** Yes: at least 2020-2024, about 60 month-ends, for any test. Free bid/ask
  ticks exist at HistData for 2018-2022, but those years lie outside the project's development window, so using them
  is an owner protocol decision.
- **More FX history alone does not fix Q3.** Long equity history cannot help either without the four non-USD daily
  index series.

## Correction to the live chat summary
An interim message said the paper's effect was "a fraction of a pip" in a typical month. That was a units error:
14 bps is about 15 pips on EURUSD, not 1.5. The documented figures above are correct.
