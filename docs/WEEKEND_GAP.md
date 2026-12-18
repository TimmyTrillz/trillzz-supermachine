# Four-pair weekend-gap test

This study tests whether a weekend jump in AUD/USD, NZD/USD, USD/JPY, or USD/CHF reverses during Monday trading. It measures an initial gap from the last usable Friday quote before 20:00 UTC to the last usable quote before 00:20 UTC on Monday. The Friday quote must come from the preceding three minutes and the Monday quote from the preceding minute. Both spreads must be positive and no wider than 2.5 pips.

For a downward gap, the Monday ask must sit at least eight pips below Friday's midpoint. For an upward gap, the Monday bid must sit at least eight pips above it. Rank eligible pairs by the percentage gap from that midpoint, break ties by symbol, and take one trade against the largest gap. The stop is 25 pips from the Monday decision quote. Signal a close when the executable side reaches Friday's midpoint, or at 07:00 UTC Monday if that never occurs. All fills use subsequent bid/ask quotes from the selected pair. An opening signal and a close signal can both expire without a fill.

The simulation uses 0.01 lots, one shared USD account, a $1,000 notional cap, and the existing stop-risk, loss and margin checks. For USD/JPY and USD/CHF, notional is in base USD and replay P&L is converted from quote currency at exit bid/ask, using the adverse side for each sign. The simulated order latency is 100 ms and the timeout is 30 seconds. Baseline applies one tick of slippage per fill and $4 commission per lot per side. Stress doubles those amounts. Both assume no financing for the intended Monday intraday hold.

Use the fixed rules on April–September 2026. Report April–June and July–September separately. Neither period is used for parameter selection in this study. Compare peak closed-trade P&L with the $400 Phase 1 target for the $5,000 MT5 evaluation. Evidence of passing Phase 1 would still require modeling the actual balance reset and the subsequent $200 Phase 2 target. [FundedNext evaluation terms](https://help.fundednext.com/en/articles/17253939-stellar-lite-account)

## Reproduce

Keep Friday 19:55–20:00 UTC and Monday 00:00–07:15 UTC from [HistData Generic ASCII ticks](https://www.histdata.com/f-a-q/data-files-detailed-specification/). Express the source clock with its fixed UTC−05:00 offset and retain source price text and quote order. Exclude any weekend on all four markets if any source window for that weekend contains decreasing timestamps. Review positions left open or carried beyond the Monday window before interpreting the P&L.

The excluded UTC Monday dates were 2026-06-29, 2026-07-06, 2026-07-13, 2026-08-03, 2026-08-10, 2026-08-24, 2026-08-31, 2026-09-07, 2026-09-14, 2026-09-21 and 2026-09-28. The original quote archives are preserved.

```text
python weekend_gap.py --settings portfolio.json --quotes AUDUSD=audusd.csv --quotes NZDUSD=nzdusd.csv --quotes USDJPY=usdjpy.csv --quotes USDCHF=usdchf.csv > weekend-gap.json
```

Use the [portfolio settings format](PORTFOLIO_REPLAY.md), UTC signals and a tick size of 0.001 for USD/JPY and 0.00001 for the other pairs.

## Historical results

| Period | Closed trades | Baseline net | Stress net |
|---|---:|---:|---:|
| April–June 2026 | 11 | −$2.32 | −$3.40 |
| July–September 2026 | 3 | −$3.33 | −$3.64 |
| Total | 14 | −$5.66 | −$7.04 |

All four markets traded. There were no overnight positions, expired fills or account rejections. The highest cumulative closed-trade profit was $4.04 at baseline costs and $3.65 under stress. The candidate failed the target screen.

| Screened input | Quotes | SHA-256 |
|---|---:|---|
| AUD/USD | 260,163 | `1be7f66e4c5b94166959f9151f3c7470104339054ad258520c9d4a3e7e01ca0d` |
| NZD/USD | 212,039 | `52729b81ca0273f55a8edbf848b9e02dc0afbcb3be9af39ce95ac12b0cbb356a` |
| USD/JPY | 256,217 | `b66a5d673e341f438c1e3ac7a0026c69e8d6a213fcc16359d92abac2f3fdffc9` |
| USD/CHF | 173,170 | `9ab6e68e7c1f7286f9d6b1b34f64aa72566086fc2b5e0256b00ea91852c4c3a7` |
