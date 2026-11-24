# Issue #16 — native-real-tick halt forensics (no strategy changes)

## Known, grounded observations
Local Windows Codex **reported** on MT5 6327 / MetaQuotes-Demo AUDUSD H1, 2026-11-23 to 2026-11-24:
- Native `Every tick based on real ticks` one-day run, 261,385 tester ticks, **261,385 captured callbacks**.
- Independent same-server 5-minute export, **1,149/1,149 timestamp, Bid/Ask and change-flag matches**. Independent original-provider *whole-day* tick-source completeness not established.
- Native 939-row virtual ledger matches the Python oracle: **1 open, 937 quote_halt, 1 close_halt**, one intentionally nonpredictive 10:00 engineering signal, virtual net **-$0.01**. These files reside on the Windows machine, not in this GitHub branch.
- Quote-halt episode and actual quote-value composition: **NOT measured yet**.

## Source-level defect: price-change flags are NOT quote freshness
Existing unchanged `mt5/TrillzzPaperReplayV2Parity.mq5` computes `last_bid_update_ms` and `last_ask_update_ms` from `TICK_FLAG_BID`/`TICK_FLAG_ASK`, and refuses any quote if either side has not **changed** within 2 seconds. MQL5's actual `MqlTick` definition says those flags describe which *prices changed*. The struct still carries the last-known Bid and Ask on every tick. An unchanged side cannot automatically be classified as a stale/disconnected feed. See https://www.mql5.com/en/docs/constants/structures/mqltick and https://www.mql5.com/en/docs/event_handlers/ontick .

When the first genuinely classified invalid-by-this-rule quote occurs while virtual exposure exists, code sets `halted=true` forever. Subsequent invalid callbacks continue to append `quote_halt` rows, even when the halt is already latched. Therefore with the reported 937 rows and no `float_halt` rows, **936 are repeat warnings** after the first halt (NOT 936 separate halt-state changes). Original code returns before performing stop/marked-loss calculations on any such callback; it does not immediately close a virtual position on a halt. Only a later accepted quote can trigger stop/time closing. This execution-state design must not be approved as a live broker risk controller.

## Executable forensic report (do this NEXT in LOCAL Windows Codex)

Source: `research/real_tick_halt_audit.py`; 12 synthetic unit tests at `tests/test_real_tick_halt_audit.py`. Both use the *exact original* native CSV schema and do not write or modify either file. On the **same local Windows machine that generated Issue #15**:

1. Retrieve this branch; verify both original files still match reported SHA-256:
   - callback tape `170539b7a5028daa3e37f8db6fd8541cb42c7ca8e03073a97daead01b73d0900`
   - virtual ledger `e7df9dc00f3d74d83061497c425b61a521d7f36251912001aa1ee7a5d4db1334`
2. Run `python -B -m unittest tests.test_real_tick_halt_audit -v`, then:
   ```powershell
   python -B -m research.real_tick_halt_audit --callbacks "C:\\PRIVATE\\issue15-callbacks.csv" --ledger "C:\\PRIVATE\\issue15-ledger.csv" --expected-halts 937 > "C:\\PRIVATE\\issue16-halt-report.json"
   ```
   Replace the three private placeholder paths with **existing real local files**; never invent a raw file or claim this report ran in ChatGPT. This tool loads the native ledger then streams callbacks and FAILS if any event count, chronological quote, closing snapshot or row schema disagrees.
3. Return **aggregate only**: actual 937/937 reconciliation, first/last halt milliseconds, true invalid/crossed/zero quotes vs valid positive uncrossed quotes with change-age >2s, count of *contiguous invalid-callback runs*, maximum bid/ask change ages and longest streak, exactly matched input file hashes, and any precise comparator failure. Keep raw quotes and private demo login identifiers local.
4. Compare three clearly **shadow-only**, non-ordering quote-state interpretations on frozen Issue #15 tape: (a) existing change-age guard, (b) crossed/zero/nonfinite/spread hard guard, (c) genuine **no-new-tick heartbeat** / external arrival latency if measured. Do not silently treat unchanged Bid/Ask as invalid or assert all unchanged quotes safe. A source stream cannot prove heartbeat latency from update flags alone.
5. Propose (do NOT deploy) corrected **versioned** risk semantics: separate quote validity, source timestamp order and feed heartbeat; log a halt-transition once; preserve pending risk/position on feed faults; mark P/L unknown during quote outages; and require an explicit independent flatten/restart reconciliation plan before any real broker orders. Do not alter the frozen native EA or its successful tick-parity evidence.
6. After one complete diagnostic pass, turn to preregistered new-data strategy edge investigation. There is still **no** after-cost positive expectancy or independent funded-account execution evidence. No 2021+ historical strategy data should be opened to manufacture profitability; 2026-11-20 onward observed ticks remain engineering/prospective research only.

## Status
- `NATIVE_MT5_AND_ORACLE_PARITY`: **PASS as reported by local Windows Codex**, source files independently inaccessible here.
- `REAL_TICK_QUOTE_HALT_FORENSICS`: script implemented, unit tested; **REAL CSV REPORT NOT YET RUN**.
- `SAME_SERVER_REFERENCE_5MIN`: **PASS as reported**, whole-day original tick completeness unknown.
- `NATIVE_LIVE_STOP_CONTROLLER`: **NOT APPROVED**. This EA is intentionally virtual-only and contains no order interfaces.
- `ALPHA`: **NONE VALIDATED**. `FUNDED_DEPLOYMENT`: **NO-GO**.
