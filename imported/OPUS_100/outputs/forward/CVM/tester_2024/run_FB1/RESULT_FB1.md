# CVM Strategy Tester 2024 check after FB1: MECHANICS PASS (simulation only), 2026-11-27

- **Build:** EA `TRILLZZ_FWD_CVM.ex5` FB1, sha256 `ab139ef8…062e`. The one-line `tester_file` fix is in `AMENDMENT_FB1.md`.
- **MT5 vectors:** v5 risk 600/600, CVM selection 587/587.
- **Run:** `config/mt5/run_TRILLZZ_FWD_CVM_tester2024.ini`: EURUSD H1, every tick based on real ticks, 2024, £5,000 deposit, 12.2 minutes, agent 3001. Nothing attached, no demo order.
- **Inputs:** the EA logged `inputs_loaded=1`, so the fix worked. The terminal's live inputs file was set aside before the run and **restored afterwards** (hash-identical to `outputs/forward/CVM/cvm_inputs.csv`).

## Replay check (`cvm_live_replay.py`; result in `REPLAY_RESULT.json`)
| Check | Rows | Mismatches |
|---|---|---|
| Monthly selection vs the Python port on the EA's own logged inputs | 12 | **0** |
| Entry decisions vs `check_entry_v5` on the logged account state | 19 (8 opened, 11 refused, all RISK_BUDGET) | **0** |
| Stop loss sent vs requested price ∓ stop_pips (0.1 pip) | 8 | **0** |

**Replay-tool fix (the EA is unchanged):**
- **What happened:** the first replay showed 3 entry mismatches. Every slow stop is sized so that stop + cost equals the £40 cap *exactly*. The log rounds pip value to 8 decimals, so a risk rebuilt from the log came out a hair above £40 (for example £40.0000002), and Python refused trades the EA had correctly accepted.
- **The fix:** the replay now rebuilds the stop with the EA's own formula (cap ÷ pip value − cost) and checks that it agrees with the logged stop. The largest difference was 0.00004 pips. Result: 0 mismatches.
- **Optional:** logging at full precision would make the formula step unnecessary. That would be a later EA change, only if the owner wants it.

## What the simulation did (informational; NOT evidence of profit)
- **Trades:** 8 positions opened and 6 closed.
  - Two exits were stop-outs: USDJPY 16 Sep −£40.35 and GBPUSD 31 Oct −£40.64. Real stops fill slightly beyond £40 on fast moves.
  - The others closed at monthly rebalances.
- **Results:** net −£75.12, maximum balance drawdown £93.60 (1.9%), maximum equity drawdown £178.61 (3.5%).
- **Costs:** spreads at fill 0.4–1.2 pips, against model spreads of 1.0–1.6. Slippage 0 (tester). Commission £0.07 on some deals, and small swaps.
- **Usually only 1–2 positions:** the third trade rarely fits the £120 danger total (11 refusals), as the scorecard predicted.

## Why the tester's picks differ from the sealed test (5 of 12 months the same set)
- **No 5-year-old prices:** the tester loads only about 12 months of history before the start date. The 5-year-old price (S60) was missing in **every** month, and the 12-month price was missing in January, so the first rebalance was empty.
- **So the tester ran carry + momentum only**, without value, which is not the full strategy. It is still a valid **mechanics** check, because the replay uses the EA's own inputs.
- **Live is different:** the terminal holds full D1 history; 2010–2024 was exported from it earlier. Before go-live, a read-only check should confirm that the live terminal returns all seven 60-month-old month-end closes.
- **Prices:** MT5 closes also differ slightly from FRED's noon rates.
