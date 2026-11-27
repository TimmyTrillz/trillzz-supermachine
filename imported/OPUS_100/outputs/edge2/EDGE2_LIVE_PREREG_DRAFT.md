# DRAFT, NOT SEALED: edge #2 live rules on MT5 month-end closes (2026-11-27)

- **Status:** a draft for the owner to review. **Nothing here is sealed or tested.** Edge #2's evidence is an owner-override replay only (`EDGE2_REPLAY_RESULT.md`, NOT validated).
- **Policy:** **ACCOUNT_C v5** (the owner made no v6 choice this turn).

## Rule, restated for live trading
- **Prices:** MT5 **month-end D1 closes** of XAUUSD and index CFDs, replacing the World Bank monthly averages. Indices: US500 / USTEC / JPN225 (Nasdaq ≈ USTEC, Nikkei ≈ JPN225).
- **Signal at month-end t:** sign of ln(close_t / close_{t−12}). Long if > 0, short if < 0.
- **Volatility:** σ = standard deviation of the last 36 monthly log returns from MT5 closes, needing at least 24.
- **Stop:** 2σ from entry, sent with the order.
- **Rebalance:** monthly, at the first weekday at or after 02:00 server time.
- **Risk:** at most one v5 slot (0.8% of the initial balance) for all edge #2 positions together, split equally across the markets traded.
- **History needed:** D1 bars back to at least 2020-01 for each symbol (12-month signal + 36-month volatility). This is being checked by the owner-run `TRILLZZ_EDGE2_HistCheck`.

## Sizing reality (minimum lot sizes decide this, not the strategy)
| Account | Edge #2 risk budget | Gold, 0.01 lot = 1 oz (2σ stop ≈ 9% ≈ **$236** at ~$2,600/oz, end-2024 level) | US500 at MetaQuotes min 0.1 (0.1 × index ≈ $600; 2σ ≈ $54) |
|---|---|---|---|
| **$5k** | $40 total (about $13 per market) | **does not fit** (needs ~$236) | **does not fit** (needs ~$54) |
| $25k | $200 total (about $67 per market) | does not fit at $67; **fits only if gold takes the whole $200 slot with a tighter ~1.7σ stop** | fits |

- **The consequence for the owner's plan (start on $5k):**
  - **Edge #2 cannot run on a $5k account with properly sized stops.** At $5k the bot would be **CVM only**.
  - **Even at $25k,** the replayed version (three markets at $67 each) doesn't fit. Only a different, gold-heavy version would.
  - **A different version is a new configuration,** and it would need its own evidence.
- **Granularity:** the replay assumed perfectly divisible position sizes; real minimum lots make that impossible at these account sizes. This is **disclosed**.

## Where it could demo
- **Gold:** XAUUSD is tradable on the MetaQuotes demo.
- **Indices:** **all index CFDs are trade-disabled on the MetaQuotes demo.** They would need a demo account somewhere they are tradable (owner's choice), or FundedNext's own platform.
- **Sizing for any demo:** it must use the account size it would later run on. A $5k demo cannot hold it.

## Forward-test pass/fail rules (draft; mirrors the CVM plan)
- **Length:** at least 6 months and 6 rebalances, untouched.
- **Pass needs all of:**
  - zero risk-policy breaches;
  - every selection, entry decision and stop matches a Python replay on the EA's own logged inputs, with 0 mismatches;
  - live spread, slippage and financing no worse than the model;
  - net result at or above the replay's 5th-percentile path for that length.
- **Fail rules:** any breach or unexplained mismatch stops the test; no restarts with tweaks.

## Decision needed before sealing
1. Accept that edge #2 is **not usable at $5k**, and choose whether to keep it as a later $25k option. If so, which version: gold-only full-slot, or indices-only.
2. Where it would demo.
3. The v6 decision (position cap, danger total).
EOF