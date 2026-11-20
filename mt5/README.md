# TRILLZZ MT5 paper replay foundation

`TrillzzPaperReplay.mq5` has a virtual ledger and no broker-order interface. It refuses initialization outside the Strategy Tester and defaults to disabled. This source is intended for MetaTrader 5. It has not been compiled or executed in this environment.

## Native tester verification

1. On a machine with MT5 and MetaEditor, place the source in `MQL5/Experts` and compile with MetaEditor. Save the compiler transcript.
2. Put a separately verified tester-clock signal file in `MQL5/Files/trillzz_signals.csv`. Use ASCII with one semicolon-separated row per signal and no header. The two fields are the integer timestamp on the tester clock and direction `1` or `-1`. Rows must be strictly increasing. No automatic UTC-to-server conversion is performed. The default filename is registered with the tester.
3. Select one local Strategy Tester pass on an AUDUSD contract, with **Every tick based on real ticks**, over authorized development dates. For the first pass leave `EnablePaperReplay` false and confirm initialization fails. For the virtual replay only, enable the input and use a fresh ledger name. The symbol must expose the expected AUD base, USD profit currency, 100,000 contract units and 0.01 minimum volume. The tester outputs a semicolon-separated virtual ledger in its agent file sandbox.
4. Reconcile each virtual fill and loss against an independent tick calculation. Validate close-side quotes, the one-pip slippage and $0.10 modeled round-trip cost, the stop and hold duration, gross exposure and realized loss guards. Verify that an existing ledger is refused and that a reserve overrun blocks subsequent opens. A virtual position still open at teardown is explicitly unresolved.

The foundation uses a provisional 17:00 tester-clock risk-day boundary, a static one-lot-increment reserve, and a local single-pass virtual ledger. It neither knows the broker's authoritative reset nor restores open positions after a process failure. Tick sequencing, I/O behavior and parity with the Python hourly adverse-stop model need native verification. Existing ledgers are intentionally retained for review. Only a single tester instance per ledger is supported.

## V2 floating-risk diagnostics

For the new test path compile `TrillzzPaperReplayV2.mq5` and use a fresh ledger name. Both `EnablePaperReplay` and `ConfirmProvisionalTesterClock` must be explicitly true in the Strategy Tester; leave both false elsewhere. The tester clock and signal clock must have the same convention. The provisional 17:00 reset is part of the model. Keep the run local and single-pass. Export the CSV and the terminal journal as evidence. Use the same hold-hours argument as the tester input.

```bash
python -B -m research.mt5_paper_ledger /private/v2-tester-ledger.csv --hold-hours 12
```

The recorded Bid/Ask supports independent arithmetic checks for the reported events. Retain the tick export to verify event completeness, data ordering, timing, and quote freshness. No native compiler or test run has verified V2 yet.

## V2 parity variant with tick capture

The separate `TrillzzPaperReplayV2Parity.mq5` records all observed callbacks to `trillzz_full_ticks.csv`. It requires evidence of an update on each quote side within two seconds. Invalid or stale quotes during an open virtual position record a halt. Later valid quotes can still close the position. A prior ledger or tick tape prevents a restart from silently resetting the run.

On a Windows MT5 test installation, copy the parity source to that terminal's `MQL5\Experts` directory. Compile it once in MetaEditor or run the following from PowerShell with paths for that installation.

```powershell
& "C:\PATH\TO\metaeditor64.exe" /compile:"C:\PATH\TO\MQL5\Experts\TrillzzPaperReplayV2Parity.mq5" /log:"C:\PATH\TO\compile.log"
```

Retain the native compiler log and require zero errors before testing. Use a single local Strategy Tester run with real ticks, an eligible AUDUSD contract, authorized dates, matching tester-clock signal epochs, and fresh output names. Record the symbol terms and clock conversion. Keep the terminal journal. To detect missing or reordered callbacks, independently export the matching input ticks with ordered millisecond timestamps and both update flags. Normalize that export to the semicolon-delimited columns in `fixtures/gap_ticks.csv`. The tester tape alone cannot prove that every expected input tick reached the EA.

```bash
python -B -m research.mt5_full_tick_oracle reference_ticks.csv trillzz_signals.csv \
  --native-ticks trillzz_full_ticks.csv --native-ledger trillzz_virtual_ledger.csv --hold-hours 12
```

Use the same hold-hours value configured in the tester. The bundled synthetic fixture uses one hour and gives a reproducible oracle journal. It is a Python fixture. It has not been imported into or run in native MT5. Do not treat its synthetic prices as market history or use this EA on an account chart.
