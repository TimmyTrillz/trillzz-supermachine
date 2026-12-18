# Three-year FX research study

Use AUD/USD, NZD/USD, USD/JPY, USD/CHF, USD/CAD, USD/SGD and USD/NOK bid/ask ticks from October 2023 through September 2026. The first 12 months fit the statistical model. Run the three frozen strategies and one combined account from October 2024 through September 2026. Live broker performance and a native MT5 implementation are separate validation steps.

| Strategy | Decision at 15:15 UTC | Protective stop |
|---|---|---|
| Volatility regime | Use the most recent eligible VIX observation dated at least three calendar days earlier. Buy USD against AUD, NZD, CAD or NOK if VIX is at least 20 and at least 120% of its preceding 20-observation median. Sell USD if the level is at most 85% of that median. Choose the lowest proportional spread among eligible pairs. | 35 pips or 25 basis points, whichever is wider |
| Liquidity rebound | Watch for a spread spike from 15:00 to 15:15. Require the maximum spread to reach at least three times the starting spread, three pips and three basis points. The spread has to return to within 1.5 times the starting spread at entry. Fade the largest proportional move that is at least eight pips and eight basis points. | 25 pips or 25 basis points, whichever is wider |
| Ridge forecast | Fit a separate four-coefficient ridge regression per pair using at least 100 first-year examples. The inputs are a constant, the 15-minute pair move, the move since the previous usable day's 15:15 mark, and the contemporaneous median USD move across at least four pairs. Label each example with that day's midpoint return to 16:00. Freeze coefficients for the next two years. Select the pair with the largest absolute forecast after modeled friction if it still exceeds one basis point. | 30 pips or 25 basis points, whichever is wider |

Decision marks use the last positive-spread bid/ask quote in the preceding minute. Its spread must be at most three basis points of midpoint. Exit at the protective stop or at 16:00 UTC. Use a single 0.01-lot position per account, a $1,000 gross-notional cap and the existing project risk checks. Baseline costs are $4 per lot per side and one tick of slippage. Stress doubles both. Use 100 ms latency, a 30-second fill timeout, and no financing charges for the intended intraday positions. A combined account prioritizes the VIX rule, then liquidity rebound, then the ridge forecast while entries are pending. [CBOE VIX via FRED](https://fred.stlouisfed.org/series/VIXCLS)

Compare the realized path to the $400 and $200 targets sequentially. Phase two starts with a fresh modeled balance after a qualifying phase-one day, with at least two separate trading dates in each phase. Report the two out-of-sample years separately as well as the full sequential screen. UTC trading dates and modeled costs are preliminary assumptions. A broker-specific pass also needs MT5 fill parity, floating equity, provider reset timing and actual costs. [FundedNext trading objectives](https://fundednext.com/static/general-rules/cfds/trading-objectives)

## Reproduce

Retain weekday quotes from 14:59 to 16:05 UTC from [HistData Generic ASCII bid/ask data](https://www.histdata.com/f-a-q/data-files-detailed-specification/). Express each source timestamp with its fixed UTC−05:00 offset. Stable-sort within source date using the supplied timestamps. Exclude a date across all pairs if any retained quote moves backward by more than one second. Keep source order for ties and preserve the original archives separately.

Use the [multi-pair portfolio settings format](PORTFOLIO_REPLAY.md). Supply the FRED CSV with `observation_date,VIXCLS` headers. Include at least 21 VIX observations before the first date on which the rule is evaluated.

The runner fingerprints the normalized quote windows before extracting two audited subsets. Feature quotes cover 14:59–15:15 UTC and the minute before 16:00. Execution quotes cover 15:14–16:05 UTC on dates when a fixed rule submitted a signal for the pair. This preserves the bid/ask sequence during intended holding windows without treating unused windows as fills. An expired exit or carried position would require additional coverage before the result could support promotion. The FRED input is a retrieved vintage with a fixed publication buffer.

```text
python multi_year_study.py --settings portfolio.json --vix vix.csv --quotes AUDUSD=audusd.csv --quotes NZDUSD=nzdusd.csv --quotes USDJPY=usdjpy.csv --quotes USDCHF=usdchf.csv --quotes USDCAD=usdcad.csv --quotes USDSGD=usdsgd.csv --quotes USDNOK=usdnok.csv > multi-year.json
```
