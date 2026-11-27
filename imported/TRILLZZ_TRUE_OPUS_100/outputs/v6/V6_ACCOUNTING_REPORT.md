# Engine v6 accounting repair: report

Date: 2026-11-20. Model: claude-opus-5-5. This responds to the independent referee's v4 handoff review, which
confirmed 35/35 tests, 166/166 checkpoint hashes, S011 at +$122.60, 64 byte-identical S011 trades, all 12 frozen
primaries rerun and 185 byte-identical changed-trade rows. Engines v1-v5, frozen strategies, signals, results and
the audit trail are unchanged. The batch-3 checkpoint (`CHECKPOINT_BATCH3_SHA256.txt`) verified before this work began.

## Version naming
The referee asked for an "engine v5 candidate". `engine_v5.py` already exists: it is the batch-3 engine (v4 plus an
explicit overnight-swap assumption), and its SHA256 is sealed in `BATCH3_FROZEN_REGISTER.md`. Overwriting it would
break that register, so the accounting repair is **`src/fxlab/engine_v6.py` (v6.0)**. It inherits v4's price path,
clock exits and costs, and can apply the v5 swap model as an option.

## Task 1: the defect and the fix
**Reproduced exactly.** Engine v4 closed trades still open at the data end at the last historical close
(`UNRESOLVED_END_OF_DATA`) and counted that mark as realised:

| Strategy | Trade | v4 scored as realised | Clock deadline |
|---|---|---|---|
| S001 | EURUSD SELL, signal 2024-12-26 09:45 | +$4.54 | 2025-01-02 10:00 |
| S001 | NZDUSD SELL, 2024-12-26 09:45 | +$5.04 | 2025-01-02 10:00 |
| S001 | GBPUSD SELL, 2024-12-27 09:45 | +$1.68 | 2025-01-03 10:00 |
| S001 | AUDUSD SELL, 2024-12-30 09:45 | +$5.06 | 2025-01-06 10:00 |
| S008 | NZDUSD SELL, 2024-12-30 09:45 | +$6.99 | 2025-01-06 10:00 |

All five deadlines fall in the **protected 2025 period**, so these trades cannot be completed on development data.
v6 does not open the holdout to resolve them.

**v6 behaviour (each proven by a synthetic test in `tests/test_engine_v6.py`):**

| Requirement | v6 implementation | Test |
|---|---|---|
| Separate realised from unrealised | Each result has a `status`. Only `CLOSED` has `realised_usd`; open or unresolved trades carry only `unrealised_usd` | `test_open_at_data_end_is_not_realised_and_no_exit_fabricated` |
| Exclude unresolved from completed metrics | `metrics()` computes count, win rate, expectancy, PF and realised P&L from CLOSED only; open exposure reported separately | `test_completed_metrics_exclude_open_trades` (PF stays undefined rather than inflated by an open mark) |
| Preserve open positions at data boundaries | `OPEN_AT_DATA_END` keeps the entry, deadline and an unrealised mark (last bid close for BUY, ask for SELL, net of commission) | same |
| Never fabricate an exit at the final candle | `exit`, `exit_i`, `realised_usd` are `None` for open trades | same |
| Delayed entries fail closed | If the scheduled entry slot (first market slot after the signal bar) has no printed bar: `NOT_FILLED_DELAYED_ENTRY` (default). `FIRST_AVAILABLE` reproduces v4 for comparison | `test_delayed_entry_fails_closed_by_default`, `test_weekend_scheduled_entry_slot` |
| Missing event-deadline quote fails closed | With an explicit event deadline (`exit_at`), a missing deadline bar gives `UNRESOLVED_EVENT_QUOTE` (no realised P&L; the post-event mark is exposure only). Generic clock exits keep v4's causal late fill | `test_missing_event_deadline_quote_fails_closed_but_generic_clock_fills_late` |
| Cash-risk and notional enforcement independent of signals | `AccountGuard` (portfolio layer, constants $12.50 and $1,000) rejects positions whose stop risk exceeds the budget or whose notional would breach the cap; notional is released on exit | `test_guard_rejects_risk_budget_and_notional_independent_of_strategy`, `test_guard_releases_notional_after_exit` |
| Simulated reporting vs funded enforcement | `simulated_risk_report()` is labelled "SIMULATED_RISK_REPORT (not funded-account rule enforcement)". FundedNext rules are never enforced by the engine | `test_simulated_risk_report_is_labelled_reporting_only` |

Test suite: **46 passed** (v1 5, v2 13, v3 5, v4 12, v5/batch-3 3, v6 8).

## Task 1: rerun of all 12 frozen primaries
Full tables: `outputs/v6/V6_METRICS_BY_STRATEGY.csv` (v4 as published plus five v6 variants per strategy),
`outputs/v6/V6_CHANGED_TRADES.csv` (every trade whose status or value changed v4 to v6) and
`outputs/v6/V6_GUARD_REJECTIONS.csv` (every guard rejection).

| ID | v4 total $ | **v6 realised $ (closed only)** | Closed trades | Open at data end (unrealised $) | Win % v4 to v6 | PF v4 to v6 | v6 2023 / 2024 $ |
|---|---|---|---|---|---|---|---|
| S001 | -265.82 | **-282.14** | 359 (v4 scored 363) | 4 (+16.32) | 45.17 to 44.56 | 0.827 to 0.816 | -145.26 / -136.88 |
| S008 | +60.07 | **+53.08** | 121 (v4 122) | 1 (+6.99) | 54.09 to 53.71 | 1.154 to 1.136 | +70.78 / **-17.70** |
| S002, S003, S005, S006, S007, S009, S010, S011, S012, S013 | unchanged | unchanged | unchanged | 0 | unchanged | unchanged | unchanged |

- Exactly **5 trades changed**; they match the referee's list and amounts.
- **No** delayed entries and **no** missing event-deadline quotes occur in any frozen file, so the fail-closed
  policies change nothing else. (The 2024-03-20 S011 missing candle is mid-window, not at entry or deadline.)
- **Decisions:** unchanged. S008's 2024 validation result worsens from -$10.71 to -$17.70 (still REJECT_VAL). S001
  remains REJECT_DEV.

### Additional v6 views (published for completeness; none changes a decision)
- **Swap on (0.5 pip/night, both sides):** the multi-day strategies fall. S001 goes to -$381.94, S007 to -$77.35,
  **S008 to +$17.53** with 2024 at -$34.85. Intraday strategies are essentially unchanged.
- **AccountGuard enforced ($12.50 risk, $1,000 aggregate notional):** 6,772 positions are rejected across the 12
  strategies.
  - Most rejections are EURUSD/GBPUSD positions that alone exceed $1,000 at 0.01 lot.
  - S001 and S008 also lose wide ATR stops to the risk budget (232 and 109 rejections).
  - S011 under the guard keeps 16 trades (+$24.05). This is an **artefact of the order in which simultaneous signals
    are processed** (alphabetical: AUDUSD is admitted first, then the cap blocks the rest). It is not a strategy and
    **must not be read as a compliant S011 variant**.
  - S008 keeps 11 trades (+$27.10, all in 2024), likewise not a strategy.
- **Entry policy FIRST_AVAILABLE** gives results identical to FAIL_CLOSED for every frozen file (no delayed entries).

## Task 2: S011 (RESEARCH ONLY, preserved)
`outputs/v6/S011_EXIT_SENSITIVITY_EXPLORATORY.csv` (ledger rows tagged `EXPLORATORY_NO_SELECTION`):

| Exit (ET) | BASE $ | 2023 / 2024 | Day-t | p (unadjusted) | STRESS $ | Status |
|---|---|---|---|---|---|---|
| **14:00 (frozen)** | **122.60** | 49.50 / 73.10 | **2.11** | **0.052** | 114.79 | frozen rule |
| 13:45 | 131.06 | 55.14 / 75.92 | 2.26 | 0.039 | 123.25 | exploratory only |
| 13:30 | 125.40 | 53.70 / 71.70 | 2.12 | 0.051 | 117.59 | exploratory only |
| 13:00 | 134.66 | 60.83 / 73.83 | 2.20 | 0.044 | 126.85 | exploratory only |

The four exits give similar results, consistent with the paper's finding that most of the effect accrues before the
statement. **No exit is selected.** Choosing 13:45 because its unadjusted p is lowest would be exactly the
after-the-fact selection the project forbids. With 4 more comparisons, the multiple-testing threshold rises further,
and every value is far from it. An exit at or before 13:55 would also sit outside FundedNext's ±5-minute news window,
but that changes nothing: S011 stays **RESEARCH ONLY** (notional breach, insufficient evidence). The 2025-2026 holdout
was not opened.

## Task 3: liquidity-shock research (already completed as batch 3)
This exact hypothesis was **registered, hashed and tested in batch 3** before this review arrived:
- `BATCH3_FROZEN_REGISTER.md` was sealed at 2026-11-20T11:23:04Z, before the first return was computed (11:23:08Z).
  The OHLC indicator is called a **liquidity proxy** throughout, with the explicit finding that Corwin-Schultz
  cannot measure a spread on bid-only data.
- Matched controls (volatility, recent return, Friday), volatility-clustering and large-move benchmarks, a USD-neutral
  residual, a lag placebo, month-block inference, power (10 events vs a required 20), swaps (0.5/1.0/2.0 pip per
  night), costs and the $5,000 / $1,000 / $12.50 constraints were all covered.
- **Result: REJECTED.** All 5 gates failed (AUDUSD continued rather than reversed: -13.6 pips gross; increment vs
  controls -8.5 pips, CI -37 to +26). No strategy was implemented.

**Why it is not re-registered now:** the event returns have been seen. A fresh "blind" registration of the same
hypothesis would be false. The honest course is to keep the batch-3 registration and verdict.

**v6 consistency check** (`outputs/v6/S017_V6_ACCOUNTING_CHECK.txt`): all 10 S017 event positions are `CLOSED`
under v6, with values identical to the batch-3 v5 record (-$17.94 total). No open-at-end, delayed-entry or event-quote
case. The verdict is unaffected.

## Not changed
Frozen signal files, strategy modules, engines v1-v5, all batch JSONs, earlier reports and dashboards, S011 status,
risk limits. The ledger and research log are appended to only.
