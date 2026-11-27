# Reproduce V3

Read [PROTOCOL.md](PROTOCOL.md) for the hash-pinned single candidate and [RESULTS.md](RESULTS.md) for the completed development comparison.

From the repository root, run the commands below. The build verifies the relevant v2 inputs and produces a single tester-only EA, include, raw-tick replay adapter and baseline and stress presets. The fresh-data boundary is locked at 1 November 2026 in the Python replay.

~~~powershell
python v3/build_research.py
python -m pip install MetaTrader5 numpy tzdata
python v3/replay_ticks.py --output v3/artifacts
python v3/check_native_history.py
python v3/analyze.py
~~~

Use an MT5 instance with the MetaQuotes-Demo EUR/USD cache. The Python scripts connect to the terminal and query cached historical prices, contract specifications and H1 bars. They never send orders.

For an independent native run, put StellarEURUSDH1.mq5 and V3Signals.mqh together under MQL5/Experts and compile with MetaEditor. Put artifacts/stellar-news.csv in the terminal's MQL5/Files. With the same terminal closed normally, set the path and run the native tester command below. Use a current copy of this EX5 in the v3 folder. You can also load the supplied SET in the open tester, choose the matching date window from the INI, and run EURUSD M15 in real-tick mode. Save the native audit as v3/artifacts/native-baseline.csv for direct parity in analyze.py.

~~~powershell
./v3/run_native.ps1 -TerminalData '<MT5 data folder>' -Scenario baseline
python v3/analyze.py
~~~

The package contains the exact v2 inputs, including the archived native and quote-replay pullback logs, the pinned news fixture and the v1 phase simulator. The original workspace archives were left intact.
