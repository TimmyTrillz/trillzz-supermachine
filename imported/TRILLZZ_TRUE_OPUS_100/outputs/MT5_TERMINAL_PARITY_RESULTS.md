# MT5 terminal validation and parity results (Phase 1)

Date: 2026-11-24. Model: claude-opus-5-5.

**Where it ran:** on the owner's Windows PC, MetaTrader 5 x64 build 6327. The MT5 terminal was started with a startup
file (`config/mt5/run_<script>.ini`: `Script=TRILLZZ_OPUS\<name>`, `ShutdownTerminal=1`).
- **Login:** the terminal used its saved demo login. No credentials were read, typed or stored.
- **Account:** the journal reported a demo account in hedging mode, with **0 positions and 0 orders**.
- **No EA:** no expert advisor was started, and nothing was traded.

## Results
| Script (read-only) | Ran in MT5? | Result | Output (copied to `external_data/mt5_demo/terminal_runs/`) |
|---|---|---|---|
| `TRILLZZ_RiskTests` | **Yes**, 15:56:18 | **53 passed, 0 failed.** The MQL5 risk controller reproduces the Python reference on every vector (all 13 reject reasons, gaps, swap schedule, lot sizing). Confirmed in the terminal log | `TRILLZZ_risk_tests_result.csv` (sha256 `724328d9…`) |
| `TRILLZZ_SpecExport` | **Yes**, 15:56:43 | Specification of the 4 pairs plus server facts | `TRILLZZ_spec_export_MetaQuotes-Demo_1795535803.csv` (sha256 `b236b9a9…`) |
| `TRILLZZ_AccountReport` | **Yes**, 15:56:52 | The demo account has **no deal history** for the 4 pairs, so commission stays **UNKNOWN** (not measured by trading) | `TRILLZZ_demo_costs_1795535812.csv` (sha256 `a14122c1…`) |

## Server facts now established (category C, owner demo)
| Item | Value |
|---|---|
| Server / company | **MetaQuotes-Demo** / MetaQuotes Ltd. |
| Account type | DEMO (hedging) |
| **Deposit currency** | **GBP**. The account's "$5,000" may in fact be £5,000; the owner should confirm. Risk limits are not changed |
| Leverage | **1:100** (ACCOUNT_LEVERAGE) |
| Margin call / stop-out | 50% / 30% (percent mode) |
| Server time offset now | GMT+2 (November) |
| Tick value per lot | Reported by the terminal in **GBP** (account currency). **Value REDACTED 2026-11-24:** an account-currency tick value encodes today's conversion rate (protected period) |
| Margin, 0.01 lot | Reported in GBP and consistent with the screenshots' first band. **Values REDACTED** for the same reason |
| Snapshot spreads | EURUSD 3 points, AUDUSD 4 points (export instant only; not typical spreads) |
| Commission | **UNKNOWN** (no demo deals, and none placed) |

## Terminal vs screenshots
`outputs/MT5_DEMO_SERVER_SPECIFICATIONS.csv` (`python -I src/mt5_terminal_compare.py`):
- **64 of 64 compared fields match** across the four pairs: contract size, digits, min/step/max volume, stops level,
  swap unit, swap long/short, triple day, spread mode, execution, trade mode, filling (EURUSD/AUDUSD/GBPUSD FOK;
  NZDUSD FOK+IOC), margin and profit currency.
- **Import:** the terminal export is imported into v2 as `config/broker_specs_v2/C_owner_demo_terminal_1795535803.csv`.

**Redaction (2026-11-24, incident 3):** account-currency tick values and margins are removed from all project copies; the exporter v1.02 no longer writes them.

**Labelling correction:** the v1.00 exporter called two account-currency fields "usd" (tick value, 0.01-lot margin).
They were renamed on import (`tick_value_account_ccy_per_lot`, `margin_0.01_lot_account_ccy`) without changing any
value. The exporter source is fixed and recompiled for future runs.

## Static safety (tests)
`tests/test_mql5_readonly.py` checks:
- no order, position, trade-class, network, e-mail or credential calls in any MQL5 file;
- every exporter is demo-only;
- the history scripts have a hard 2024-12-31 constant and no date inputs;
- all output goes to the `MQL5\Files\TRILLZZ_OPUS\` subfolder only;
- the Python reference reproduces all 53 vectors.

**Privacy:** the terminal's own journal records the demo account number and the last login IP address. Neither is
copied into any project output.
