# Batch 6 pre-registration — FundedNext single stocks and crypto, daily families, pooled baskets (2026-12-12)
Written before any batch-6 price file was opened. Data: free Stooq daily OHLC (downloaded on the owner's laptop,
hashed). Rows after 2024-12-31 are dropped at load and stay sealed as the holdout.

Markets (from fundednext.com/symbols, read 2026-12-12; stock contract size 1; Stellar Lite commission 0.004%/side
stocks, 0.04%/side crypto; leverage 1:2 stocks, 1:1 crypto):
- US13: AAPL AMZN GOOG MSFT NVDA TSLA AMD META BABA NFLX INTC NKE KO (SPCX skipped: no history)
- EU6: MBG BAYN VOW3 ADS BMW (Xetra) and MC (Paris), priced in EUR, converted at 1.10 USD/EUR for sizing only
- CRYPTO4: BTCUSD ETHUSD XRPUSD LTCUSD
Periods: stocks D 2010-2017 / V 2018-2024; crypto D 2015-2019 / V 2020-2024 (earlier crypto data excluded as
not realistically tradable as CFDs).

Costs (FundedNext live spreads unverified; conservative assumptions):
- Stocks: round-trip spread 0.06% of price (min $0.02/share), commission 0.004% per side, slippage 0.02% per side
  (stops +0.05%); swap per night long -(8%/360) x price, short -(3%/360) x price; triple on Friday. Stress: spread x2,
  slippage x2, swaps x1.5.
- Crypto: round-trip spread BTC 0.06%, ETH 0.10%, XRP/LTC 0.20%; commission 0.04% per side; slippage 0.03% per side
  (stops +0.10%); swap -(25%/365) x price per night both sides (FundedNext crypto swap unknown; deliberately high),
  charged 7 nights a week. Stress: spread x2, slippage x2, swaps x1.5.
Sizing: $25 risk at the stop. Minimum lot assumed 1 share for stocks and 0.01 coin for crypto; a trade whose stop
risk at the minimum exceeds $25, or whose minimum notional exceeds $2,500 (internal $1,250 margin x stock leverage
2) or $1,250 (crypto at 1:1), is skipped as size_infeasible.
Rules: the batch-1 daily grid F1-F6 plus F9 (drivers: SPY for stocks; BTCUSD for the other coins), each run as one
strategy per basket with max 2 open positions (US13, EU6, CRYPTO4). Selection exactly as batch 2 (D >= 100 trades,
t >= 2; V >= 60 trades; BH q=0.10 across batch-6 D-passers; V mean > 0 at base and stress; >= 4 of 7 validation
years positive (crypto: >= 3 of 5); robustness and de-duplication as in the protocol).
