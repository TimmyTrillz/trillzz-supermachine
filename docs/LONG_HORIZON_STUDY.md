# 12-month, five-pair strategy comparison

Evaluate October 2025 through September 2026 on AUD/USD, NZD/USD, USD/JPY, USD/CHF and USD/CAD. Report October–March and April–September separately, with unchanged rules and no parameter selection between periods. Replay each strategy separately on $5,000 and run one combined account with a single open position. The combined account uses a fixed order of priority for pending signals: month-end, oil/CAD, then fix reversal.

| Strategy | Entry | Exit |
|---|---|---|
| London fix reversal | On Fridays at 16:05 London time, compare the last midpoint before 15:30 to the last midpoint before 16:05. Fade the largest proportional move if it is at least 0.10%. | 28-pip stop or 16:50 London market close. |
| Month-end calendar reversion | At 15:20 London time on the last weekday of each month, compare the quote to the corresponding previous month-end mark. Fade the largest proportional move if it is at least 0.80%. A missing month-end mark supplies no reference for the next month. | 45-pip stop or 16:40 London market close. |
| Oil/CAD | On Wednesdays at 14:45 London time, compare the latest eligible WTI observation to its prior 20 observations. The oil observation must be 10–17 calendar days old. Sell USD/CAD when oil is at least 5% above its average, and buy USD/CAD when it is at least 5% below. | 35-pip stop or 16:45 London market close. |

Use the last bid/ask quote in the minute strictly preceding each decision time. It must have a positive spread at or below 2.5 pips. Use 0.01 lots, the project’s $1,000 gross-notional and existing account risk rules, a 100 ms order latency and a 30 s fill timeout. Commission is $4 per lot per side and slippage is one tick per fill at baseline. Stress doubles both. Financing is zero for the intended intraday holding periods. These are research assumptions. The WTI series is a retrieved vintage, and the 10-day data buffer is a research assumption about timely availability. [London 4 p.m. FX benchmark](https://www.lseg.com/en/ftse-russell/benchmarks/wmr-fx-benchmarks) · [EIA WTI source via FRED](https://fred.stlouisfed.org/series/DCOILWTICO)

Screen the $400 phase-one and $200 phase-two targets sequentially on realized P&L with a balance reset after phase one and at least two separate trading days per phase. This comparison uses UTC trade dates. Actual provider reset, floating-equity and execution parity need independent MT5 validation. A backtest result does not establish future gains. [FundedNext objectives](https://fundednext.com/static/general-rules/cfds/trading-objectives)

## Reproduce

Use [HistData bid/ask ticks](https://www.histdata.com/f-a-q/data-files-detailed-specification/) with the fixed UTC−05:00 source clock. Keep Wednesday 14:43–16:55, Friday 15:28–17:00 and last-weekday-of-month 15:18–16:50 quote windows in the London time zone, combining overlapping windows on the same date. Stable-sort quotes within each source date by the supplied timestamp. If any pair has a backward jump over one second, drop that date across all pairs. Preserve source order for ties. One-second event-order ambiguities remain a data-quality limitation. Use the [portfolio settings format](PORTFOLIO_REPLAY.md). Provide the FRED CSV with `observation_date,DCOILWTICO` headers and enough data before October 2025 for the oil lookback. 

```text
python long_horizon_study.py --settings portfolio.json --oil wti.csv --quotes AUDUSD=audusd.csv --quotes NZDUSD=nzdusd.csv --quotes USDJPY=usdjpy.csv --quotes USDCHF=usdchf.csv --quotes USDCAD=usdcad.csv > long-horizon.json
```
