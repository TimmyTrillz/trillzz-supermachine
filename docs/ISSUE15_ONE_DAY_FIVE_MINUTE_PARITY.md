# Native MT5 demo real-tick one-day run, five-minute parity window

**Status: CODE TESTED, NATIVE TESTER RUN PENDING.** This is for quote/tick engineering only. Frozen historic strategies and protected 2021+ outcomes remain sealed. Do not use these demo observations for alpha validation.

## What is already real

The owner reported a native MetaQuotes-Demo `CopyTicksRange` export of **1,149 AUDUSD Bid/Ask ticks** from source timestamps `1795428000042` through `1795428299985` (2026-11-23 10:00:00–10:05:00 if those MT5 epoch values are UTC). An unchanged private copy and terminal original reportedly match SHA-256:
`7bf2aa6f2c9b17fcce533f7efe4ec960ae7682fb0bcc2d0b614d93894ddf95db`.
The exporter natively compiled with 0 errors/0 warnings. The **server-to-UTC offset has NOT been independently verified**. No native matching tester replay or callback comparison has run.

## Next task, exactly once in LOCAL Windows Codex

1. Preserve original unchanged `TrillzzPaperReplayV2Parity.mq5/.ex5`, the native safety tests, and raw private demo export. Use MT5 build 6327 and only the existing **MetaQuotes-Demo** terminal. Verify local agent only, no trading permission, no order API, optimisation OFF. No live/funded accounts and no use of protected historical *strategy* periods.
2. Verify the reference file SHA-256 against the hash above, its CSV schema `time_ms;bid;ask;bid_update;ask_update;available`, exactly 1,149 rows and first/last timestamp. Use the already captured source tick timestamps as the comparison clock: `[1795428000000,1795428300000)`. Do not assert their UTC offset from tester `TimeGMT()`: MQL5 documents that `TimeGMT()` equals simulated broker server time inside the Strategy Tester.
3. Prepare *one day* of native real-tick testing in GUI, using original order-free EA: **AUDUSD H1, 2026-11-23 through 2026-11-24** (inspect the GUI's actual inclusive/exclusive semantics), `Every tick based on real ticks`, local agent only. A date-range tester cannot directly specify a five-minute slice, and the EA continues processing callbacks for the surrounding day.
4. For the order-free virtual replay, provision `trillzz_signals.csv` in active `MQL5/Files` *before recompile* (per `#property tester_file`). Use **one deterministic engineering signal**, not selected from outcomes: `1795428000;1`, provided actual native tester-clock conversion agrees. Save its SHA and the actual accepted tester-clock value. This is NOT an alpha signal. Keep all original source and safety code; resource-provision recompilation only if necessary, versioned and evidence-backed.
5. In *Strategy Tester only*, explicitly set `EnablePaperReplay=true`, `ConfirmProvisionalTesterClock=true`, `MaxHoldHours=1` (a one-hour hold from 10:00 avoids the EA's 17:00 tester-clock reset rejection; the old 12-hour default would cross 17:00). Set fresh unique `PaperLedger` and `TickTape` filenames to prevent overwriting. Leave internal risk limits intact. No order calls exist, no real trades.
6. Run the single GUI test. Watch agent disk/CPU and exact terminal status because the original EA does `FileFlush` every callback; do not silently disable quote capture/flush or truncate. Retain native local agent journal, quote source origin, actual tester mode and tick/bar counts, configuration, callback CSV, full virtual ledger and hash manifest. A virtual fill might still be rejected due to stale flags/spread — record, do not force it.
7. From local project root run this new bounded comparison, pointing to actual PRIVATE files (not invented paths):

```powershell
python -B -m unittest tests.test_demo_tick_window -v
python -B -m research.demo_tick_window --reference "C:\\PRIVATE\\trillzz_demo_reference_20261123.csv" --callbacks "C:\\PRIVATE\\trillzz_full_ticks.csv" --start-ms 1795428000000 --end-ms 1795428300000 --expected-reference-count 1149 --expected-first-ms 1795428000042 --expected-last-ms 1795428299985 --expected-reference-sha256 7bf2aa6f2c9b17fcce533f7efe4ec960ae7682fb0bcc2d0b614d93894ddf95db
```

The utility validates **every record's schema, chronological order, quote finiteness, flag values and prospective date boundary** in BOTH input files, then compares only the actual five-minute window. It requires all observed EA callback tuples (time, Bid, Ask, flags) in the window to form an ordered subsequence of the reference, permitting MT5's documented `OnTick` queue coalescing. Equal count is NOT mandatory. However, source-vs-callback parity may fail due to tester regenerated missing segments, quote flags or wrong clock; investigate instead of massaging data.
8. Once the five-minute source-vs-callback result exists, separately run `research.mt5_full_tick_oracle` on the **full tester callback tape and the exact signal file** to compare virtual event arithmetic; avoid running it only on five-minute ticks because the position may remain open outside that interval. Capture every difference, with independent settlement math and data-provider assumptions. Do not claim true provider tick completeness merely because `CopyTicksRange` and tester agree.
9. Check the `Every tick based on real ticks` tester journal for history synchronisation / generated-tick fallback. MetaTrader can fill minute-bar gaps with generated ticks even in that mode. An aligned five-minute subset is limited validation, not proof of a full-day pure-real-tick feed.

## Evidence gates

`NATIVE_REAL_TICK_TESTER_RUN=PASS/FAIL`
`SOURCE_5MIN_REFERENCE=1149_HASH_MATCHED/FAIL`
`TESTER_CALLBACK_5MIN_SUBSEQUENCE=PASS/FAIL/UNVERIFIED`
`FULL_DAY_VIRTUAL_EVENT_ORACLE=PASS/FAIL/UNVERIFIED`
`BROKER_UTC_OFFSET=VERIFIED/UNKNOWN`
`METAQUOTES_DEMO_TO_FUNDEDNEXT_PARITY=UNVERIFIED`
`ALPHA_VALIDATED=NO`
`FUNDED_DEPLOYMENT=NO_GO`

No main merge, live trades, funded connection, risk-cap changes or reopening sealed historical periods. Never commit raw private quote files, identity/account details, or API tokens.

Official references:
- https://www.metatrader5.com/en/terminal/help/algotrading/testing
- https://www.metatrader5.com/en/terminal/help/algotrading/tick_generation
- https://www.mql5.com/en/docs/event_handlers/ontick
- https://www.mql5.com/en/docs/dateandtime/timegmt
