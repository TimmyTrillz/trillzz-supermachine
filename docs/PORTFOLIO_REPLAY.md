# Multi-strategy, multi-pair replay

Run multiple strategy signal files against their historical bid/ask feeds using one simulated USD account. A strategy has a unique name and is assigned to one pair. The portfolio can switch pairs after the current trade closes. The same pairing can appear in several strategies.

```text
python portfolio_replay.py --settings portfolio.json --quotes AUDUSD=audusd.csv --quotes NZDUSD=nzdusd.csv --strategy london:AUDUSD=london-signals.csv --strategy weekly:NZDUSD=weekly-signals.csv > portfolio-results.json
```

Use the [existing CSV and settings formats](BACKTEST.md) for each market. In `portfolio.json`, put the full settings objects under `markets.AUDUSD`, `markets.NZDUSD`, and so on. Each market keeps its own quote time zone, contract, lot size, slippage, costs and order timing. At the top level, add an account model like this.

```json
{
  "account_model": {
    "starting_equity": "5000",
    "free_margin": "100",
    "provider_daily_budget": "200",
    "server_zone": "UTC",
    "stop_gap_ticks": 2
  }
}
```

Use separately verified settings for the intended broker. The account model above is an example. The provider-day time zone, loss budget and margin assumptions are explicit simulation inputs.

List strategies in descending priority. The highest-priority eligible signal can displace a lower-priority pending entry. Earlier entries take effect if they fill before a competing signal arrives. The portfolio holds one open position at a time. Only the owning strategy can request a market exit, while its stop remains active on that pair's quotes. Each new entry checks the proposed lot against the account's notional, stop-risk, provider budget, daily loss, margin and equity limits. If a position spans the simulated provider reset, the replay blocks new entries for that day because the opening floating equity is unavailable.

The ledger identifies the strategy and market for every trade and reports strategy-level and account-level realized P&L. The simulation covers six-letter FX symbols with USD as base or quote currency. For a pair with base USD, quote-currency gains are converted at the exit ask and quote-currency losses are converted at the exit bid. It models one isolated account, fixed per-market financing assumptions and no outside exposure. Test each strategy separately before adding it to a portfolio, then evaluate the selected portfolio on a later period since strategy collisions can change its results.

The portfolio runner is Python research code. A future MT5 EA needs native parity tests for multi-symbol tick processing and actual account-level risk reconciliation. MT5 chart tick events belong to the chart symbol, so the native implementation needs to read the other symbols' ticks explicitly. [MT5 tick events](https://www.mql5.com/en/docs/event_handlers/ontick)

The synthetic integration test runs ten signal sources across AUD/USD and NZD/USD and verifies one shared balance, pair-specific fills and exit ownership. A separate smoke check used public EUR/USD and NZD/USD quotes with an illustrative NZD/USD signal. The EUR/USD minimum lot exceeded the cap on all three proposals, while the NZD/USD signal passed the check and completed its replay. The smoke check validates routing and the notional gate.
