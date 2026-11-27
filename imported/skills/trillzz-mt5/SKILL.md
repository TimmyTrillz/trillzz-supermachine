---
name: trillzz-mt5
description: Compile and run TRILLZZ read-only MQL5 scripts on the owner's MetaTrader 5 DEMO terminal (MetaQuotes-Demo) and import their outputs - RiskTests, SpecExport, AccountReport, CurrencyAudit, HistoryAvailability, HistoryPilot, HistoryExport. Use when a TRILLZZ task needs broker specs, swaps, history bars or ticks from MT5, or when MQL5 code is written or changed.
---

# TRILLZZ MT5 demo runs

## Safety rules (absolute)
- Scripts are **read-only**: no OrderSend / trade functions (`tests/test_mql5_readonly.py` enforces it). Demo only:
  every script refuses a non-demo account.
- Write only to `MQL5\Files\TRILLZZ_OPUS\`. Never open other projects' `TRZ_*` files in `MQL5\Files`.
- Never read or copy the login, account number, name, password or server IP (terminal journal included).
- History exports have a **hard cutoff 2024-12-31**; never request or keep 2025+ bars or ticks.
- Copying `.ex5` files into the terminal's Scripts folder and running the terminal are owner-visible actions:
  tell the owner before doing them. A **history export or any new symbol needs owner approval** in chat.

## Paths
- MetaEditor: `C:\Program Files\MetaTrader 5\MetaEditor64.exe`
- Terminal: `C:\Program Files\MetaTrader 5\terminal64.exe`
- Data folder: `%APPDATA%\MetaQuotes\Terminal\D0E8209F77C8CF37AD8BF550E51FF075\`
- Project sources: `mql5/*.mq5`, shared `mql5/TRILLZZ_RiskController.mqh`, `mql5/TRILLZZ_TestVectors.mqh`
  (regenerate vectors with `python -I src/make_mql5_test_vectors.py`).
- Startup files: `config/mt5/run_TRILLZZ_<Script>.ini` (`[StartUp] Script=TRILLZZ_OPUS\<name>`, `Symbol=EURUSD`,
  `Period=H1`, `ShutdownTerminal=1`, optional `ScriptParameters=<set>`). New .ini files: UTF-16 LE like the existing ones.

## 1. Compile (expect 0 errors, 0 warnings)
```powershell
& "C:\Program Files\MetaTrader 5\MetaEditor64.exe" /compile:"mql5\TRILLZZ_<Name>.mq5" /log:"mql5\TRILLZZ_<Name>.compile.log"
```
Read the log; anything other than `0 errors, 0 warnings` is a failure.

## 2. Install (owner informed)
```powershell
$T="$env:APPDATA\MetaQuotes\Terminal\D0E8209F77C8CF37AD8BF550E51FF075\MQL5"
New-Item -ItemType Directory -Force "$T\Scripts\TRILLZZ_OPUS" | Out-Null
Copy-Item .\mql5\*.ex5 "$T\Scripts\TRILLZZ_OPUS\" -Force
```

## 3. Run (MT5 must be closed first)
Check no `terminal64` is running (another session may be using it; if so, ask the owner to close it, never kill it).
```powershell
Start-Process "C:\Program Files\MetaTrader 5\terminal64.exe" -ArgumentList "/config:`"$PWD\config\mt5\run_TRILLZZ_<Script>.ini`"" -Wait
```
The terminal may LiveUpdate on launch and relaunch itself with the same startup file; that is fine. First
HistoryAvailability run can take 20-40 min (server download): run it in the background.

## 4. Import outputs
From `$T\Files\TRILLZZ_OPUS\` copy into the project:
| Output | Destination |
|---|---|
| risk tests, spec export, account report, currency audit | `external_data\mt5_demo\terminal_runs\` |
| `pilot\rates_*`, `pilot\ticks_*` | `external_data\mt5_demo\pilot\` |
| `hist\<PAIR>_M15_<YEAR>.csv`, `export_log.csv` | `external_data\mt5_demo\hist\` |
Then hash the new files into the round's manifest and run the checks:
```powershell
python -I src/mt5_terminal_compare.py
python -I src/mt5_pilot_quality.py
python -I src/mt5_history_quality.py
python -I src/mt5_multi_quality.py
python -m pytest -q tests -p no:cacheprovider
```

## Known facts (2026-11-26)
RiskTests 53/53. MetaQuotes-Demo, GBP account (GBP 5,000; research stays in USD), 1:100, stop-out 30%; spec export
64/64 matches screenshots. 8 symbols exported M15 2010-2024 (AUDUSD NZDUSD EURUSD GBPUSD USDJPY USDCHF USDCAD EURGBP).
M1 returns 0 bars; ticks from 2012. Clock: see `trillzz-costs`.
