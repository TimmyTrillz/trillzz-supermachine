# Reproduce V4

The workspace's v1, v2 and v3 archives are preserved. The v4 protocol was written and hashed before observing the new candidate's results.

From the project root, run the commands below with MT5 available and the MetaQuotes-Demo historical cache connected. The two Python MT5 scripts use read-only historical bars, ticks and contract details. They place no terminal orders. The build regenerates the pinned tester EA and presets and the quote replay. Python refuses to query beyond October 2026.

~~~powershell
python v4/build_research.py
python -m pip install MetaTrader5 numpy tzdata
python v4/replay_ticks.py --output v4/artifacts
python v4/check_native_history.py
python v4/analyze.py
~~~

To attempt a standalone native test, compile StellarEURUSDOverlap.mq5 with V4Signals.mqh beside it under MQL5/Experts. Place the compiled EX5 in v4. The runner stages the tester-only EA and hashed calendar and captures the audit in v4/artifacts. The installed terminal must be able to accept command-line tester launches. In an already open Strategy Tester, the supplied INI and SET specify the exact settings, EURUSD M15, and real-tick modeling. Save the native audit to v4/artifacts/native-baseline.csv, then rerun the history check for an additional tester parity summary.

~~~powershell
./v4/run_native.ps1 -TerminalData '<MT5 data folder>' -Scenario baseline
python v4/check_native_history.py
python v4/analyze.py
~~~

The report traces the before-fee and net results under all costs, excursions measured to the replay exit, and all representative MT5 matches. See [RESULTS.md](RESULTS.md) and [PROTOCOL.md](PROTOCOL.md).
