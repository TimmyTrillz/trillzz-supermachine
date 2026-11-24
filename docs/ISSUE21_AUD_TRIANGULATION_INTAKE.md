# AUD triangulation prospective capacity screen — V1 (2026-11-24)

**Status: no real three-pair data; no alpha, no funded order; V2/V3 unchanged.**

## Why this is different
Unlike rejected H4 relative strength, this mechanism tests whether *executable-side* AUDJPY and USDJPY snapshot quotes imply a potential lead in DIRECT AUDUSD:

- Cross AUDUSD **Bid** = AUDJPY **Bid** / USDJPY **Ask**
- Cross AUDUSD **Ask** = AUDJPY **Ask** / USDJPY **Bid**
- Direct LONG signal if cross Bid - direct AUDUSD Ask >= 2.0 AUDUSD pips.
- Direct SHORT signal if direct AUDUSD Bid - cross Ask >= 2.0 AUDUSD pips.

**No triangular arbitrage execution is implemented.** We research only one hypothetical 0.01-lot DIRECT AUDUSD leg. The two cross pairs are informational inputs, not trades. An implied cross bid/ask cannot substitute for verified, synchronous executable venue orders.

## Exact rules frozen before the first prospective trading day

[research/aud_triangle_registration_20261124.json](../research/aud_triangle_registration_20261124.json) is the locked declaration.

- Source: MetaQuotes-Demo single terminal, AUDUSD, AUDJPY, USDJPY complete original \`CopyTicksRange(..., COPY_TICKS_ALL)\` tick records. Source clock to real UTC NOT authenticated. **Earliest admitted server-epoch timestamp: 1795564800000**, numerically 2026-11-25 00:00 if interpreted UTC, but don't claim that offset is proven. First capacity day 24h; one-hour windows for initial source quality.
- Quotes must be positive, uncrossed, same single-demo-server clock, monotonically ordered; all records and original file hashes preserved. Quote change flags only indicate what changed; they never mark unchanged values stale.
- Signal can trigger only on a single **AUDJPY or USDJPY changed-quote event**, from a unique timestamp across all three streams; events stamped at exactly the same millisecond across different symbols are **ambiguous**, not ordered into fictitious millisecond leads.
- AUDUSD snapshot and other cross leg must have timestamps STRICTLY earlier than trigger, and all three quote snapshots must be <=250ms old on server time. No latest-file/last-known snapshot from after the decision.
- Fixed 2.0 pip discrepancy threshold, 5-minute accepted-candidate cooldown.
- **First direct AUDUSD quote at >=t+1000ms and <=t+1500ms** is the earliest modeled entry; **first direct quote at >=entry+60000ms and <=entry+60500ms** is modelled exit. No assumption of zero response delay or midmarket fill.
- Cost: BUY entry Ask+slippage/SELL exit Bid-slippage; SHORT entry Bid-slippage and cover Ask+slippage. Provisional $0.14 roundtrip commission per 0.01 lot. Report 0/1/2-pip per-side stress. Internal USD notional <=$1000.
- **No stop path, account stop, financing, gap-fills or real roundtrip order latency implemented in this capacity-only screen.** Until added, hypothetical net P/L is *diagnostic* and cannot be evidence of deployable positive expectancy. Source-timestamp age does not measure feed network arrival freshness. No settlement at intended time if no quote within 500ms; count it missing instead of constructing a price.
- **Unit of inference is FUTURE independent calendar DAYS**, never the number of highly dependent ticks/events. Need at least 20 separately prospectively collected days for an initial capacity consistency review; 60-day event-day OOS plus robust cost/risk checks before any alpha promotion. Pre-register all future strategy tuning and untouched sets BEFORE seeing outcomes. One-day success is not profit evidence.
- Controls (future separate design): reversed direction, fixed long/short at identical admitted timestamps, and time-shifted cross pair placebo. No adaptive threshold search on consumed days.

## Local Windows Codex first executable task

This branch has:
- \`mt5/TrillzzThreePairDemoTickExport.mq5\` — **NEW** default-disabled, read-only script; explicitly DEMO account and not in tester, requires actual AUDUSD/AUDJPY/USDJPY selected in Market Watch on SAME terminal, verifies symbol currency base/profit and positive contract; each call exports at most one completed hour; writes **three separate files** with immutable unique prefix and identical \`time_ms;bid;ask;bid_update;ask_update;available\` columns. **NOT NATIVE COMPILED YET.**
- \`research/aud_triangle_capacity.py\` — same-server causal as-of cross quote screen, source SHA pinned at CLI, future-only one-day fence.
- \`tests/test_aud_triangle_capacity.py\` — 16 synthetic deterministic cases. GitHub Actions branch-only workflow runs them; consult actual workflow conclusion. These tests do not validate source server clock or latency.

Perform one native data-quality smoke capture when a completed hour is available on/after Nov25 prospective server-clock cutoff. Do not open already protected historic date ranges, change frozen V3 or connect a funded account.

1. Native MetaEditor 6327: compile NEW script only; capture log/hash, zero order APIs. Confirm default-disabled refusal on MetaQuotes-Demo, and non-demo refusal from code review/synthetic if possible.
2. Confirm names/spreads for all **three exact symbols on same demo server**. If pair absent, fail \`SOURCE_UNAVAILABLE\` rather than mixing brokers.
3. Run one explicitly enabled completed-hour export, with unique prefix describing that exact server hour, \`FromServerEpochSeconds\`, \`ToServerEpochSeconds\`. Validate each file's timestamps, quote values, counts and SHA256; keep raw demo source private.
4. **Don't run the one-day Python candidate scanner on a partial hour as a commercial result.** After a full prospective server day is available, export all completed non-overlapping hours for the three symbols; concatenate originals per symbol with exactly one header, retaining each segment hash and a continuity manifest, and reject any missing hourly segment. Do not silently fill missing quote gaps.
5. On a genuine complete day, from project root, run:

\`\`\`powershell
python -B -m unittest tests.test_aud_triangle_capacity -v
python -B -m research.aud_triangle_capacity --audusd "C:\\PRIVATE\\AUDUSD_FULLDAY.csv" --audusd-sha256 "<ACTUAL_SHA256>" --audjpy "C:\\PRIVATE\\AUDJPY_FULLDAY.csv" --audjpy-sha256 "<ACTUAL_SHA256>" --usdjpy "C:\\PRIVATE\\USDJPY_FULLDAY.csv" --usdjpy-sha256 "<ACTUAL_SHA256>" > "C:\\PRIVATE\\triangulation-capacity.json"
\`\`\`

Each placeholder must be replaced by an actually existing private file/hash, not invented. If any source missing or SHA differs, stop. Report actual 3-pair counts, strict causal candidate counts, age/ambiguous-timestamp rejections, delayed fill/exit coverage and capacity across 0/1/2 pip slippage. Label \`CAPACITY_ONLY_NO_ALPHA_OR_TRADE\`; no claims of positive expectancy.

**Readiness gates:** quote source+server parity NOT VERIFIED until three original data streams acquired; UTC and wall-arrival latency UNVERIFIED; historical order fulfilment UNVERIFIED; rules remain hypothetical. V3 native 2026-11-23 real-tick parity remains preserved, not altered. **FUNDED_DEPLOYMENT=NO-GO.**
