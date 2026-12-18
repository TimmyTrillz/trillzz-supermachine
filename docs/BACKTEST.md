# Backtest strategy signals with historical bid and ask quotes

To reproduce the included EURUSD and AUDUSD experiment, see the [London opening-range reversal](LONDON_REVERSAL.md).

For other research paths, see the [NZD/USD weekly trend study](NZD_WEEKLY_TREND.md) and the [multi-strategy, multi-pair replay](PORTFOLIO_REPLAY.md).

Use a development-period quote export for one FX symbol. Keep the original quote file, settings, signals and generated results in private storage outside Git. The runner opens the input files read-only and includes their SHA-256 hashes in the result. Use Python 3.11 or later with IANA time zone data. If your system lacks the IANA database, as is common on Windows, install it with `python -m pip install tzdata`.

## Inputs

- **Quotes CSV** uses the exact header `timestamp,bid,ask`. Preserve the vendor's original event order, including repeated timestamps. Timestamps must include an offset such as `+00:00` and match the declared `quote_zone` at that instant. If the export uses another format, convert a copy and retain the original separately. The audit rejects missing or invalid fields, crossed quotes and decreasing timestamps. Zero-spread quotes, spread extremes and time gaps are counted.
- **Signals CSV** uses the exact header `timestamp,action,stop`. Export your strategy's decisions at the instant each decision could first have been made. Signals must be strictly increasing in UTC and have explicit offsets matching `signal_zone`. Use `buy` or `sell` with a broker-grid stop price, or `close` with an empty stop field. Strategy rules, including take-profit and time exits, can emit `close` signals. Each close signal is simulated as a market exit.
- **Settings JSON** identifies the symbol, quote source, account currency, timestamp zones, order timing, broker contract and trading costs. Use decimal strings for money, sizes and rates, and whole numbers for time thresholds and slippage ticks. Supply the terms and conversions appropriate to your development period. The runner uses the same contract, conversion rates and per-trade financing assumption for the entire run.

Example signals CSV with illustrative timestamps and prices

```csv
timestamp,action,stop
2026-11-19T12:00:00+00:00,buy,1.0950
2026-11-19T12:05:00+00:00,close,
```

Example settings with synthetic contract values

```json
{
  "symbol": "EURUSD",
  "account_currency": "USD",
  "source": "my historical quote export",
  "quote_zone": "UTC",
  "signal_zone": "UTC",
  "lots": "0.01",
  "latency_ms": 100,
  "max_wait_ms": 5000,
  "extreme_spread": "0.0010",
  "gap_seconds": 60,
  "contract": {
    "units_per_lot": "100000",
    "tick_size": "0.0001",
    "min_lot": "0.01",
    "lot_step": "0.01",
    "max_lot": "1",
    "quote_loss_to_account": "1",
    "quote_gain_to_account": "1",
    "base_to_account": "1.10",
    "margin_per_lot_account": "1000",
    "evidence_id": "replace with the broker specification reference"
  },
  "costs": {
    "slip_ticks": 1,
    "commission_per_side_per_lot": "2",
    "financing_per_lot": "0"
  }
}
```

Run from the repository root and point the paths at your local files.

```text
python backtest_offline.py --quotes quotes.csv --signals signals.csv --settings settings.json > backtest.json
```

## How orders are simulated

The runner holds at most one position at the configured fixed lot size. It checks the broker's volume grid. Account equity, exposure limits, margin availability, provider rules and multi-symbol portfolios are outside this replay. The existing account-reservation module is independent.

Market orders become eligible strictly after the signal timestamp, once the configured latency has elapsed, and expire after `max_wait_ms`. The latest applicable signal replaces a pending order. Entry signals while a position is open are ignored. A close signal while flat clears a pending entry. Signals before the quote coverage are counted and skipped. Zero-spread quotes are skipped for execution. Wide positive spreads stay in the replay.

A buy fills from ask and a sell fills from bid, with adverse rounding and configured slippage. A long stop triggers on bid and a short stop on ask. If a gap passes through a stop, the first eligible observed quote determines the exit price. An entry is skipped if its protective stop has already been reached. An active stop takes priority over a pending close signal. The model assumes fills at the simulated quote-side prices for the requested volume. It uses neither available depth nor broker-reported fills.

The JSON contains the quote audit, signal outcome counts, a ledger with entry and exit quotes and net P&L, and total realized net P&L in the configured account currency. A position still open at the end is reported separately and excluded from realized P&L. The runner never sends orders. A CSV audit verifies structure and timing consistency. Confirm vendor provenance, coverage and the strategy's point-in-time signal generation separately.
