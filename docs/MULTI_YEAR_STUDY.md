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

## Out-of-sample results

| Rule | Trades | First year baseline | Second year baseline | Two-year baseline | Two-year stress |
|---|---:|---:|---:|---:|---:|
| Volatility regime | 93 | +$23.12 | −$6.47 | +$16.65 | +$7.88 |
| Liquidity rebound | 57 | −$13.16 | −$2.11 | −$15.27 | −$20.45 |
| Ridge forecast | 213 | −$10.72 | −$43.41 | −$54.12 | −$73.54 |
| Combined account | 280 | −$1.87 | −$42.43 | −$44.30 | −$70.00 |

First year is October 2024–September 2025. Second year is October 2025–September 2026. Both cost profiles closed the same number of trades. The combined account traded all seven pairs. Every individual and combined run failed the $400 Phase 1 screen. The highest realized peak was +$26.23 in the combined baseline, and all positions were closed at the end. Phase 2 was never reached.

### The carried trade

A 15 November 2024 USD/CAD short contributed $10.20 of baseline profit and $10.11 under stress to both the volatility rule and the combined account. Its 16:00 UTC close order expired during a source gap. In a separate 429,827-quote audit of the complete source window, the first available quote after the intended exit was 20:00:00.069 UTC, and the source had no triggering stop quote before the 21 November exit. The extended holding period and financing were outside the intended intraday setup.

Excluding this trade from the recorded ledger as a sensitivity check leaves the volatility rule at +$6.45 baseline and −$2.23 stressed. Alternatively, charging six modeled rollover units at $0.08 baseline or $0.16 stressed per 0.01-lot unit leaves it at +$16.17 and +$6.92. These simple sensitivities preserve the other recorded trades and do not rerun excluded signals. Actual broker swap, stop behavior during the gap and floating equity remain unverified. Continuous-input SHA-256 `cc1e1ce2e62f390e84dc8a6bda3b44e47ea56b49c252a290a5246e0880503c57`.

### Data fingerprints

All extracted decision and execution files passed the structural audit. The audit covered 11,598,180 feature records and 2,678,404 execution records, with some overlap across the subsets. There were 1,570 backward steps of one second in the normalized source windows. Stable sorting retained source order on ties. No windows were discarded for backward steps over one second. The statistical model fitted all seven pairs using only dates before October 2024.

| Pair | Normalized source SHA-256 |
|---|---|
| AUD/USD | `51be6042e8f10dc8362a4488ac1643e5bc71dcbc6b1adc83f564c283f3ded50d` |
| NZD/USD | `e598bf816335ed28e64d6ac9d42daa3a5e256604f316683984a344b6c66b0c2c` |
| USD/JPY | `3e7cc7fb69e8593edadeb9842b31cd938fa35950893014e2a69b1b842a8bce32` |
| USD/CHF | `cb0176a489cf9880f8b3e5f60b8f5a278876a6376757d95d51e80679cdd4dd0b` |
| USD/CAD | `807ddf47b5cd2222211f2255c05a31d08bf138d4cea3913116c815037e7c5083` |
| USD/SGD | `e1ad4235b1615f58ebf4ef4c3f53688fc88313b9ca767a04de197deee80b3826` |
| USD/NOK | `7aca05cfe0f67fbe962bd3992964aaa5b8b8110a83d22c767008bd44141f56be` |
| VIX CSV | `a883823efb68e1d71458df26efb54614baa7e65c0fa9a33c9f7d43bff19cfa1b` |
