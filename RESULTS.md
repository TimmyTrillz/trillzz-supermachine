# EUR/USD StellarLiteORB v1 results

## Verdict

The frozen breakout rules missed the challenge and profitability gates. The compiled EA and preset are for research. No funded or live trading took place.

## Held-out January 2025 through October 2026

| Metric | Filtered baseline | Spread and slippage stress | Lower commission sensitivity |
|---|---:|---:|---:|
| Closed trades in the uninterrupted research stream | 250 | 194 | 250 |
| Win rate | 33.2% | 28.9% | 34.8% |
| Net P&L after simulated costs | -$596.16 | -$696.42 | -$436.56 |
| Net expectancy per trade | -$2.38 | -$3.59 | -$1.75 |
| Profit factor | 0.613 | 0.447 | 0.713 |
| Uninterrupted intraday equity drawdown | $616.05 | $698.94 | $493.00 |
| Worst drawdown in risk-controlled challenge replays | $313.49 | $283.75 | $286.67 |
| Phase 1 passes in 180 weekdays | 0/299 | 0/299 | 0/299 |
| Standalone Phase 2 passes in 180 weekdays | 0/299 | 0/299 | 0/299 |
| Both phases passed in sequence | 0/299 | 0/299 | 0/299 |

The 299 starts overlap. These are observed historical outcomes, so they do not establish a future success probability. Historical Phase 2 was also tested on a fresh account from each start. Phase 2 conditional on a successful Phase 1 has no historical sample.

Under baseline risk controls, 167 of 299 challenge starts remained unfinished at the horizon and 132 reached the inactivity limit. No modeled hard daily or maximum loss breaches occurred. The $313.49 drawdown is from peak to trough, about 6.27% of the starting allocation. The EA's floor is set relative to the $5,000 starting allocation. The $616.05 research drawdown shows the effect of letting the strategy trade continuously without stage targets or internal account floors.

The wider January 2023 through October 2026 baseline produced 536 trades, -$1,058.21 net, profit factor 0.672, and 0 joint passes in 821 overlapping historical starts. The 2,000 held-out block resamples also produced 0 joint passes. An additional disruption test skipped 12 fills and added an adverse 3-pip exit cost to three trades. It produced 0 joint passes with -$623.54 net on 182 trades.

The direct Phase 1 and Phase 2 MT5 checks ran on separate $5,000 accounts from 1 January through 9 September 2025. Each produced 65 closed trades and -$249.30 net after modeled fees. Both sets of trades and their net results matched the corresponding risk-ledger replay. Neither target was reached.

## Funded scenario

The funded simulation started separate hypothetical $5,000 accounts across 349 overlapping periods of 130 weekdays. It used an 80% reward share and a 10-weekday payout cycle. The median net trading result before splitting eligible profits was **-$189.07**. The median cash reward was **$0** and the 90th percentile was **$17.47**, before any transfer fees or payout minimum. 247 of 349 paths earned no modeled payout and 24 reached the inactivity rule. The largest funded equity drawdown was **$275.81**. **Zero paths** met the modeled first scale-up screen.

These results give no basis to expect an income stream or to project growth to $10,000 or $15,000 from this strategy. FundedNext makes scale-up decisions through its regular review process. [FundedNext payout rules](https://help.fundednext.com/en/articles/10701585-how-often-will-i-receive-my-performance-reward) · [Regular Scale-Up rules](https://help.fundednext.com/en/articles/8019659-does-fundednext-offer-a-scale-up-plan)

## Test assumptions

- Native MT5 Strategy Tester used MetaQuotes-Demo EUR/USD history in real-tick mode. The baseline processed 105,057,624 ticks. MT5 generated fallback ticks for 599 of 1,425,629 minute bars.
- Baseline commission was modeled at $14 round trip per lot. A $7 round-trip sensitivity and a combined execution-cost stress were also run. The baseline used historical MT5 bid/ask prices with its immediate test fills. The stress scenario tightened spread eligibility and charged a modeled surcharge. It did not reconstruct a different tick path.
- The historical calendar was a TradingView high-impact proxy. FundedNext's exact historical schedule, spreads, fill quality, and dashboard outcomes still require broker-side validation.
- The original research rules and test gates are recorded in README.md. The preset requires explicit operator authorization to enable account orders. The historical news fixture is expired for active trading. There is no forward-demo result.

[FundedNext forex conditions](https://fundednext.com/general-rules/cfds/symbols-and-conditions) · [TradingView economic calendar](https://www.tradingview.com/economic-calendar/)
