# FINAL STATUS (after phase 3: engine v2 + pre-registered diagnostics) - Model: Sonnet 5.5, 2026-11-19
The previous status (batch 2) is preserved as `FINAL_STATUS_batch2.md` and in `snapshots/`. This is a checkpoint, not a completed 100-strategy deliverable, and it was not caused by a usage limit.

## Headline
- **Candidates implemented in total: 20 (S001-S020). New strategy IDs this phase: 0.** None of the 5 newly examined hypotheses passed the pre-registered evidence rule, so none was implemented or back-tested.
- Survivors of all development gates: **0**. Frozen top five: empty. Merits referee holdout: **No**. Nothing is claimed profitable.

## What was executed
| Step | Done | Evidence |
|---|---|---|
| Snapshot before changes | 175 files, SHA-256 manifest; later diff shows only RESEARCH_LOG.csv (3 appended rows) and code/report.py (output filename) changed | `snapshots/SNAPSHOT_pre_phase3_MANIFEST.sha256`, `snapshots/snapshot_diff_report.txt` |
| Engine v2 (D1-D5) | Written alongside unchanged v1 | `code/engine_v2.py`, `ENGINE_V2_DELTA.md` |
| Synthetic regression tests | **21/21 PASS** | `audit/engine_v2_tests.txt` |
| Full-data regression (20 signal files, v1 vs v2) | No yearly sign change; deltas -7.7..+13.9 USD; all-20 combined account: net -$4,026.59, max DD $4,042.67 | `audit/engine_v2_regression.csv`, `audit/engine_v2_account_all20.json` |
| Research | Full texts read: Krohn et al. (BoC WP), Evans (MPRA), Breedon & Ranaldo (SNB WP); Lo-MacKinlay, Heston et al., Ito-Hashimoto only at abstract level | `RESEARCH_DIAGNOSTICS_NEXT.md`, RESEARCH_LOG.csv R17-R19, `research_downloads/` |
| Pre-registration (before any diagnostic) | 5 hypotheses, exact parameters, expected counts, costs, falsification; SHA-256 guard enforced in code; clarifications in an errata file | `NEXT_BATCH_REGISTER.csv`, `.sha256`, `NEXT_BATCH_REGISTER_ERRATA.md` |
| Diagnostics (time-blocked bootstrap, 2,000 resamples) | 25 result rows incl. per-pair, context and control rows | `NEXT_BATCH_RESULTS.csv` |
| Harness power test | planted edge detected; null/negative/below-cost/low-n not flagged; 0/40 false positives | `audit/diagnostics_tests.txt` |

## What passed / failed
- **Passed:** engine v2 tests (21/21); v1-vs-v2 regression (no sign flips); harness power test; register hash guard.
- **Failed (hypotheses, all falsified under the pre-registered rule):** H1 intraday W-pattern windows (legs E and L); H2 cost-aware overlap timing; H3 variance-ratio regime; H4 volume-spike exhaustion; H5 failed-break reversal. Details and effect sizes in RESEARCH_DIAGNOSTICS_NEXT.md.
- **Mistakes found and disclosed:** (1) my earlier S003 mis-specified the Krohn et al. windows (2h pre / 8-bar hold vs the paper's ~6h windows), so its failure did not test the paper's mechanism; H1 now does, and also fails after cost; (2) the register's cost wording ("entry + exit spread") and one remark about the 23:45 exit were inaccurate versus engine mechanics - corrected in the errata, not by editing the register; (3) H5's expected trade count was too low (~870/yr observed vs 100-250 registered); (4) two test-geometry mistakes in my own tests, fixed in tests only.
- **Merging decision:** plan ranks 1-3 (fix reversal, pre-fix drift, local-hours depreciation) are one phenomenon, so they became one hypothesis (H1) rather than three; plan rank 4 (cost-aware timing) is an overlay, not a strategy.

## Key numbers
Post-cost mean per trade (pips): H1 leg E -0.55 (CI99 -3.79..+2.35); H1 leg L -1.52; H3 regime rule -1.48; H4 spike fade -1.60; H5 failed-break fade -1.72. Gross effects in H1 have the sign reported by the literature (EURUSD/GBPUSD lower in European hours; GBPUSD higher after the London fix) but are 0.4-1.1 pips, versus 1.0-1.3 pip modelled cost and the paper's ~2.7 pips gross. AUD/NZD post-London returns are negative, unlike the paper.
Number of strategy parameter trials added: **0** (cumulative strategy trials remain 89); registered diagnostic tests: ~9 decision tests (25 rows incl. descriptive/control).

## Limits that still apply
Modelled costs; bid-only M15 bars; broker clock inferred (ET+7, supported by a volatility peak at 17:00 broker = 10:00 ET); swaps ignored; 2-year sample has too little power to detect edges smaller than about 2-3 pips post-cost (CI99 half-widths 1.0-3.1 pips); both years were seen during development; several sources read only at abstract level; FundedNext limits remain unverified secondary figures.

## Next highest-value experiment (not started)
**Power-first screen of every remaining registry idea before any new strategy is written**: for each candidate frequency and holding horizon, compute from the existing data the minimum post-cost edge detectable at 99% with time-blocked resampling, and compare it with the effect size claimed by the supporting paper. Only ideas whose literature effect exceeds both the modelled cost and the detectable minimum should proceed. Expected to eliminate most of the remaining 69 planned ideas cheaply and honestly. Data that would change the answer most: Bid/Ask tick history and a longer sample (2018-2022), see DATA_REQUIREMENTS.md.

## Continuation checklist
1. Run `python -I code/test_engine_v2.py`, `regression_v2.py`, `diagnostics.py`, `test_diagnostics.py` (all deterministic) to reproduce this phase.
2. Build `code/power_screen.py` (MDE per frequency/horizon) and register its outputs before using them to choose hypotheses.
3. Use engine_v2 for all new work; keep v1 results as historical record.
4. Keep the register-first rule: write parameters and falsification criteria, hash them, then run.
