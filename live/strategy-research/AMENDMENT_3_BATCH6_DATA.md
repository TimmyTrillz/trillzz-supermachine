# Amendment 3 (batch 6 data source) — 2026-12-12, before any batch-6 price data was obtained
Stooq blocks automated downloads with a browser check (not bypassed). Changes:
- Crypto: source = Binance public bulk data (data.binance.vision, daily klines, BTCUSDT ETHUSDT XRPUSDT LTCUSDT),
  available from 2017-08 (LTC/XRP from their Binance listing). Crypto periods become D 2017-09-01..2019-12-31,
  V 2020-01-01..2024-12-31; discovery minimum stays 100 trades (crypto basket may fail it for lack of history, which
  counts as a fail). USDT treated as USD.
- Stocks (US13, EU6): postponed until a free source is available (MT5 demo export pending the owner's choice).
All other batch-6 rules unchanged.
