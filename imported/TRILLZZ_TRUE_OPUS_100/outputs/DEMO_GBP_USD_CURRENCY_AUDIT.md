# Demo account currency audit: GBP account, USD risk model

Date: 2026-11-26. Model: claude-opus-5-5. Source: `external_data/mt5_demo/terminal_runs/currency_audit_v101.csv`, written by
`TRILLZZ_CurrencyAudit.mq5` v1.01, run in MT5 build 6327 on MetaQuotes-Demo on 2026-11-24. Read-only, no orders.

## Account (measured in the terminal)
- Account currency: **GBP**. Balance 5000.00, equity 5000.00 (account currency).
- Leverage 1:100. Margin mode ACCOUNT_MARGIN_MODE_RETAIL_HEDGING.
- **The demo is a £5,000 GBP account, not $5,000.** The funded-account risk model stays in **USD**: $12.50 per trade, $25
  aggregate, $50 daily, $150 overall. These are never reinterpreted as £12.50 etc.

## Profit-calculation checks (0.01 lot, 100-point move)
| Symbol | Profit currency | Hand calc = OrderCalcProfit (1%) | Tick value consistent (1%) | Sign correct |
|---|---|---|---|---|
| AUDUSD | USD | PASS | PASS | YES |
| EURGBP | GBP | PASS | PASS | YES |
| EURUSD | USD | PASS | PASS | YES |
| GBPUSD | USD | PASS | PASS | YES |
| NZDUSD | USD | PASS | PASS | YES |
| USDCAD | CAD | PASS | PASS | YES |
| USDCHF | CHF | PASS | PASS | YES |
| USDJPY | JPY | PASS | PASS | YES |

**Result: ALL PASS** (8 symbols).

## How conversion is done in research (`src/fxlab/currency.py`)
- P&L is computed in the symbol's quote (profit) currency, then converted to USD for the risk limits.
- Conversion uses only the **historical** rate at the trade's own close (the same rule MT5 uses); one hop via USD
  reuses that close. There is no present-day rate anywhere: the RateTable **fails closed** on a missing or stale
  rate instead of guessing.
- Converting to the GBP demo account is reported separately and never replaces the USD model.

## Protected-data hygiene
- v1.00 of the audit and v1.00 of the spec exporter wrote values that encode present-day rates (relative errors,
  account-currency tick values and margins). They were **redacted** (incident log entries 2-3). v1.01 and v1.02
  write PASS/FAIL only, and a test enforces this.

## Owner action
- Please confirm the target plan is the USD $5,000 model. The demo's GBP currency is fine for testing mechanics only.
