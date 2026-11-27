# EUR/USD MT5 research v2

Read [the frozen protocol](PROTOCOL.md) and [the results](RESULTS.md). This build runs only inside the MT5 Strategy Tester. It inserts the two registered signals into the pinned v1 order, sizing, calendar and risk implementation. The root v1 files and results are the reference baseline.

## Reproduce

1. From the project root, run the two Python commands below. The build script verifies the original source, frozen protocol and news fixture against the recorded hashes. Python 3.10 or later is sufficient.
2. In MT5, open the terminal's data folder. Put the resulting StellarEURUSDResearch.mq5 and V2Signals.mqh together in MQL5/Experts and compile the EA in MetaEditor. Save the compiled EX5 in this v2 folder if using the runner.
3. For a native reproduction, close any idle copy of the same terminal normally before launching the PowerShell runner. The runner stages the compiled research EA and proxy calendar, then runs the four parameter files under presets/. It records unique audit filenames per run. The selected MT5 installation must have the MetaQuotes-Demo historical cache and support the Strategy Tester. Pass one or more run names with `-Runs` if MT5 reopens between launches. Compare a complete native set with `python v2/compare.py --candidate-audits v2/artifacts`.
4. To reproduce the published comparison, use the read-only Python bid/ask replay below. Start the MT5 demo terminal first and check its broker clock and symbol contract against the audit. The script uses only the terminal connection, contract lookup and historical tick retrieval APIs. The root artifacts/ holds the two v1 reference audit files and frozen calendar. These are included in the portable research archive.

~~~powershell
python v2/build_research.py
python v2/make_presets.py
./v2/run_native.ps1 -TerminalData '<MT5 data folder>'
# Published read-only replay method
python -m pip install MetaTrader5 numpy tzdata
python v2/replay_ticks.py --output v2/artifacts/ipc
python v2/compare.py
python v2/compare.py --start 2023-01-02 --output v2/artifacts/comparison-full-development.json
~~~

For a manual test, select EURUSD M15 and Every tick based on real ticks, set the dates from the chosen INI, load the matching SET and copy artifacts/stellar-news.csv to MQL5/Files. Record each run's inputs. MT5 can carry unspecified settings forward from the previous run, so the supplied presets specify every research input. Copy each audit from the terminals' shared Common/Files folder to the corresponding v2/artifacts/ file for comparison.

## Recorded experiments

| Run | Signal | Execution |
|---|---|---|
| pullback-baseline | Frozen trend pullback | Historical bid/ask and $14 simulated commission per lot round trip |
| reversal-baseline | Frozen failed-breakout reversal | Same baseline |
| pullback-stress | Frozen trend pullback | Wider assumed spread and incremental slippage costs |
| reversal-stress | Frozen failed-breakout reversal | Same stress settings |

The third scenario per strategy in the report is an offline replay of the stress audit with a fixed-seed missed-fill and adverse-exit overlay. There was no signal parameter sweep. The command-line Strategy Tester completed the pullback baseline. MT5 reopened between native launches, so the published side-by-side comparison uses the same read-only quote replay for both v2 signals and the archived native v1 controls. The evidence includes the four v2 quote-replay audits, the completed native pullback audit and settings, and the native-to-quote parity results.

Baseline and stressed execution use MetaQuotes-Demo history. The TradingView news schedule is a historical proxy with unverified FundedNext mapping and publication timing. Stress tightens the effective entry spread limit and estimates extra fill costs using the original quote path and stop crossings. The compiler output and full test assumptions are included. Phase and funded modeling use the reused v1 account ledger for candidates that clear the frozen development screen.

[MT5 Strategy Tester reference](https://www.mql5.com/en/docs/runtime/testing) · [FundedNext forex conditions](https://fundednext.com/general-rules/cfds/symbols-and-conditions) · [TradingView economic calendar](https://www.tradingview.com/economic-calendar/)
