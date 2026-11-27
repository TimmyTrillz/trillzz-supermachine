# OPERATIONS PROMPT: run the v6 engine test (about 1 minute, read-only; it doesn't trade)

**Steps:**
1. In your main MT5, open a spare chart: **File → New Chart → GBPUSD**. Not the bot's EURUSD chart.
2. Press **Ctrl+N** → **Scripts → TRILLZZ_OPUS**. If you can't see it, right-click Scripts → Refresh.
3. Drag **TRILLZZ_V6_Tests** onto that spare chart → **OK**.
4. The Experts tab shows "TRILLZZ_V6_Tests: risk v6 … pass". Don't touch bot 1's chart or Algo Trading.

**What this prompt is for:** it confirms the new v6 safety engine in MT5 makes exactly the same decisions as the Python version, across all 1,200 test cases, before any strategy goes on it.

```
TRILLZZ OPUS_100 — CONFIRM v6 ENGINE TEST

I ran TRILLZZ_V6_Tests on a spare chart (not the CVM chart). Read MQL5\Files\TRILLZZ_OPUS\TRILLZZ_V6_Tests_result.txt (read-only) and report pass/fail. If not 1200/1200, find and fix the cause in TRILLZZ_RiskV6.mqh as a disclosed amendment and rebuild. Update FRAME_BUILD.md, CURRENT_STATUS.md and the ledger. Plain English.
```
