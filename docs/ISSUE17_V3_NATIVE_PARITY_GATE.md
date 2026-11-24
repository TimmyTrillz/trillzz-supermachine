# Issue #17: native V3 quote-snapshot validity parity gate

**Engineering status: SOURCE IMPLEMENTED; PYTHON MODEL 14/14 SYNTHETIC TESTS PASSED; V3 MQL5 NATIVE_UNCOMPILED; NATIVE V3 PARITY UNVERIFIED; ALPHA NONE.**

## Evidence leading to this version
The owner's local MT5 Issue #15 run (MetaQuotes-Demo, 2026-11-23, AUDUSD H1, `Every tick based on real ticks`) reported 261,385 EA callbacks, a 1,149/1,149 same-server independent extraction match in 10:00–10:05, and 939/939 V2 ledger events versus the old Python oracle. A 4:31 PM Issue #16 **real private tape forensic** reported 937/937 legacy `quote_halt` rows matched: **0 malformed/crossed quotes**, **937 positive uncrossed quotes** rejected solely due to the 2-second *last price-change* rule; 936 were repeated logs after first irrevocable halt, with 445 contiguous runs. These are owner-reported artifacts on the Windows PC, not independent file access within GitHub.

Official source: https://www.mql5.com/en/docs/constants/structures/mqltick . Each `MqlTick` contains latest Bid/Ask even if only one side changed; flags indicate what CHANGED. In addition https://www.mql5.com/en/docs/event_handlers/ontick documents possible `OnTick` coalescing. A lack of price changes for two seconds is not proof of a stale transport/feed.

## What we actually changed (separate files, never overwrite V2)
- `mt5/TrillzzPaperReplayV3TickValidity.mq5`: new tester-only order-free V3. It requires tester mode and two explicit enable flags, 0.01 min lot, AUD/USD profit currency and 100,000 contract, fresh immutable output names, original $1000 notional and $6.20 modeled fixed reserve, max $12.50 or 0.25% equity trade cap, $50 internal daily loss and $4,850 floor. It **accepts valid positive, uncrossed Bid/Ask snapshots regardless of the per-side change flags**, but preserves those flags in the callback tape for diagnostics.
- Source time moving backward, an unavailable/nonfinite/zero/crossed quote, and earlier ledger I/O failures still fail closed. The **first quote or clock quality fault emits one `quote_halt` or `clock_halt` event** and permanently latches the virtual trading halt; subsequent fault callbacks increase `repeated_fault_warnings_suppressed` without spamming the ledger. A closing quote can still settle a virtual position at stopped/time-exit while the halt remains active, producing `close_halt`. A position still exposed at tester teardown becomes `unresolved`; settlement and P/L are never fabricated on bad quotes.
- **Important:** the V3 only *observes source-time gaps*. It does **not** claim to detect absence of wall-clock ticks/network outages. An independent heartbeat timer plus broker exposure/stop reconciliation is a distinct FUTURE prerequisite for ANY real trade executor. The source stays order-free.
- `research/v3_tick_oracle.py`: separately written decimal-based V3 event reconstruction from the actual observed callback tape, with strict CSV field/clock validation and `--ledger` native event comparison; independent signal file, matching `--hold-hours`. It compares all event fields within 1e-6 USD/price tolerance and reports virtual diagnostics.
- `tests/test_v3_tick_oracle.py`: **14 locally executed regression tests** for legitimate unchanged Bid/Ask, true crossed/zero quotes, repeated single-halt, unknown/unresolved P/L, out-of-order tick clocks, after-halt irreversibility, floating drawdown, original notional cap and missing/duplicate signals.

## Immediate LOCAL Windows Codex task (do not use cloud)

1. Preserve V2 MQ5, EX5, the complete Issue #15 261,385-callback tape, the original signal `trillzz_signals.csv`, tester journals, 939-row ledger and SHA-256s. Use the existing authorised MetaQuotes-Demo installation. No change to any original frozen test evidence or V2.
2. Retrieve this GitHub branch and **compile only** `mt5/TrillzzPaperReplayV3TickValidity.mq5` into the active `MQL5/Experts` with actual MetaEditor 6327. Ensure **the same original deterministic signal CSV exists in `MQL5/Files` before compile**, since `#property tester_file` must transfer it to the local test agent. Capture genuine native compiler log/build, source hash, EX5 hash and zero errors. If error, repair V3 on a versioned change and recompile; NEVER edit V2.
3. Negative GUI test: verify V3 refuses `OnInit` when both flags are false, unchanged from V2. No broker trade/order calls.
4. Positive native test: same **AUDUSD 2026-11-23 through 2026-11-24 end-exclusive**, H1, `Every tick based on real ticks`, local agent only, optimization OFF, `EnablePaperReplay=true`, `ConfirmProvisionalTesterClock=true`, `MaxHoldHours=1`, same deterministic signal timestamp **1795428000;1** if native clock agrees, brand-new `PaperLedger` and `TickTape` filenames. No live order permission, no funded login. Do not change fixed risk limits.
5. Retain complete V3 callback tape, native ledger, settings, terminal/agent journal, event count, checksum hashes and server clock context. Determine actual source real ticks/gaps. **Do not expect old V2 ledger of 939 events or -$0.01 P/L**: V3 evaluates stop/mark on formerly rejected valid snapshots, so the exit or float halt may legitimately change.
6. On the same local Windows machine, run (from project root with actual private paths substituted):

```powershell
python -B -m unittest tests.test_v3_tick_oracle -v
python -B -m research.v3_tick_oracle --callbacks "C:\\PRIVATE\\issue17-v3-callbacks.csv" --signals "C:\\PRIVATE\\trillzz_signals.csv" --ledger "C:\\PRIVATE\\issue17-v3-ledger.csv" --hold-hours 1 > "C:\\PRIVATE\\issue17-v3-oracle.json"
```

If a comparison fails, capture first exact event/field/quote/time mismatch; do not round away or rewrite actual source to make it pass. Separately compare V3's **full-day** raw callback tape with V2's prior capture using strict source timestamp, Bid/Ask and flag matching: if callback counts differ, quantify coalescing/timing and report `SOURCE_TAPE_PARITY_UNVERIFIED` rather than attributing to alpha. Keep all raw ticks PRIVATE.
7. Run two separate **native synthetic fault fixtures if feasible** via isolated custom symbol or other tester-only fixture (not historical protected data): (a) valid unchanged Bid/Ask for >2s must NOT halt; (b) genuinely crossed/zero/unavailable quote must halt once, suppress repeats and retain exposure as `unresolved` if no valid close. Do not import fake quotes into MetaQuotes-Demo's real AUDUSD symbol. Report if native synthetic fixtures are not yet feasible.
8. Review actual V3 `TRILLZZ_V3_QUALITY` deinit log counters and reconcile them to the Python model. If build, event parity or any risk gate fails, reject V3 and keep V2 as original reference.

## Acceptance gates
- `V3_NATIVE_COMPILE`: PASS / FAIL / UNVERIFIED
- `V3_NEGATIVE_INIT`: PASS / FAIL / UNVERIFIED
- `V3_REAL_TICK_TESTER`: PASS / FAIL / UNVERIFIED
- `V3_SOURCE_TAPE`: MATCH / MISMATCH / INCOMPLETE
- `V3_NATIVE_LEDGER_VS_PYTHON`: PASS / FAIL / UNVERIFIED
- `V3_SAFE_INVALID_PRICE_HALT`: PASS / FAIL / ONLY_SYNTHETIC
- `INDEPENDENT_HEARTBEAT`: NOT IMPLEMENTED — NO LIVE DEPLOYMENT
- `ALPHA_VALIDATED`: NO
- `FUNDED_DEPLOYMENT`: NO_GO

Do not merge into main, place or simulate actual account orders, connect a funded account, open sealed 2014-2016 or 2021+ strategy histories, raise any risk limit or claim after-cost profitability.
