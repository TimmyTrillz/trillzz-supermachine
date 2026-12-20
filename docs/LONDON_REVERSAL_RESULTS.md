# London reversal historical results

**Status: NO-GO.** Both three-month tests lost money after modeled costs. The $5,000 Stellar Lite evaluation targets are $400 and $200 in phases one and two respectively. Neither three-month replay posted a positive cumulative closed-trade balance at any time. No MT5 trading program was promoted. [FundedNext Stellar Lite terms](https://help.fundednext.com/en/articles/17253939-stellar-lite-account)

| Test period | Quotes | Closed trades | Baseline P&L | Stress P&L | Baseline closed-trade drawdown |
|---|---:|---:|---:|---:|---:|
| EURUSD, 8–12 Dec 2025 pilot | 30,413 | 3 | +$0.12 | −$0.18 | $0.65 |
| EURUSD, Jan–Mar 2026 later period | 555,631 | 24 | −$7.35 | −$9.75 | $7.57 |
| AUDUSD, Apr–Jun 2026 transfer | 475,830 | 13 | −$2.92 | −$4.22 | $3.19 |

Drawdown uses closed trades and excludes intratrade floating equity. All fills were simulated. All positions closed within their entry date in both cost cases. The audit found no crossed quotes, malformed rows or decreasing timestamps. The AUDUSD sample contained 5,139 repeated timestamps. The replay retained their file order.

At an illustrative minimum of 0.01 lots with 100,000 units per lot, the lowest observed later-period EURUSD ask gave a notional of $1,142.61. That exceeded the project's $1,000 ceiling. The highest observed AUDUSD ask gave $726.48 at the same size. This screens only the notional ceiling. Actual MT5 contract fields, commission, margin availability and provider risk accounting require broker-specific evidence. The baseline replay applies the quote-side fill model independently of the account risk module. [Dukascopy's public MT5 lot specifications for comparison](https://www.dukascopy.com/swiss/english/forex/mt4-accounts/)

## Reproduce the runs

Use the [strategy and replay commands](LONDON_REVERSAL.md) with HistData Generic ASCII bid/ask tick archives. Use the available weekday quotes from 08:00 through 09:59:59.999 London time for each date range above. Interpret the source timestamps as fixed UTC−05:00, convert to UTC and preserve source row order. The normalized CSV uses the `timestamp,bid,ask` header, UTC ISO timestamps with millisecond resolution and LF line endings. Bid and ask text is preserved from the source rows. [HistData download](https://www.histdata.com/download-free-forex-data/), [format and timestamp specification](https://www.histdata.com/f-a-q/data-files-detailed-specification/)

Both cost profiles used 0.01 lots, USD accounting, a 0.00001 tick, 100 ms latency and a 5 s fill timeout. Baseline used one tick of slippage and $4 commission per lot per side. Stress doubled both. Financing was zero for the intraday replay. The illustrative contract used 100,000 units per lot, a 0.01 lot minimum and step, a 1 lot maximum and unit gain/loss conversion for USD-quoted pairs. The settings' base-to-account conversion and margin fields do not enter fixed-size replay P&L.

| Normalized CSV | SHA-256 |
|---|---|
| EURUSD pilot | `214291a6b49ccd3268be881c50d7d25c4154b656d5790a7c16bc42af749e1ddf` |
| EURUSD later | `e96fc047553a01d560109de146f90367cc10e6b443e191a4d0f00908c9cbfd88` |
| AUDUSD transfer | `f9bb06f6347b27c6019221848fa60b5cc8140c5082253df76981937b026e369e` |

## MT5 contract inspection

The [read-only chart script](../mql5/InspectResearchSymbol.mq5) reports the chart symbol's contract size, tick size, lot grid and MT5's minimum-lot profit and margin calculations. Open it in MetaEditor, compile it and run the script on the matching chart in a broker demo terminal. Its output appears in the Experts log. It uses the terminal's current quote and account currency. Historical specs and actual commission terms need separate records.

The script compiled locally in MetaEditor 5 build 6410 with zero errors and zero warnings. Its broker-specific output has yet to be checked on a connected demo terminal. [MT5 profit calculation](https://www.mql5.com/en/docs/trading/ordercalcprofit), [MT5 margin calculation](https://www.mql5.com/en/docs/trading/ordercalcmargin)
