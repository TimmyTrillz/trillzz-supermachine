# V2 development results

**Verdict for both candidates: reject.** Both lost money after execution costs across the comparable development slice and the full development window. The pullback improved on v1, while its before-fee price P&L left little room to cover costs.

## Comparable development slice

January 2025 through October 2026. All three strategies used a $12.50 planned risk budget on $5,000. Drawdown is intraday peak to trough in the uninterrupted research stream.

| Strategy | Trades | Net P&L | Net/trade | Profit factor | Drawdown | Longest losing streak | Stress net/trade | Stress with missed fills net/trade | Verdict |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| v1 London breakout | 250 | -$596.16 | -$2.38 | 0.61 | $616.05 | 8 | -$3.59 | -$3.43 | Reject |
| v2 trend pullback | 80 | -$93.87 | -$1.17 | 0.77 | $140.64 | 7 | -$1.22 | -$0.49 | Reject |
| v2 failed-breakout reversal | 96 | -$331.16 | -$3.45 | 0.53 | $341.27 | 13 | -$3.92 | -$3.65 | Reject |

The fixed-seed missed-fill scenarios remove a sample of trades and add a small number of adverse exits. Different subsets can improve or worsen results. Both candidates still had negative expectancy under this overlay.

### Where the P&L came from

| Strategy | 2025 net | January–October 2026 net | Profitable calendar quarters | Five largest winners as share of gross wins |
|---|---:|---:|---:|---:|
| v1 London breakout | -$409.97 | -$186.19 | 1 / 8 | 10.7% |
| v2 trend pullback | -$94.94 | +$1.07 | 1 / 8 | 30.7% |
| v2 failed-breakout reversal | -$272.67 | -$58.49 | 1 / 8 | 25.7% |

- **Pullback.** Historical bid/ask fills generated $9.31 before the modeled commission, then -$93.87 net. Longs lost $101.13, while shorts gained $7.26 across 39 quote-replay trades. The native check changed the short result to -$3.73 across 40 trades, with much of the difference coming from a day with missing real ticks. That is weak evidence for a durable short-side edge.
- **Reversal.** It lost $174.22 even before modeled commission. Longs lost $180.61 and shorts lost $150.55 net. It closed at the stop 59 times and at the target 16 times, with 21 other exits.
- **Longer history.** From January 2023 through October 2026, the pullback lost $1.25 per trade across 176 trades and the reversal lost $2.48 across 189. The v1 control lost $1.97 across 536 trades.

## Verification and outstanding gates

The EA compiled with zero errors and warnings. A native MT5 backtest completed for the pullback baseline. MT5 reopened and blocked the remaining command-line runs, so both v2 candidates were compared using the same read-only replay of **27,400,099 MetaQuotes-Demo bid/ask ticks** across 994 nonempty sessions. The v1 column comes from the archived native audit. Native and read-only pullback runs overlapped on 176 of 177 trade dates, with 174 shared trade results matching within one cent. The extra native trade occurred on 27 May 2025, when the MT5 tester reported a real-tick coverage gap and generated fallback ticks.

The analysis includes the $14 round-trip commission assumption, a historical TradingView news proxy and estimates for stressed execution. Broker-specific FundedNext fills and news mapping remain unverified. [TradingView economic calendar](https://www.tradingview.com/economic-calendar/) · [FundedNext forex conditions](https://fundednext.com/general-rules/cfds/symbols-and-conditions)

Both candidates failed the frozen development screen for a sequential Phase 1/2 or funded replay. Neither advanced to demo. Final validation remains pending for a future eligible candidate. The November 2026 onward interval remains sealed and had fewer than 20 possible weekday sessions as of 26 November 2026.

[Protocol and acceptance criteria](PROTOCOL.md) · [Reproduction instructions](README.md) · [Next research prompt](NEXT-PROMPT.md)
