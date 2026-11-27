# V3 results — H1-confirmed EUR/USD pullback

**Verdict: reject.** The single 10-pip H1 trend filter reduced opportunity count and worsened cost-adjusted expectancy. It failed all three frozen development screens. Phase 1/2, funded simulations and demo promotion were gated off. Data from November 2026 onward remains sealed.

## January 2025 through October 2026

Trade risk was held to the $12.50 planned sizing budget at entry. Intraday drawdown is peak to trough for the uninterrupted research stream.

| Run | Trades | Price P&L before modeled fees | Net P&L | Net/trade | Profit factor | Intraday drawdown |
|---|---:|---:|---:|---:|---:|---:|
| Archived v2 pullback baseline | 80 | $9.31 | -$93.87 | -$1.17 | 0.77 | $140.64 |
| V3 H1 filter baseline | 50 | -$94.60 | -$158.58 | -$3.17 | 0.46 | $182.96 |
| V3 execution stress | 38 | See audit | -$107.99 | -$2.84 | 0.48 | $120.65 |
| V3 stress with missed fills and delayed exits | 36 | See audit | -$111.53 | -$3.10 | 0.45 | $124.19 |

Stress changes entry eligibility and therefore the trade sample. Here it dropped some losing trades. The fixed-seed disruption case excluded two fills and added one adverse exit cost. The baseline had six consecutive losses at worst. Its five largest winners accounted for 59.2% of gross wins.

## Performance breakdown

### Net USD by calendar year

| Year | Trades | Net P&L |
|---|---:|---:|
| 2023 | 28 | -$102.36 |
| 2024 | 21 | +$8.67 |
| 2025 | 33 | -$171.92 |
| 2026 through October | 17 | +$13.34 |
| Full window | 99 | -$252.27 |

The full window had -$2.55 per trade and a 0.55 profit factor. Price P&L already stood at -$125.43 before modeled commission. The full baseline produced 25.85 fills per year, so 100 fresh fills would take **about 3.9 years** at that pace.

### Baseline net USD by direction and exit in the comparable window

| Breakdown | Trades | Net P&L |
|---|---:|---:|
| Long | 27 | -$88.92 |
| Short | 23 | -$69.66 |
| Stop | 21 | -$243.81 |
| Target | 3 | +$55.95 |
| Time or news exit | 26 | +$29.28 |

## Native reconciliation and limits

The tester-only EA compiled with zero errors and warnings. Both scenarios used a read-only MT5 replay of **32,937,384 MetaQuotes-Demo bid/ask ticks** across 994 nonempty sessions. The standalone V3 tester launch was blocked by the already open terminal. MT5's local MCP endpoint required credentials and remained unused for testing.

Independently queried MT5's H1 history for all 99 V3 baseline entries and verified that all 99 pass the frozen H1 rule. Compared the 89 entries shared with the archived native V2 Strategy Tester audit. All 89 matched entry time, direction, entry price, stop and volume, and matched price P&L within one cent. The other 10 V3 entries did not have the same entry in the native V2 archive. See the per-fill H1 closes and reconciliation in artifacts/native-history-reconciliation.json. Direct end-to-end V3 Strategy Tester execution remains unverified.

The modeled round-trip fee was $14 per lot. Stress used the registered spread gate and surcharge. The economic calendar is the same historical TradingView proxy, and broker-specific FundedNext fills and news treatment remain unverified. [MT5 Strategy Tester](https://www.metatrader5.com/en/terminal/help/algotrading/testing) · [TradingView calendar](https://www.tradingview.com/economic-calendar/)

[Exact frozen rules](PROTOCOL.md) · [Reproduce the run](README.md) · [Next copy-paste prompt](NEXT-PROMPT.md)
