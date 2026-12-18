# Four-year, nine-pair strategy study

The study covers October 2022 through September 2026. It uses AUD/USD, NZD/USD, USD/JPY, USD/CHF, USD/CAD, USD/SGD, USD/NOK, USD/MXN and USD/ZAR. Run all rules unchanged in both two-year halves. No fitting or parameter selection uses either half.

| Strategy | Rule |
|---|---|
| Futures crowding | On Mondays, normalize noncommercial long minus short currency futures positions by open interest. Compare the latest eligible report to the preceding 26 reports. Fade the largest standardized extreme of at least 1.75 standard deviations. Use reports aged 60–70 calendar days as a publication buffer. USD/SGD and USD/NOK are outside this signal's futures universe. [CFTC Legacy Futures Only](https://publicreporting.cftc.gov/Commitments-of-Traders/Legacy-Futures-Only/6dca-aqww) |
| Treasury curve pulse | Buy USD if the two-year Treasury yield rose at least 12 basis points over five observations and rose at least 6 basis points more than the ten-year yield. Sell USD on the symmetric decline. Enter the lowest proportional-spread eligible pair. [Two-year yield](https://fred.stlouisfed.org/series/DGS2) · [Ten-year yield](https://fred.stlouisfed.org/series/DGS10) |
| Equity reversal | Buy AUD, NZD, MXN or ZAR against USD when the S&P 500 falls at least 3% over five observations and then rebounds at least 0.5% on the next observation. Sell the currency on the symmetric reversal. Use the lowest proportional-spread eligible pair. [S&P 500 daily close](https://fred.stlouisfed.org/series/SP500) |

The Treasury and equity rules use observations aged 3–8 calendar days. These are retrieved data vintages with modeling buffers. The buffers do not reconstruct the exact vintage known to traders on every date.

Each strategy enters at 15:30 UTC on a valid signal date and closes by stop or at 16:00 UTC. The decision uses the last positive-spread quote in the minute before entry and allows up to four basis points of spread. The stop is at least 15 pips and at least 25 basis points for crowding and equity reversal, or 20 basis points for the Treasury rule. Use the existing one-position portfolio. For simultaneous pending entries, combined-account priority is crowding, Treasury curve, then equity reversal.

Compare the existing fixed 0.01-lot, $1,000 notional account to a research-only risk-sized scenario capped at $4,000 notional. The latter can choose whole broker lot increments up to the existing $12.50 stop-risk cap, with the existing 0.25% equity constraint and simulated $300 free-margin allowance. The normal portfolio settings retain their $1,000 default. Both scenarios use $4 commission per lot per side, spread from the historical quotes and one tick of slippage per fill. Stress doubles commissions and slippage. The intended holding window is intraday, with no modeled financing charges. The fill timeout is 30 seconds and simulated latency is 100 ms.

Screen the observed realized path at $400 and then at $200 after a simulated phase change, with at least two trading dates per phase. A hit in this screen would require a separate account-reset replay and broker-specific native MT5 verification, including intratrade equity and execution. [FundedNext targets](https://fundednext.com/static/general-rules/cfds/trading-objectives)

## Reproduce

Keep 15:28–16:05 UTC on scheduled signal dates from the [HistData Generic ASCII bid/ask files](https://www.histdata.com/f-a-q/data-files-detailed-specification/). Convert the fixed UTC−05:00 timestamps to ISO format. Preserve the original files and stable-sort by their supplied timestamp, retaining order on ties. Exclude a date across all markets if a source quote moves backward more than one second. The seven previously normalized markets reuse their existing October 2023–September 2026 windows.

Provide Treasury and equity CSVs with `observation_date,DGS2,DGS10` and `observation_date,SP500` headers. The CFTC CSV needs the report date, contract code, open interest and noncommercial long and short counts. Allow a 26-report warmup before October 2022 for the CFTC data. Use the existing [portfolio settings](PORTFOLIO_REPLAY.md).

```text
python four_year_study.py --settings portfolio.json --rates treasury.csv --equity sp500.csv --cot cot.csv --quotes AUDUSD=audusd.csv --quotes NZDUSD=nzdusd.csv --quotes USDJPY=usdjpy.csv --quotes USDCHF=usdchf.csv --quotes USDCAD=usdcad.csv --quotes USDSGD=usdsgd.csv --quotes USDNOK=usdnok.csv --quotes USDMXN=usdmxn.csv --quotes USDZAR=usdzar.csv > four-year.json
```
