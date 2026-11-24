# Issue #21 — prospective exporter V1.1 hardening, 2026-11-24

## Why this patch is necessary BEFORE new data collection
The compiled V1.00 \`TrillzzThreePairDemoTickExport.mq5\` is preserved and must NOT be overwritten. Native compilation succeeded owner-reported 0 errors/0 warnings, but its disabled native refusal wasn't executed and AUDJPY availability wasn't independently established. Its first eligible numeric server-epoch window \`[1795564800,1795568400)\` had not opened on Nov 24 2026 17:49 user time. It contains no trade/order interface.

MetaQuotes documents that \`TimeTradeServer()\` is a terminal-calculated clock **dependent on computer time settings**, so it should not be used to prove a prospective interval has completed while Windows Time has reported UNSYNCHRONIZED:
https://www.mql5.com/en/docs/dateandtime/timetradeserver

MetaQuotes documents that \`CopyTicksRange()\` may return partial available ticks with \`ERR_HISTORY_TIMEOUT\`, requiring explicit inspection of the function error, not just a positive tick count:
https://www.mql5.com/en/docs/series/copyticksrange

**Separate recoverable V1.01: \`mt5/TrillzzThreePairDemoTickExportV1_1.mq5\`**, same order-free three-pair export, *only* these changed gates:
- Interval completion uses \`TimeCurrent()\` (timestamp of last received Market Watch server quote) without a +60s future margin, rather than locally calculated \`TimeTradeServer()\`. It is conservative: if market quotes are stale, it REFUSES export rather than declaring a future range complete. It does not prove UTC mapping.
- \`CopyTicksRange\` immediately snapshots \`GetLastError()\` and refuses any nonzero error code, including a positive-count partial-sync timeout; the original source never treated positive count with a partial error as a failure. This is data-quality fail-closed behaviour, not proof of a complete broker tick archive.
- Original V1.00 and its previously reported source/EX5 hashes remain untouched. V1.01 is **NOT compiled yet** and the disabled/refusal gate is **NOT natively verified**.

## Next executable actions on existing LOCAL Windows Codex, even BEFORE eligible hour
1. Check Market Watch and open **all three exact symbols** AUDUSD, AUDJPY, USDJPY on the existing MetaQuotes-Demo. Select AUDJPY if absent (normal terminal UI; no market order), inspect actual Bid/Ask and \`SymbolInfo\` base/profit/contract metadata. Do not combine accounts/servers.
2. Compile **V1.01 only**, saving compiler log/source/EX5 SHA256; do not overwrite compiled V1.00 or the V3 parity baseline. Run V1.01 with \`EnableThreePairExport=false\` on DEMO and confirm it refuses without writing files. No live/funded account.
3. Without waiting for ticks, record \`TimeCurrent()\` server-quote timestamp, \`TimeTradeServer()\`, \`TimeLocal()\`, \`TimeGMT()\`, Windows Time sync status **for diagnosis only**; Windows unsynchronized -> no trusted UTC anchor. Never align the independent prospective research days to an unverified UTC clock.
4. When a completed one-hour **original, preregistered future numeric server-epoch** interval exists, use \`EnableThreePairExport=true\` on DEMO with a new unique prefix and exact interval. Require 3 true original CSVs, monotonic tick timestamps, full-window coverage according to session schedule, \`GetLastError()==0\`, source file SHA256 and no invalid cross quotes. Do not treat three separate \`CopyTicksRange\` requests as a single atomic synchronized arrival feed.
5. If missing AUDJPY, incomplete historical sync, time guard refusal, or 0 ticks, report exact gate and stop. Do not select older/protected history or use surrogate source.
6. Only later, with all 24 original prospective segments for each symbol and independent-day sample plan, run frozen \`research.aud_triangle_capacity\` with source-hash arguments; report count/cost/availability as capacity only, no alpha and no broker execution parity.

## Status
\`V1.00_NATIVE_COMPILE=PASS_REPORTED\`
\`V1.01_SOURCE_CREATED\`
\`V1.01_NATIVE_COMPILE=UNVERIFIED\`
\`V1.01_DISABLED_INIT=UNVERIFIED\`
\`AUDJPY_AVAILABILITY=UNVERIFIED\`
\`REAL_THREE_PAIR_DATA=NOT_ACQUIRED\`
\`ALPHA=NONE\`, \`FUNDED_DEPLOYMENT=NO_GO\`.
