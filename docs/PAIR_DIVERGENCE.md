# AUD/USD and NZD/USD relative-value study

This candidate looks for one pair to catch up to the other when both are reacting to a common move. Take a midpoint mark on each pair immediately before 00:05 and 04:00 UTC. Each mark must come from the preceding 90 seconds and a positive spread at or below 1.5 pips. Compare the percentage changes on both pairs. If both rose and differ by at least 0.10 percentage points, buy the laggard. If both fell by amounts that differ by at least 0.10 percentage points, sell the stronger pair. Otherwise skip the day. Enter after 04:00 UTC, use a 22-pip protective stop from the decision quote and schedule a close at 08:00 UTC.

The portfolio uses 0.01 lots per pair, a single $5,000 USD account and a 2-pip gap allowance for entry risk screening. The order latency is 100 ms and the fill timeout is 30 seconds. Baseline uses $4 per lot per side and one tick of slippage on each fill. Stress doubles both. The study assumes no financing for the intended intraday holding period. Review missed exits and any overnight positions before interpreting the results.

Use [HistData Generic ASCII](https://www.histdata.com/f-a-q/data-files-detailed-specification/) bid/ask archives for April–September 2026 on both pairs. Retain the weekday 00:00–08:15 UTC market windows. Source timestamps use fixed UTC−05:00. Preserve the price text and quote order in each file. Run the fixed rules unchanged in both April–June and July–September and report the net result and the highest cumulative closed P&L in each. The two MT5 evaluation targets remain $400 and $200.

Before replaying, exclude complete UTC sessions from both feeds if either feed has decreasing timestamps in that session. The unscreened AUD/USD file had 13 decreases and the NZD/USD file had eight. The common exclusion list is 2026-06-29, 2026-06-30, 2026-07-08, 2026-07-29, 2026-08-11, 2026-08-20, 2026-08-26, 2026-09-02, 2026-09-04, 2026-09-08, 2026-09-09, 2026-09-24, 2026-09-25 and 2026-09-29. Original archives are kept separately.

```text
python pair_divergence.py --settings portfolio.json --quotes AUDUSD=audusd.csv --quotes NZDUSD=nzdusd.csv > divergence.json
```

Use the [portfolio settings format](PORTFOLIO_REPLAY.md), with UTC signals and a 0.00001 price tick on both markets.

## Historical results

| Period | Closed trades | Baseline net | Stress net |
|---|---:|---:|---:|
| April–June 2026 | 14 | −$3.14 | −$4.54 |
| July–September 2026 | 17 | −$1.80 | −$3.50 |

The portfolio completed 31 trades across the two pairs with no account rejections or overnight positions. The AUD/USD leg made $1.25 at baseline costs and lost $0.85 under stress. The NZD/USD leg lost $6.19 and $7.19 respectively. The combined realized P&L never rose above the starting balance in either period. The candidate failed the target screen.

| Screened input | Quotes | SHA-256 |
|---|---:|---|
| AUD/USD | 2,175,121 | `36ba9ef9bea1a95c89ff0094dbef4d7e5c309746cab9d04d0bdf4607ee5cdcd9` |
| NZD/USD | 1,988,621 | `d6f0b2e98e93e52e1ec05b376909e6f61e3981d2e93723fdea07c3a3d1b21c72` |
