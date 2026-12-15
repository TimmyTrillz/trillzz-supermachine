# UPDATED FINAL STATUS - after phase 5 (M03 round-number diagnostic) - Sonnet 5.5, 2026-11-20
Earlier statuses are preserved: `UPDATED_FINAL_STATUS_phase4.md`, `FINAL_STATUS.md` (phase 3), `FINAL_STATUS_batch2.md`. This is a checkpoint, not a usage-limit stop.

## Headline
- **M03 verdict: NOT SUPPORTED (adequately powered).** Fading first touches of round prices in New York hours lost 1.87 pips per event after modelled cost (gross -0.42, cost 1.45), negative in 2023 (-2.12) and 2024 (-1.60); excess over ordinary prices -0.66 pips (95% CI -1.39 to +0.07). The corrected MDE80 (1.23 pips) is below cost, so a cost-sized effect would have been detected.
- **No M03 strategy was created.** Strategies implemented overall remain S001-S020; survivors 0; frozen top five empty; no holdout referral; nothing is claimed profitable. Class A hypotheses: none. M03 moved from Class B to Class D.
- No 2025-2026 data exists in this workspace or was accessed; the Opus workspace was not accessed.

## Outputs (all present)
| File | Content |
|---|---|
| `M03_FROZEN_REGISTER.md` + `.sha256` | Primary event, direction, hold, hours, costs, controls, success criteria, verdict logic, full exploratory list; frozen before outcomes (hash enforced by code) |
| `M03_EVENT_RESULTS.csv` | 28 analyses: 1 primary, 2 secondary descriptive, 25 exploratory: counts, gross/cost/net by year, CIs (95% and 99.5%, week-block bootstrap), control and excess, design effect, independent N |
| `M03_STATISTICAL_REPORT.md` | Research basis (documented mechanism vs assumptions), results, class distinctions, corrected power table, exploratory summary, defect disclosure |
| `M03_VISUAL_DASHBOARD.html` | Self-contained offline dashboard: verdict, event-type schematic, gross/cost/net chart, forest plot of all analyses, histogram, power chart, QC list, filterable table (opened in the in-app browser: 0 console errors, 28 table rows, 5 SVG charts) |
| `M03_INDEPENDENT_VERDICT.md` | Verdict, independent checks, what is and is not concluded, next hypothesis and data needs |
| `phase5_data/` | events file, power_corrected.csv (17 templates), power JSON, verification JSON, and the preserved first-run (defective) outputs |
| Code | `code/m03_lib.py`, `m03_counts_only.py`, `m03_diagnostic.py`, `m03_power.py`, `m03_verify.py`, `build_phase5_docs.py`, `m03_dashboard_template.html` (first-run lib kept as `m03_lib_run1_float.py`) |
| Research | Osler SR 125 and SR 150 full texts in `research_downloads/` |

## What passed, what failed
- **Passed:** register hash guard; independent re-implementation matches exactly (1,811 round and 5,789 control events, identical sets); calibrated MDEs reach 78-81% detection on fresh resamples; dashboard renders.
- **Failed and fixed (disclosed):** my first implementation used float pip arithmetic at the exact +-1 pip tolerance edge and found 1,806 events versus 1,811 from the independent code; fixed with integer price points. The first-run outputs are preserved; the conclusion was unchanged (net -1.86 vs -1.87).
- **Power correction:** the phase-4 formula MDE assumed a known SE and normal critical values. Simulation-calibrated MDEs differ by -2% to +5% (largest for the 22-24-cluster monthly templates). The earlier "77%" for M01L was partly Monte-Carlo noise (+-1.3 points) and partly systematic; fresh-resample power at the formula MDE is 78-85% across templates. All corrected values are in `phase5_data/power_corrected.csv`; earlier files were not edited.
- **Not assessable:** GAP_THROUGH events (zero at this spacing/tolerance); the paper's pip-denominated directional effect (UNKNOWN, not invented).

## Limitations
2 years, bid-only M15 bars, modelled costs, inferred broker clock; the paper's 15-minute look-ahead classification cannot be replicated; no order data to test the mechanism itself; the paper's sample is 1996-2000. Exploratory rows are not decision-bearing; with 25 looks, a few unusual-looking cells are expected by chance and none favourable survives cost.

## Next research priority
1. **M01 (intraday fix windows)** is the only remaining distinct, sourced, testable hypothesis and the only one with a pip-sized published effect (EUR about 2.95 pips after the London fix, 3.81 before the ECB fix). 
2. **More historical data is required before further implementation:** with 2 years the corrected MDE80 (2.90 and 4.48 pips) equals the published effect, so no verdict is possible; about 7 years of M15 bars (e.g. 2016-2022) would lower it to roughly 1.55 and 2.40 pips. **Broker bid/ask (spread) records are also required**, because the net edge at the published size is only about 1.6 pips and the costs here are assumptions. Ticks are needed only for minute-scale (Evans) or order-flow-faithful (Osler) work.
3. Without these inputs, adding more candidate strategies would only add trials, not evidence. Keep the freeze-and-hash rule, engine v2, and the corrected (simulation-calibrated) MDE for all new power statements.
