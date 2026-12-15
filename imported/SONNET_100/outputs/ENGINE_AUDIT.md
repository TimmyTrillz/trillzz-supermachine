# ENGINE AUDIT (batch 1; re-run after each batch)

Code: `code/engine.py` (simulation), `code/strategies1.py` (signals), `code/run_batch.py` (runner). Pure Python stdlib.

## What was verified (and how)
1. **No look-ahead in signals - empirical truncation test.** For each selected config the strategy was re-run on data truncated at 2023-07-03 12:00 and again at 2024-04-02 12:00 (including all derived daily features), and signals up to the cut were compared with the full-data run. Result for S001-S010: **identical in both cuts** (booleans printed by run_batch.py and stored in `batches/batch1_results.json` under `audit`). This would fail if any rule used bars after the signal bar or an incomplete day. It does not prove every possible leak (e.g. a leak that only uses data within the same bar is excluded by design: signals use bar i's close and trades fill at bar i+1).
2. **Next-bar fills.** Unit test T1 (`ENGINE_TESTS.txt`): entry price = open of bar i+1 (+spread+slippage for BUY), never the signal bar's close. Signals whose next bar is not the next 15-minute candle (data gaps) are skipped and counted (T8; skip counts in batch results: S001 4, S004 27, S006 1, S008 33, others 0).
3. **Bid/ask.** Data are BID only. Longs pay ask (bid + modelled spread + slippage) on entry and exit at bid; shorts sell at bid and are stopped/covered at ask = bid + spread. Short stops/targets are evaluated on ask-adjusted highs/lows (T3, T4, T5).
4. **Stop vs target in the same bar:** stop assumed first (conservative, T2). Stop gaps through the level fill at the worse bar open. Stops get extra slippage; targets fill at the level (optimistic if price only touches it; at 1.5x/2x scenarios slippage is higher).
5. **Costs.** Modelled spread per pair (EUR 0.8, GBP 1.1, AUD 1.1, NZD 1.6 pips), doubled in broker hours 23:00-00:59; slippage 0.1 pip/side base; stress 1.5x (slip 0.3, $0.07 commission) and 2x (slip 0.5, $0.14). These are hypotheses, not broker terms. Historical `spread_points` are 17-56% zero and were NOT used.
6. **Exposure/overlap.** One open position per strategy and symbol; overlapping later signals are skipped (counted in the `skips` field of the ledger). Different symbols can be open simultaneously; no portfolio-level limit applied, 0.01 lot each, no notional scaling, no compounding.
7. **Timestamps / DST.** All times are the file's broker_time strings, unchanged. Broker timezone is UNVERIFIED. Evidence (DATA_VALIDATION.md): no Sunday bars, Friday last bar 23:45, peak tick-volume at 15-17 in both winter and summer, which is what a New-York-close server that follows US DST would produce. Strategies S003 (fix at 18:00) and S005 (London open 09:00) depend on that inference and are flagged timestamp-sensitive; around the 2-3 weeks per year when US and UK DST differ they are off by one hour.
7b. **Day definition.** A "day" is the broker calendar date (NY-close aligned); daily features use completed days only.
8. **Missing data.** No duplicate or non-monotonic timestamps, no OHLC inconsistencies. Gaps: 3 non-weekend gaps >2h per pair (Christmas, 2024-07-02 12:00 48 bars, 2024-12-25). 2024-01-01 absent. The engine flats positions before any >1h gap at the previous bar's close (a tiny look-ahead for holiday gaps, which are not predictable from the data alone; weekends are predictable). 2022 rows used only as warm-up (no P&L; signals begin 2023-01-01). Cross-pair strategies use timestamps present in both pairs.
9. **Sample size.** 12,669 simulated trades across 10 selected configs (≈1,000-3,000 for several, but <100 per year for S010). Trade-level t-stats treat trades as independent, which is optimistic (overlapping/correlated pairs).
10. **Not modelled:** swap/financing, weekend gaps in stops, requotes/rejections, partial fills, commissions in the base case, intrabar path order beyond the stop-first rule, spread widening at news. P&L is paper only.
11. **Selection hygiene.** Variant chosen by 2023 results only; 2024 reported frozen. All 52 variants and their signal files are preserved (`attempts/`, `TRIAL_LEDGER.csv`).

## Known limitations
- The truncation test checks the selected variant of each strategy, not all 52 (the other variants share the same generator code).
- Equity-curve statistics use closed trades plus end-of-day mark-to-market on bid close; intraday floating drawdown is not tracked.

## Batch 2 addendum (S011-S020)
- Truncation (look-ahead) test repeated for the 10 selected configs at both cuts: identical signals in all 20 comparisons (batches/batch2_results.json -> audit). H4 features use only blocks completed at their last M15 bar.
- 37 new variants logged (cumulative 89). Total simulated trades of selected configs across both batches: 24,817.
