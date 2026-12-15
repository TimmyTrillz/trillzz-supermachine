# FX mechanism-level exhaustion register (Search C, TB-EXEC-004), 12 December 2026
Table: FX_MECHANISM_EXHAUSTION_REGISTER_20261212.csv (28 mechanisms; columns: tests in this project, prior-registry IDs,
best evidence, verdict class, defects found, whether a defect changed the verdict, untested distinct implementation, owner).
Sources: all lane preregs/results (A batches 1-19, B/HR batches 1-24, C1-C22), memory logs, and the prior project register
(139 rows: MECHANISMS.csv M01-M101, OPUS/Codex/True-Opus imports, combined_attempt_register.csv). Scope: FX only (plus
cross-asset signals traded in FX). No new parameter searches were run for this register.

## Verdict classes
| Class | Count | Meaning |
|---|---|---|
| NO_EDGE_SHOWN | 19 (X18 added after C23) | Tested with adequate samples; gross edge ~0 or wrong sign out of sample |
| REAL_EFFECT_BELOW_RETAIL_COST | 4 | Effect is statistically real but 0.5-few pips: X05 shock reversal, X13 month-end fix, X14 daily fix, X17 macro surprise |
| DATA_LIMITED | 1 | X15 Tokyo pre-fix leg (rollover spreads; C24 pre-registered, runs on tick data from 2026-12-14) |
| UNDERPOWERED | 1 | X27 news-conditioned big-day follow (15-36 trades/yr, t 1.1-2.7; forward shadow running) |
| ARTIFACT_CORRECTED | 1 | X09 weekend/Monday gaps (bar-minimum spread) |
| OPEN_IN_B | 2 | X06 multi-day mean reversion, X19 non-US central-bank follow-through |

## Did a modelling defect cause a wrong rejection?
No FX rejection traced to a defect. Defects found and their effect:
1. MT5 spread_points = bar minimum spread -> week-open/rollover fills too cheap. Created FALSE WINNERS (F10 Sunday gap, A b8
   EURJPY Monday), not false rejections. Rule since: no fills 20:00-01:00 UTC or in the first 4 h of the week.
2. HR b1 long time-exit spread bug: fixed before selection. 3. C16 one-bar look-ahead (bar open-time index): false winner,
   fixed before reporting. 4. B stock contexts used the FX week-open guard (stocks only; rerun by C, no verdict change).
5. pandas microsecond datetimes (A b2): caught. 6. Shared cost model gaps (A's to fix under TB-EXEC-004): no signed swap;
   commission stated in pips for USD-quote pairs. C's engines convert pip value per timestamp (qval) and charge 0.5 pip/night;
   repricing C10-C22 with the shared model changed no verdict (results/C10_C22_SHARED_COST_REPRICE.md).
7. Contradiction to note: daily-fix effect sign differs between C13 (bid-to-bid incl. exit spread, +~0.5 pip pre-fix) and B20
   (mid-to-mid, ~0). Both are far below cost, so the verdict holds either way.
A cost-model revision cannot revive the NO_EDGE classes (gross ~0). It could matter only for the four BELOW_COST mechanisms,
and those need < ~1 pip round trip, below FundedNext's commission alone (1.4 pips EURUSD).

## Data limits vs demonstrated absence
- Demonstrated absence: X01-X04, X07, X10-X12, X16, X20-X26, X28.
- Data limits that block a materially different implementation: X15 pre-fix gotobi (needs tick spreads; A starts tick
  collection 2026-12-14), X18 daily 2y-yield differentials (US only via laptop browser), X20 retail/dealer/option positioning
  (paid), X23 oil -> CAD (no oil feed), month-of-year seasonality (15 observations per month; not fixable by data).

## Economically different implementations still untested (outside B's slice)
1. X18 daily market-implied rate-differential momentum (US vs German/UK/Japanese 2y yields). Prior: low (C9/C11/C18 show
   rates/risk move FX contemporaneously). Needs free daily foreign yields via the laptop browser.
2. X15 Tokyo pre-fix leg, only once tick spreads exist (A's collector), and only if pre-fix spreads are < ~1 pip.
3. X27 news-follow: leave to forward shadow (A tracker) rather than more historical variants.
Everything else in FX is exhausted on free data at FundedNext costs. Recommendation: no further C parameter searches
unless items 1-2 become feasible; any new idea must name a mechanism absent from this register.

## Update 16:10 UTC
- X18 tested (C23, results/C23_RESULT_20261212.md): daily 2y yield differentials -> NO_EDGE_SHOWN.
- X15: C24 pre-registered (PREREG_C24, sha 06cdd430) and coded; runs once >= 5 days of tick spreads exist (check moved to 2026-12-22 06:00 UTC: the 0 UTC hour has only 4 non-week-open days before 21 Dec).

## Update 2026-12-15 (TB-EXEC-005)
- X15 owner corrected to Search C (C24 pre-registered; B's post-fix leg closed). C24 check moved to 2026-12-22 06:00 UTC because the
  tick table's hour-0 row excludes Mondays (week_open), so 5 Tuesday-Friday Tokyo mornings exist only after 22 Dec.
- New X29 Japan MOF weekly portfolio flows -> JPY (C25) and X30 SNB sight deposits -> CHF (C26): both NO_EDGE_SHOWN, 0/32.
  Result: results/C25_C26_RESULT_20261215.md. Totals now: 30 mechanisms, NO_EDGE 21, REAL_BELOW_COST 4, DATA_LIMITED 1 (X15),
  UNDERPOWERED 1, ARTIFACT 1, OPEN_IN_B 2.
- 2026-12-15 X31 Fed vs ECB balance sheets -> EURUSD (C27): NO_EDGE (sign flips 2010-17 vs 2018-24). 31 mechanisms, NO_EDGE 22.
- 2026-12-15 X32 USD funding stress (C28, old M31 unblocked with FRED CP data): UNDERPOWERED crisis-conditional lead; follow V +0.19 R but top-5 days carry it. 32 mechanisms.
- 2026-12-15 X32 -> NO_EDGE after C28B: frozen rule on unused 1999-2009 data +0.004 R, day-t 0.03, 2008 -36.8 R.
