# UPDATED FINAL STATUS - after phase 4 (power-first research screen) - Sonnet 5.5, 2026-11-19
Earlier status files are preserved unchanged (`FINAL_STATUS.md` = phase 3, `FINAL_STATUS_batch2.md`). This is a checkpoint, not a usage-limit stop.

## Headline
- **No Class A hypothesis exists.** Of 80 screened ideas: A 0, B 10, C 17, D 5, E 48. They collapse to 30 mechanisms: A 0, B 3 (M01 fix windows, M03 round numbers, M20 monthly momentum), C 10, D 2, E 15. Only ~9 mechanisms are distinct *and* have substantive evidence.
- **Therefore nothing was pre-registered for implementation and nothing was implemented or back-tested** (rule: at most three Class A). Strategies implemented overall remain S001-S020; survivors 0; frozen top five empty; no holdout referral. No profitability is claimed.
- Classes are research priorities, not evidence of profitability.

## Outputs produced (all verified present)
| File | Content |
|---|---|
| `POWER_SCREEN.csv` | 80 rows (S021-S100): mechanism, distinctness, source + date, methods inspected (full text / abstract / none), market-timeframe-period-instruments, reported effect, data required, testability, template, N usable, independent N, clusters, SD, cost base/stress, minimum gross for positive net, MDE80/MDE90 at adjusted and unadjusted alpha, expected gross/net pips (UNKNOWN where the source gives none), annual $ at 0.01 lot, power status, class, reason, score, rank, sufficiency, plain English |
| `POWER_SCREEN_REPORT.md` | Inventory, classification, economic viability, power, limitations, Task F decision |
| `POWER_ANALYSIS_TESTS.md` | 11 verification checks + planted-effect tables for 6 templates x 10 effect sizes (R=1,000 each) |
| `RESEARCH_PRIORITY_TOP10.md` | Scored ranking of the 10 strongest A-C mechanisms, notes, promotion paths |
| `POWER_SCREEN_DASHBOARD.html` | Self-contained offline dashboard (no external files): 8 cards, 3 SVG charts (effect vs cost, MDE vs cost, interactive power curves), 30-mechanism table with plain-English detail rows, 80-idea table with search, verification list, warning banner |
| `phase4_data/` | screen.json, planted_effect.csv, power_grid.csv, checks.json (inputs to the reports) |
| Code | `code/power_lib.py`, `power_screen.py`, `power_tests.py`, `power_grid.py`, `build_phase4_docs.py`, `dashboard_template.html` |

## Verification
- **Calculations:** 11/11 checks pass (cluster SE equals iid SE for singleton clusters; MDE80 equals 2.8 x SD/sqrt(N) analytically; null size 4.7% for the cluster-robust test versus 41.7% for a naive iid test on clustered data; planting MDE80 gives 77% detection on synthetic and real cluster structure; template rebuild reproducible; analytic SE 0.760 vs week-block bootstrap 0.761; event counts reconcile with the phase-3 diagnostics (2,036 - 1,928 = 108 = 27 excluded DST days x 4 pairs); false-positive rates at the adjusted alpha 0.1-0.6%).
- **Dashboard:** opened in the in-app browser: 0 console errors, 30 mechanism rows, 80 idea rows, 3 SVG charts, 11 check rows; screenshots of the charts reviewed.
- **Preservation:** all 203 files in the pre-phase-4 snapshot are byte-identical now (`snapshots/snapshot_phase4_diff_report.txt`: 0 differences). No 2025-2026 data exists in or was accessed from this workspace; no other workspace was read.

## Failures, corrections, limitations
- Check T8 first failed because I set its acceptance band around 5% instead of the correct one-sided 2.5%; the band was corrected and the failure recorded in the test text (simulation unchanged). Check T4 first used a single noisy SE and gave 72%; it now uses the mean SE of 60 datasets (77.5%). **The MDE is therefore slightly optimistic (about 3 points of power at nominal 80%).**
- Pip conversion of Krohn et al.: EUR post-London 2.95 pips/day and pre-ECB 3.81 pips/day (earlier phase-3 text said "about 2.7 pips", a rougher figure). Only fixing studies give pip-convertible effects; all other effect sizes are UNKNOWN. The $163/yr at the published size applies the EUR size to four pairs (optimistic upper bound).
- Sources: Osler, Evans-Lyons, ABDV, Menkhoff et al. and others were verified at abstract level only; M09, M11, M13, M14 have no verified source.
- Month-based templates (M06: 22 clusters, 88 events; M20: 24 clusters, 104 events) give only order-of-magnitude MDEs. Templates for generic E-class ideas are surrogates.
- Class assignment uses my documented thresholds and score weights; a different weighting would reorder ranks 3-10 but would not create a Class A (no mechanism has a known pip effect above stressed cost and below its own MDE).

## Next research priority
1. **Within current data:** M03 (round-number clustering). It is the only supported, untested mechanism whose sample can resolve cost-sized effects (MDE80 0.94 pips vs cost 1.42; 7,698 events, 4,174 independent). Its effect size is UNKNOWN, so the next step is an effect-calibration *event study only* (draft in RESEARCH_PRIORITY_TOP10.md, NOT registered). It becomes Class A only if the net-of-cost mean has a positive CI99 lower bound in both years. This needs your go-ahead because it is Class B.
2. **Needs new inputs (highest value overall):** a longer history (2018-2022) and bid/ask tick data would let the fixing effect (M01, Class B) be judged at all; macro calendar, rates/swaps, or order flow would unlock M07, M08, M10.
3. Keep the register-first rule (hash before running) and engine v2 for any new work.
