# Running the TRILLZZ read-only scripts on your MT5 demo (Windows)

None of these scripts places, modifies or closes orders (enforced by `tests/test_mql5_readonly.py`).
- **What they do:** read symbol, account-type and history information, and write CSV files into
  `MQL5\Files\TRILLZZ_OPUS\` only.
- **Demo only:** they refuse to run on a non-demo account.
- **No credentials:** they never read your login, name or password.

**Verified on this PC (2026-11-24):** MetaTrader 5 build 6327, MetaQuotes-Demo.

## Option A: automatic (how they were run on 2026-11-24)
MT5 is started with a startup file that runs one script on an EURUSD H1 chart and then closes the terminal. It uses the
demo login already saved in the terminal. Run these in PowerShell from the project folder, **with MT5 closed**.

1. **Copy the compiled scripts into the terminal** (one time, or after recompiling):
   ```powershell
   New-Item -ItemType Directory -Force "$env:APPDATA\MetaQuotes\Terminal\D0E8209F77C8CF37AD8BF550E51FF075\MQL5\Scripts\TRILLZZ_OPUS"
   ```
   ```powershell
   Copy-Item .\mql5\*.ex5 "$env:APPDATA\MetaQuotes\Terminal\D0E8209F77C8CF37AD8BF550E51FF075\MQL5\Scripts\TRILLZZ_OPUS\" -Force
   ```
2. **Run one script.** Change the file name to run a different one:
   ```powershell
   Start-Process "C:\Program Files\MetaTrader 5\terminal64.exe" -ArgumentList "/config:`"$PWD\config\mt5\run_TRILLZZ_RiskTests.ini`"" -Wait
   ```
3. **Results** appear in `%APPDATA%\MetaQuotes\Terminal\D0E8209F77C8CF37AD8BF550E51FF075\MQL5\Files\TRILLZZ_OPUS\`.
   Copy them into `external_data\mt5_demo\…` (as below), then ask Opus to run the import or quality scripts.

## Option B: by hand
1. **Open the scripts folder:** in MT5, **File → Open Data Folder → MQL5 → Scripts**. Create `TRILLZZ_OPUS` and copy
   the `.ex5` files from this project's `mql5` folder into it.
2. **Refresh:** in **Navigator** (Ctrl+N), right-click **Scripts → Refresh**.
3. **Run:** drag a script onto any chart. AutoTrading does not need to be on.

## The scripts, in order
| # | Script | Time | Produces | Copy to |
|---|---|---|---|---|
| 1 | TRILLZZ_RiskTests | seconds | `TRILLZZ_risk_tests_result.csv` (53 cases; expect "53 passed, 0 failed" in the Experts log) | `external_data\mt5_demo\terminal_runs\` |
| 2 | TRILLZZ_SpecExport | seconds | `TRILLZZ_spec_export_<server>_<n>.csv` | same |
| 3 | TRILLZZ_AccountReport | seconds | `TRILLZZ_demo_costs_<n>.csv` (commission only if the demo has past deals) | same |
| 4 | TRILLZZ_HistoryAvailability | **20-40 min** on the first run (server history download) | `history_availability.csv` (counts only) | same |
| 5 | TRILLZZ_HistoryPilot | about 1 min | `pilot\rates_*.csv`, `pilot\ticks_*.csv` | `external_data\mt5_demo\pilot\` |
| 6 | TRILLZZ_HistoryExport (v2) | a few minutes | `hist\<PAIR>_M15_<YEAR>.csv` for 2010-2024 plus `export_log.csv`. **Hard cutoff 2024-12-31**; resumable | `external_data\mt5_demo\hist\` |

## Then, in the project folder
```powershell
python -I src/mt5_terminal_compare.py
```
```powershell
python -I src/mt5_pilot_quality.py
```
```powershell
python -I src/mt5_history_quality.py
```
```powershell
python -I src/make_mt5_dashboard.py
```
```powershell
python -m pytest -q tests -p no:cacheprovider
```

## Safety notes
- **Not a demo account:** if a script logs "NOT a demo account", nothing was written. That is intended.
- **No 2025-2026 bars:** the history scripts never request or write them (constant `HARD_CUTOFF`, no date inputs).
- **Spreads:** the demo's bar spreads are not realistic costs (often zero). Research keeps conservative costs.
- **Nothing here proves a strategy is profitable.**
