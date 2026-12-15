# ENGINE V2 DELTA

`code/engine.py` (v1) is **unchanged** and all original results (TRIAL_LEDGER, signals, trades files, reports) were produced by v1 and remain untouched (verified against the pre-phase snapshot: `snapshots/snapshot_pre_phase3_20261119/`, only RESEARCH_LOG.csv (3 rows R17-R19 appended after the snapshot) and code/report.py (its status output now goes to FINAL_STATUS_batch2.md) differ). New: `code/engine_v2.py`, `code/test_engine_v2.py`, `code/regression_v2.py`.

## Defects found in v1 and what v2 does
| # | v1 behaviour | Problem | v2 behaviour |
|---|---|---|---|
| D1 | Flat at the close of the bar before ANY gap >1h | Uses knowledge of a future gap (look-ahead) for unforeseen gaps (holidays, early Friday closes); also hides gap losses/gains | Flat only at a **calendar-known** time: Friday 23:45 bar close. Unforeseen gaps are traded through: stop/target evaluated at the reopening bar's open, adverse gaps fill at the open (+slippage). Test B1 (v1 flattened, v2 books -101 pips) |
| D2 | Favourable target gap filled at the target level | Understated profit on favourable gaps (conservative, but inaccurate) | Fills at the (better) open. Tests B3/B3b |
| D3 | Daily-floating-equity mark for shorts used the rollover-doubled spread at 23:45 | Artificial equity dips at day end | Mark at the base spread. Test B4 |
| D4 | Accounting only per strategy | No account-level view | `account_stats()`: combined daily floating equity, worst day, daily-limit breaches, max concurrent positions. Test B5 |
| D5 | n/a | Audit trail | trades carry `engine`, `flags` ('gap_open_fill'), reasons incl. `weekend_flat` |

Unchanged on purpose: next-bar-open fills, bid/ask treatment, stop-first inside a bar, slippage/cost scenarios, one position per strategy-symbol, spread doubling in broker hours 23-00.
Not fixed (documented limits): swaps, news spread widening, intrabar order unknown, constant slippage, tick-level fills.

## Regression tests
- `test_engine_v2.py` -> `audit/engine_v2_tests.txt`: **21/21 PASS** (15 re-asserted v1 behaviours: next-bar fill, stop-first, short stop on ask, cost arithmetic 1.0/2.5/4.0 pips, stop-gap fills, target conditions, hold=1 exit, overlap boundary, determinism; plus 6 new-behaviour tests B1-B5). Two initial test-writing mistakes (test geometry for B2, B4 where the exit bar coincided with the hold end) were fixed in the tests; engine_v2 code was not changed to make a test pass.
- `regression_v2.py` -> `audit/engine_v2_regression.csv`: all 20 existing signal files re-run through v1 and v2 (base cost). Results: per-strategy yearly net USD differences between -7.7 and +13.9 USD; **no strategy changes the sign of its yearly net P&L**; trade counts differ for 8 strategies (36 trades in total as the sum of absolute per-strategy differences, from weekend flats and gap handling); the v1 `gap_flat` exits (S004 80, S011 151, S018 130, S019 148, S009 31, S017 22, ...) are replaced by 'weekend_flat' (Friday close) or gap-through trading. Combined account of all 20 selected configs (v2): net -$4,026.59 over 2 years, max drawdown $4,042.67 (breaches the provisional 8% = $400 limit by 10x), worst day -$127.28 (no 4% = $200 daily breach), max 34 simultaneous positions (`audit/engine_v2_account_all20.json`). This is a "what if all 20 ran together" diagnostic, not a recommendation.
- **Conclusion:** v1's defects were not hiding an edge: v2 does not rescue any previously rejected strategy. Original results are retained as the record; v2 is used for new work only.
