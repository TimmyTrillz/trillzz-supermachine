# London opening-range reversal

The hypothesis is that a failed break of the first half-hour range can reverse far enough to cover spread, commission and slippage before 09:30 London time. These are fixed research rules for the first evaluation.

1. On weekdays, record the midpoint high and low from 08:00 up to 08:30 in the `Europe/London` time zone. Use only quotes with a positive spread of at most 1.5 pips. Skip the day if the range is outside 8–30 pips or the gap between usable quotes exceeds 60 seconds during range building or entry monitoring, measured from 08:00.
2. From 08:30 up to 09:15, watch for a midpoint at least 2 pips beyond either range boundary. Enter on the first subsequent qualifying quote whose midpoint is at least 1 pip inside both sides of the range. Buy after a break below the low and sell after a break above the high. Skip a day if both sides break before entry. Allow at most one entry signal per day.
3. Set a buy stop 2 pips below the lowest eligible bid since the break, or a sell stop 2 pips above the highest eligible ask. Round the protective stop outwards to the broker’s tick grid. Schedule a market exit at 09:30 London time. There is no profit target.

The signal time is the observed quote time. The replay engine fills on subsequent eligible quotes, applies configured costs and prioritizes active stops. A scheduled exit still needs a qualifying quote. Review expired exit signals and trades that carry past the session before interpreting results.

## Run the candidate

Use the same authentic quote export and [broker settings](BACKTEST.md) in both commands. Set `symbol` to `EURUSD` or `AUDUSD` and `signal_zone` to `UTC`. Set `quote_zone` to match the export. The signal generator creates a new file at the supplied output path.

```text
python strategy_london_reversal.py --quotes eurusd.csv --settings settings.json --output signals.csv
python backtest_offline.py --quotes eurusd.csv --settings settings.json --signals signals.csv > backtest.json
```

For a performance evaluation, record the data hashes, broker assumptions and chronological development and out-of-sample periods before reading results. Keep the strategy rules fixed for the out-of-sample run. Examine after-cost P&L, sample size, drawdown, concentration across dates, and sensitivity to higher costs, per the [validation gates](VALIDATION_GATES.md). A short historical run can verify quote handling and signal generation. Evidence of a durable edge requires a separate evaluation.

The fixed candidate failed its later EURUSD test and AUDUSD transfer test. See the [results and input fingerprints](LONDON_REVERSAL_RESULTS.md).
