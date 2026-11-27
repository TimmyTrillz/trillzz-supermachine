# S004 updated power assessment (about 84 month-ends, 2018-2024)

Date: 2026-11-20. Model: claude-opus-5-5.

**Run:** `python -I src/b7_s004_power.py` → `outputs/b7/s004_power_reassessment.json`, `RELATIVE_EQUITY_MONTHLY.csv`.

**Not computed:** no equity signal was combined with any FX return, and no directional S004 profit was calculated
(the data gate still fails).

**Assumption (deliberately optimistic):** the paper's slope (−0.0142: a 10% relative equity move gives 14 bps) is
taken as **true and unchanged** since 2012.

## Inputs
| Input | Source | Note |
|---|---|---|
| Relative equity performance (foreign − US) | OECD monthly share prices, 84 months 2018-01..2024-12 | Monthly **averages**; converted to point-to-point size by ÷ √(2/3) (random-walk approximation) |
| Fix-hour volatility | Project candles, 24 month-ends 2023-24: RMS 12.6-20.0 pips | Scaled **up** by the volatility-regime ratio of HistData March 2018-22 to 2023-24 at the same hour (1.34-1.72×; includes March 2020) |
| Costs | Batch-6 BASE: spread from HistData fix-hour quotes, 0.3 pip slippage per side, $0.14 commission per 0.01 lot | EUR 2.2, GBP 2.9, AUD 3.05, NZD 3.05 pips |
| Dependence | Cross-pair correlation of fix-hour returns on month-ends 0.56, so **1.5 effective pairs per month** (not 4). Cross-pair correlation of the equity signals 0.34. AR(1) of the signal 0.07-0.33 (GBP highest) | Month-ends are not treated as four independent observations |

## The real signal is small
| Pair | Median \|relative equity move\| | 90th percentile | Months ≥ 10% (of 84) | Expected gross per trade | BASE cost | **Expected net per trade** | Months where expected gross > cost |
|---|---|---|---|---|---|---|---|
| EURUSD | 1.3% | 3.4% | 0 | 2.5 pips | 2.2 | **+0.3 pips** | 45% |
| GBPUSD | 1.7% | 4.3% | 0 | 3.6 | 2.9 | **+0.7** | 51% |
| AUDUSD | 1.3% | 3.1% | 0 | 1.5 | 3.05 | **−1.6** | 10% |
| NZDUSD | 2.2% | 4.7% | 1 | 2.2 | 3.05 | **−0.9** | 30% |

**Reading:**
- The paper's "15 pips" applies to a 10% relative month. **That happened in 1 of 84 months.**
- A typical month implies 1.5-3.6 pips of expected move, about the same as the trading cost.
- **In money:**
  - EUR and GBP: +0.3 and +0.7 pips is **$0.03 and $0.07 per 0.01-lot trade**, about $1-2 a year combined.
  - AUD and NZD (the only legs P0's $1,000 notional allows): **negative** after costs.

## Power with 84 month-ends (preserved thresholds)
| Pair | Expected t (single pair, 84 m) | Smallest detectable net edge, 84 m | Typical effect ÷ detectable edge |
|---|---|---|---|
| EURUSD | 1.19 | 9.2 pips | 0.27 |
| GBPUSD | 1.21 | 12.6 | 0.29 |
| AUDUSD | 0.77 | 8.0 | 0.19 |
| NZDUSD | 1.23 | 7.4 | 0.29 |

- **All four pairs together:** expected t ≈ **1.35** (1.5 effective pairs). 80% power at t = 2.5 needs an expected t of
  3.34.
- **Without the regime adjustment** (2023-24 volatility only): about 2.1, still short.
- **What 80% power would need:** (3.34 / 2.1)² ≈ 2.5× to (3.34 / 1.35)² ≈ 6× the 84 months, i.e. about 18-43
  years of month-end intraday bid/ask data. That does not exist in free form. HistData tick history starts in the
  2000s for these pairs, and that start was not verified here.

## Preserved gate thresholds applied to 84 months
| Condition | Result |
|---|---|
| Q1 (≥ 60 independent month-ends) | **pass** (84) |
| Q2 | would pass: intraday FX exists free, at HistData |
| **Q3 (equity data)** | **FAIL** (EQUITY_SOURCE_FEASIBILITY.md) |
| Q4a | pass |
| Q4b (detectable edge + cost ≤ 10%-month ceiling) | passes for EUR and GBP, fails for AUD and NZD (≥ 2 pairs required, so it passes) |

**Overall: FAIL** (Q3).

**Why the preserved gate would have said "pass" without Q3:** its Q4b ceiling is the paper's extreme 10% month. The
actual distribution (0-1 such months in 84) shows that ceiling is far too generous. That threshold was frozen and is
**kept**, but the real economics above are reported alongside it.

## Limitations
- **Monthly averages:** the OECD monthly averages only approximate second-last-day returns.
- **Regime ratio:** based on March samples only.
- **β:** the paper's β is assumed true. A decayed effect would make every number above worse.
