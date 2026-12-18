# NZD/USD weekly trend

This candidate tests whether a daily trend persists for several days. It uses the last usable bid/ask midpoint strictly before 20:00 UTC as each weekday's daily mark. The quote must be within 90 seconds of the mark and its spread must be positive and at most 3 pips. Wait for 15 marks within 23 calendar days.

On Monday's mark, compare the five-mark and 15-mark averages. Buy when the faster average is at least 5 pips above the slower average and sell when it is at least 5 pips below. Put the stop at twice the mean absolute change between daily marks, with a 25-pip minimum. Round stops outward to the 0.00001 price grid. A planned entry must fit the $1,000 notional and $12.50 projected risk limits at 0.01 lots, including stressed costs, modeled financing and a 2-pip gap allowance. Schedule the market close at 16:00 UTC on Friday. The fill window is two minutes with 100 ms latency. Observed bid and ask determine all entry and exit prices, including stops.

Baseline uses one slippage tick per fill, $4 commission per lot per side, and $8 per lot per modeled rollover. Stress doubles those amounts. The study debits both sides for each 17:00 New York rollover held and applies three charges on Wednesdays. These are scenario assumptions. The target account's actual swap calendar, rates, commissions and drawdown calculation need broker validation.

Replay the July–December 2025 [HistData Generic ASCII bid/ask archives](https://www.histdata.com/f-a-q/data-files-detailed-specification/). Convert each compact timestamp to ISO format with the source's fixed `-05:00` offset, preserve bid/ask text and event order, and use the `timestamp,bid,ask` header. The raw October archive contained a backward jump from 19:59:59.347 to 19:00:00.132 on 26 October. The derived replay excludes the entire affected source date because the relative timing could not be reconciled. The original archive is preserved. Verify that no simulated trade crosses the excluded session.

```text
python nzd_weekly_trend.py --quotes nzdusd-2025-h2-quotes.csv --later-from 2025-10-01 > nzdusd-result.json
```

The rule is the same across both periods. Report the first three months and the later three months separately. Compare the peak of the later closed-trade P&L path with the $400 phase-one and $200 phase-two targets for the $5,000 MT5 evaluation. A peak below $400 fails the initial target screen for this sample. A peak above it would still need a sequential phase test with the provider's actual account rules.

## Historical results

| Cost profile | Jul–Sep 2025 trades | Jul–Sep net | Oct–Dec 2025 trades | Oct–Dec net | Oct–Dec peak |
|---|---:|---:|---:|---:|---:|
| Baseline | 10 | −$38.22 | 10 | −$10.27 | $0.49 |
| Stress | 10 | −$42.26 | 10 | −$15.27 | $0.00 |

The 5,784,028-row derived quote file passed the structural audit. No position carried across the excluded source day, and no position remained open at the end. The candidate failed the profit and target screens. SHA-256 `2130394ba8437fcd42dc2f23590a7b286665cdbe2e2d84c2514fe3e1d5b641c1`.
