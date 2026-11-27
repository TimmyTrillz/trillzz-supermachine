# Deviation D1: the EA rebalanced at attach instead of waiting for 1 December (2026-11-27)

## What happened (from the EA's own logs; read-only)
- **Starts:** INIT at 2026.11.27 04:59:46 and again at 05:00:12 (server time). Both show `danger=120 per_trade=40 daily=100 total=300 currency=GBP funded=0 inputs_loaded=1 halted=0`.
- **Rebalance at 05:00:42** for **signal month 2026-10** (October's month-end), on the dedicated demo account. It opened three positions, each 0.01 lot with a stop sent with the order (retcode 10009 = done):

  | Position | Means | Entry | Stop |
  |---|---|---|---|
  | BUY USDCHF | short CHF | 0.83366 | 0.79022 (434 pips) |
  | SELL EURUSD | short EUR | 1.09810 | 1.15030 (522 pips) |
  | BUY AUDUSD | long AUD | 0.66670 | 0.61452 (522 pips) |

- **Danger total after the third entry:** £119.78, against a £120 cap.
- **Replay check** (`cvm_live_replay.py` on the copied logs): selection 1/1, entry decisions 3/3, stops 3/3, **0 mismatches**. No rule was broken.

## Why
- **The code:** the EA rebalances whenever the last completed month (k = current month − 1) is later than the last month it has handled. On a fresh attach, the "last month handled" is unset, so it rebalanced at once for October.
- **The plan:** the sealed forward plan expected the first rebalance on 2026-12-01 (November signals).
- **Responsibility:** this is a design oversight in the EA, not a trading or risk-rule error.

## Effect
- **What the positions are:** the October-signal positions that the strategy would have held during November, entered on 27 November instead of 2 November.
- **When they are re-judged:** at the 1 December rebalance, which uses November signals.

## Owner choice (nothing changed until decided)
- **A (recommended): keep them.**
  - Record the forward start as the attach time (2026-11-27 05:00 server time).
  - Count these trades in all mechanics checks.
  - Keep the sealed minimum: 6 months and 6 rebalances, counted from the 2026-12-01 rebalance.
  - No manual intervention; the test stays untouched.
- **B: undo.** The owner manually closes the 3 positions and sets the terminal Global Variable `TRILLZZ_FWD_CVM_LASTK` = 24321 (F3 in MT5), so the EA waits for 1 December. This is a manual intervention in the test log and is disclosed as such.
- **Either way:** confirm only ONE chart has the EA. There are two INIT lines; most likely the properties were reopened, but if two charts carry it, remove one.
