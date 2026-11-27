# CVM Strategy Tester 2024 check: INCONCLUSIVE (EA ran, but with no inputs), 2026-11-27

- **Run:** from the True Opus session at the owner's request, simulation only.
  - Config `config/mt5/run_TRILLZZ_FWD_CVM_tester2024.ini`: EURUSD H1, real ticks, 2024, £5,000.
  - MT5 was confirmed closed first. Nothing was attached and no demo or real order was placed.
- **What happened:**
  - MT5 ran the test on **agent 3001** and cleared that agent's `MQL5\Files` sandbox when the test started (01:58), deleting the inputs copy.
  - The EA logged `inputs_loaded=0` and **went flat every month**: 12 x `INPUTS_MISSING_FLAT`, 0 trades, final balance £5,000.00.
  - This was the EA's sealed safety behaviour, and it worked.
- **Replay check (`cvm_live_replay.py`):**
  - The port self-test is 587/587 OK.
  - Log check: 0 selection rows, 0 entry rows, 0 fills, so **0 mismatches out of 0**. That proves nothing about trading.
- **Root cause:** `TRILLZZ_FWD_CVM.mq5` has **no `#property tester_file`** for `TRILLZZ_OPUS\forward\CVM\cvm_inputs.csv`, so the Strategy Tester never gives the EA its inputs. Hand-copying into agent folders cannot work.
  - **Live trading is not affected:** on a live or demo chart the EA reads the terminal's own `MQL5\Files`.
- **Fix (needs the owner's OK; changes the sealed build hash, so it is a disclosed amendment):**
  1. Add `#property tester_file "TRILLZZ_OPUS\forward\CVM\cvm_inputs.csv"`.
  2. Recompile with 0 errors and 0 warnings, and re-run the MT5 test vectors (600/600, 587/587).
  3. Put the history-to-2024 inputs file in the terminal's `MQL5\Files\TRILLZZ_OPUS\forward\CVM\`.
  4. Re-run this check.
- **Files here:** `events.csv`, `agent3001_journal.log`, `TRILLZZ_OPUS_FWD_CVM_tester2024.htm`, `SHA256SUMS.txt`.
- The OPUS 1 ledger and status files were **not** edited from this session.
