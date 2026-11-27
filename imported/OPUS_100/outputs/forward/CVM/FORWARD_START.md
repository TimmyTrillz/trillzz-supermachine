# CVM demo forward test: START RECORD (2026-11-27)

- **Owner decision on deviation D1:** **"A, keep them"**, in chat on 2026-11-27.
- **Forward start = attach time: 2026-11-27, about 04:59–05:00 server time.**
- **Account:** a dedicated new MetaQuotes-Demo account, £5,000 GBP, 1:100, used only for this bot, in the same terminal. The owner's demo-order sentence is recorded in the ledger (`CVM-FWD-OWNER-YES`).
- **Chart:** EURUSD H1, attached by the owner, with "Allow Algo Trading" ticked and Algo Trading on.
- **Settings (defaults):**

  | Input | Value |
  |---|---|
  | InpInitialBalance | 5000 |
  | InpPhaseTarget | 400 |
  | InpPhaseStart | 2026.12.01 00:00 |
  | InpCycleStart | 2026.12.01 00:00 |
  | InpFunded | false |
  | InpInputsFile | default |
  | InpInputsDeadlineDay | 10 |

- **INIT line:** `danger=120.00 per_trade=40.00 daily=100.00 total=300.00 currency=GBP funded=0 inputs_loaded=1 halted=0`. It appears twice (04:59:46 and 05:00:12). **One chart only: confirmed** by the owner (2026-11-27). The EA logs agree: one rebalance, with no duplicate rows or orders.
- **Hashes:**
  - EA `TRILLZZ_FWD_CVM.ex5` = FB1 `ab139ef8d57e4165007fabc72e815947bbec6e08031fe5e62c32140eb6ef062e`
  - inputs `cvm_inputs.csv` = `d542ff1e48a3e402ee744d35c9c3d0b75523d78ed2075c058e29a0259727c7bc`
- **Positions opened at attach (D1, kept):** signal month 2026-10. Replay: 0 mismatches.

  | Position | Entry | Stop |
  |---|---|---|
  | BUY USDCHF | 0.83366 | 0.79022 |
  | SELL EURUSD | 1.09810 | 1.15030 |
  | BUY AUDUSD | 0.66670 | 0.61452 |

- **First scheduled rebalance:** Tuesday **2026-12-01 at 02:00 server time**, using November 2026 month-end closes.
- **The sealed minimum is counted from that rebalance:** 6 calendar months AND 6 rebalances, so the earliest judging date is around 2027-06-01.
- **Frozen from now:** EA, settings and policy. The only allowed change is appending each month's inputs row (`GO_LIVE_CHECKLIST.md` §4).
- **Note for the D1 effect:** a fresh attach rebalances at once for the last completed month. This applies to any re-attach too: **do not remove and re-attach** the EA during the test, because the last-month marker is kept in MT5 Global Variables and the EA would otherwise act again.
