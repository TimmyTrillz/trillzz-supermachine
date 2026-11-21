# Native MT5 real-tick engineering bridge — authorised 2018 AUDUSD

**Status:** Converter/test code built and locally tested with synthetic *CSV rows* (11 pass), **not yet exercised with downloaded Dukascopy data or a native MT5 import**. No claim of a positive edge. Preserve previous native negative and positive open-price tests.

## Why
The existing MetaQuotes-Demo AUDUSD 2017–2020 local tick cache is absent. MT5 officially supports external historical tick imports into a custom, nontradable symbol, then Strategy Tester testing against that custom symbol. [Official help](https://www.metatrader5.com/en/terminal/help/trading_advanced/custom_instruments). [Dukascopy tick downloader reference](https://www.dukascopy-node.app/downloading-tick-data).

## First authorised input (one day only)
In a **local Windows PowerShell** working directory outside GitHub, with local Node.js/npm installed:

    npx dukascopy-node -i audusd -from 2018-01-08 -to 2018-01-09 -t tick -f csv -v

The downloaded file is expected in the tool's local \`download\` directory, with CSV header \`timestamp,askPrice,bidPrice,askVolume,bidVolume\`. Inspect existence, original timestamp range and SHA-256. If Node.js/npm is unavailable, use Dukascopy's official Historical Data Export interface to obtain an equivalent CSV and verify its actual schema before conversion; no fake ticks. Download at most one day initially.

Run (from the project root; replace the input path with the **actual** downloaded filename):

    python -B -m research.dukascopy_mt5_bridge --input "C:\PRIVATE\source.csv" --out "C:\PRIVATE\trillzz_dukascopy_2018_01_08"

The script NEVER modifies source and refuses an existing output folder, invalid/crossed quotes, reversed timestamps, samples outside 2017–2020 and unexpected headers. It emits:
- \`mt5_custom_ticks.csv\`: headerless Date,Time,Bid,Ask,Last,Volume for MT5 custom-symbol import.
- \`independent_reference.csv\`: original UTC milliseconds, Bid/Ask and source-derived update flags for an independent **comparison**. MT5 computes imported tick flags itself, so matching update flags remains to be tested, not assumed.
- \`manifest.json\`: original/derived hashes, row counts, date range, explicit unverified source/broker/status labels.

## Import as isolated custom AUDUSD
1. In MT5 GUI, Market Watch → Symbols → **Create Custom Symbol**. Copy parameters from existing **AUDUSD**, rename \`AUDUSD_TRZDEV\` (do not overwrite real broker AUDUSD).
2. Before history import: confirm custom symbol **base currency AUD**, **profit currency USD**, **contract size 100000**, **volume minimum 0.01**, positive volume step and max; tick size, decimal digits, quoted sessions, 2018 dates. Any change to tick size/chart mode after import may delete imported history. Do not carry over unsupported broker cost terms as verified.
3. Select custom symbol → **Ticks** → **Import**, choose \`mt5_custom_ticks.csv\`; CSV delimiter comma, zero skipped rows, timezone Shift **0** (source UTC); columns Date, Time, Bid, Ask, Last, Volume. Import no flags; MT5 derives them. Check exact number, sample dates/prices and zero import errors; record a resulting exported tick sample. Custom symbols cannot execute real orders.
4. Use the **unchanged order-free EA** (\`TrillzzPaperReplayV2Parity.mq5\`) in **Every tick based on real ticks**, custom symbol \`AUDUSD_TRZDEV\`, GUI and **local-only** agent, **approved 2018 window only**. The \`#property tester_file "trillzz_signals.csv"\` companion must exist in active \`MQL5/Files\` at compile time; change/recompile **only** to provision if necessary, preserve old source and EX5. Ensure a strictly increasing no-header signal for the observed **MT5 tester clock**, not blindly UTC. Test default-disabled refusal first; then deliberately enable virtual-only inputs, use fresh output filenames. No live/funded broker connection or real order API.
5. Retain source SHA, imported custom symbol spec, imported tick count/timezone, real native tester journal, callback tape, virtual ledger, signal CSV and deterministic manifest. Keep provider raw quote files PRIVATE, not GitHub.
6. Independently compare quote values and timestamps from original source \`independent_reference.csv\` with the **actual MT5 imported tick export** and the EA callback tape. MQL5's \`OnTick\` event queue can collapse new ticks during processing, so differences in callback count require exact event-time analysis; never blindly insist each source tick produces an \`OnTick\`. For every native virtual event, replay the actual observed tick callback sequence through \`research.mt5_full_tick_oracle.py\`; report quote-flag mismatches or calendar offset as failures/unknown rather than adjusting the source to fit.

## Explicit classification
- These are **real externally sourced Dukascopy Bid/Ask quotes**, only if a real independent provider download is confirmed; they are **not MetaQuotes-Demo** and cannot establish FundedNext fills, costs, commissions, slippage, latency, swap, daily reset, or funding eligibility.
- \`TICK_ENGINEERING_NATIVE=PASS\` requires a real imported tick run, actual native journal and a measured reconciliation. Until then \`NOT_TESTED\`. \`BROKER_REAL_TICK_PARITY=UNVERIFIED\`; \`ALPHA_VALIDATED=NO\`; \`FUNDED_DEPLOYMENT=NO_GO\`.
- This is **engineering only**, not screening 2018 results to optimise any strategy; 2014–2016 R21 and 2021+ holdouts remain untouched.
