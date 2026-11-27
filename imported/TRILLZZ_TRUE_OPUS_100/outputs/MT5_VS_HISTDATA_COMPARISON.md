# MetaQuotes-Demo (MT5) vs HistData vs project candles

Date: 2026-11-24. Model: claude-opus-5-5. These are three providers, never merged.

## 1. Prices and clock (pilot months; per-day best whole-hour UTC offset of the MT5 server)
| Pair | Month | Days where best offset = EU-DST rule (vs HistData) | Median \|close diff\| vs HistData | vs project candles |
|---|---|---|---|---|
| AUDUSD | 2019-03 / 2023-02 / 2024-05 | 21/21, 20/20, 23/23 | 0.5 / 0.5 / 0.3 pips | 0.0 (identical) |
| EURUSD | same | 21/21, 20/20, 23/23 | 0.3 / 0.2 / 0.1 | 0.0 |
| GBPUSD | same | 21/21, 20/20, 23/23 | 0.4 / 0.3 / 0.2 | 0.0 |
| NZDUSD | same | 21/21, 20/20, 23/23 | 1.2 / 0.45 / 0.2 | 0.0 |

- **Clocks:** the MT5 and HistData clocks agree on every day once HistData uses its verified era convention.
- **Prices:** differences of 0.1-1.2 pip are normal between providers.
- **Project candles:** identical to MetaQuotes-Demo bars (OHLC, tick volume and spread field match exactly on 16,512
  bars).

## 2. Spreads, week of 13-17 May 2024
| Pair | HistData bar-close spread (median / p90) | MT5 tick spread (median / p90 / p99) | MT5 zero-spread quotes | MT5 bar `spread` field median |
|---|---|---|---|---|
| EURUSD | 0.2 / 0.4 pip | 0.2 / 0.3 / 3.2 | 27% (48,520 of 181,541) | 0.0 (83% zero) |
| AUDUSD | 0.9 / 1.2 | 0.5 / 0.7 / 2.1 | 0.01% | 0.2 |

**Reading:**
- **EURUSD:** MT5 demo quotes match HistData at the median, but a quarter are zero-spread. That's typical of a demo feed
  and **not** evidence of real fills.
- **AUDUSD:** the demo is narrower than HistData.
- **Costs:** research keeps the wider HistData-based values. Using the demo feed would flatter costs.

## 3. Coverage
| | MetaQuotes-Demo | HistData (authorised) | Project candles |
|---|---|---|---|
| History | 2010-2024 M15 (verified clock 2015+); ticks from 2012 | March 2018-22 plus the 2023-24 sample, plus 4 EURUSD audit months | 2022-10..2024-12 M15 (= MetaQuotes-Demo) |
| Bid/ask | Ticks (pilot week only exported) | Yes (ticks) | Bid only |
| Gaps | Holidays; 2014-05-01 outage | Feb/May 2023 provider outages | Same as MetaQuotes-Demo |
