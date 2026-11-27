# S-M01A one-shot replay result: account shut down 2013-09-16 (REJECT)

- Preregistration sealed 5ab97972. Ran once with `src/m01_tsmom_replay.py`.
- Outputs: `replay_result.json` and `replay_trades.csv`.
- Mechanics tests: `tests/test_m01_replay.py`.
- **Not evidence in either direction:** the M01 gate had already FAILED on power (72554366).

## What happened
| | |
|---|---|
| Trading period | 2011-02-01 to 2013-09-16, then shut down by the Sleeve C $300 overall limit |
| Trades | 96 (79 time exits, 14 stops, 3 closed by the shutdown, 0 targets) |
| Win rate | 44% |
| Net | **-$300.10** (gross -$234.84; costs $65.26) |
| Path | Up to **+$304** by 2011-08, then down about $604 to the shutdown |
| By year | 2011 +$13, 2012 -$168, 2013 -$145 |
| By pair | USDJPY +$119, USDCHF +$5; AUDUSD -$154, NZDUSD -$115, EURUSD -$79, USDCAD -$48, GBPUSD -$27 |
| Worst / best month | -$155 / +$224 |
| Limits | 0 entries rejected; 0 daily-limit events; 1 overall shutdown |
| Do nothing | $0 |

## Plain-English reading
- **The machinery worked.** Every trade risked $50, never more than 3 were open, the 4R target was set, and the
  $300 safety stop fired when it should.
- **The idea lost money even before costs** (gross -$235). Fees were not the reason.
- 2011-13 was a choppy period for currency trends (outside Japan's 2012-13 yen fall, which it did catch).
- A 4R target was never reached in a month. In practice the time exit closed almost every trade.

## Disclosed limitations and deviations
- **First trade month is 2011-02, not 2011-01.** The data starts 2010-01, so the first full 12-month lookback ends at
  month-end 2011-01.
- The script's "net per year" field divides by 14 years. The account traded only about 2.6 years before shutting
  down, which is about -$115 per active year.
- Swap debits use today's demo rates, and credits count as 0. Gaps beyond the stop are not modelled.
- The replay will not be rerun with changed rules. Months after the shutdown are not evaluated, as preregistered.
