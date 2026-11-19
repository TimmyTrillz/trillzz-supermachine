# Independent audit — durable D1 risk architecture @ `40d31842a0ca3dc45f21d23013d294de413a2a77`

**Auditor:** Claude (independent). **Date:** 2026-11-19.
**Audit branch:** `claude/audit-durable-d1-40d3184`.
- Commit `6615d0d` adds failing tests only.
- The next commit adds the store fixes and this report.

**Codex branch `codex/durable-d1-research` was not modified.** No raw market data was available or used, no reserved period was opened, no strategy parameter was changed, and nothing was traded or merged.

**Overall:** the store is atomic and crash-safe for the happy path, but **7 store-integrity defects (D-1 to D-7) were found, all reproduced by failing tests and all fixed on the audit branch**. One **unresolved** calendar-lookahead property exists in the strategy. The month-end results **reconcile exactly with the committed ledgers but could not be regenerated from raw bars**. The month-end strategy remains **rejected**; nothing here suggests profitability.

## 0. What was executed vs only inspected

| Activity | Status |
|---|---|
| Codex suite on clean `git archive 40d3184` (Python 3.13.18) | **EXECUTED**: 96 run, 93 pass, **3 SKIPPED** (private EV D1 archive and original tick ZIP absent: `test_original_frozen_screen`, `test_generated_signals_are_blocked_after_realized_overrun`, `test_private_original_reproduces_source_counts`). Those three were **not** executed. |
| `sha256sum -c evidence/d1-protected-sha256.txt` | **EXECUTED**: 9/9 OK |
| Claude audit tests `tests/test_audit_durable_d1.py` (15 tests) on unmodified 40d3184 | **EXECUTED**: 7 pass, **7 fail + 1 error** (7 defect tests plus the calendar test) → `audit/tests_on_40d3184.txt` |
| Same 15 tests + full suite after the audit-branch fixes | **EXECUTED**: 111 run, OK (3 skipped as above, 1 expected failure = unresolved calendar property) → `audit/full_suite_after_fix.txt` |
| Independent ledger reduction of `evidence/d1-protected-results.json` (12 month-end scenarios + shock-fade) | **EXECUTED**: `audit/reconcile_d1_ledgers.py` → `audit/ledger_reconciliation.txt` |
| Regeneration of the 34-trade / 8-trade results from the raw EV archive | **NOT EXECUTED**: archive (SHA-256 `7c0629e0…`) is not in the repository or this container |
| Replay equivalence before/after fixes | **EXECUTED, weak**: identical output hash on synthetic flat bars (only 1 synthetic trade; it shows the fixes don't alter accounting, nothing more) |
| Execution modelling, sizing formula, SQLite durability settings | **INSPECTED** (source read), with ledger cross-checks where stated |

## 1. Atomic SQLite persistence

| Requirement | Verdict | Evidence |
|---|---|---|
| Admission and settlement for one simulated trade committed together | **PASS** | Inspected: one `mutation()` = one `BEGIN IMMEDIATE` transaction. Executed: an exception after admit+settle rolls back everything (`test_exception_inside_mutation_rolls_back_admission_and_loss`). |
| Equity, daily losses, day label, pending reservation and halt persisted together | **PASS** | Executed: Codex `test_abrupt_process_restart_retains_pending_and_then_halt`; Claude `test_committed_halt_survives_restart_and_blocks` |
| Stored state validated on load | **FAIL → fixed** | D-1, D-2, D-3, D-7 below |
| Exactly one authoritative state row | **FAIL → fixed** | D-4 |
| Loss-state change supersedes earlier account observations | **FAIL → fixed** | D-6: `mutation()` never bumped `account.revision`, so a `ReservationStore` observation captured *before* a loss remained "current" |
| Durability settings | **INSPECTED**: `synchronous=FULL`, default rollback journal, local single file | **UNRESOLVED (deployment-dependent):** safe only on a local filesystem with working POSIX locks; no network share, no cross-host use |

## 2. Crashes, restarts, workers, rollback, corruption, daily reset

| Scenario | Verdict | Evidence |
|---|---|---|
| SIGKILL inside an open transaction | **PASS (executed)** | Child killed with signal 9 after admit+settle, before commit; the store reopens at the prior state |
| Restart with an unresolved pending position | **PASS (executed)** | New admission blocked until settlement |
| 8 competing workers admitting at once | **PASS (executed)** | Exactly 1 admitted, 7 blocked. A lock held longer than SQLite's 5 s default yields `OperationalError` (inspected): this fails closed, but it isn't a clean `ValueError` |
| Transaction rollback | **PASS (executed)** | see §1 |
| Corrupted stored state | **FAIL → fixed** | D-1, D-2, D-3, D-4, D-7 |
| Backward provider day | **PASS (executed)** | `out of order` raised |
| Daily reset semantics | **PASS for the label logic; UNRESOLVED broker semantics** | The reset is by UTC provider date label, including **Sunday stub sessions**, which therefore start a new "day". The FundedNext/broker reset clock is unverified |
| Equity exactly $4,850 after a settlement | **NIT (probe executed, not fixed)** | In memory: no `equity_floor_breached` flag (`<` test), not halted. After reload: halted (`<=` test). Admission is blocked in both states (budget = 0), so there is no exposure impact. Codex or the owner should pick one rule |

## 3. No exposure after a reserve overrun; losses never erased or double-counted

| Requirement | Verdict | Evidence |
|---|---|---|
| `LossAccount` latches a halt on overrun and blocks later admission | **PASS (executed)** | Codex tests; Claude restart test; ledger: no trade after the first breach in any scenario (§5) |
| **No exposure via the inherited `ReservationStore.apply` after a research halt** | **FAIL → fixed** | D-5. `DurableLossStore` inherits `apply()`, which never read `research_loss`. My test admitted a new reservation after a halted overrun |
| Double settlement | **PASS (executed)** | Second `settle` raises; loss counted once |
| Profits don't offset same-day gross losses | **PASS (executed)** | |
| Halt cannot be erased by corrupt or duplicate state | **FAIL → fixed** | D-4 |
| Daily cap cannot be widened by stored negative losses | **FAIL → fixed** | D-1 |
| Tamper evidence: someone with write access setting `halted:false` | **UNRESOLVED** | There is no hash chain or append-only journal. Validation stops *impossible* values, not a *plausible* edit. Required before any broker-adjacent use |
| Floating P/L, multi-session positions, broker reconciliation | **UNRESOLVED (broker-dependent)** | Same-bar D1 settlement only; already acknowledged by Codex and ChatGPT |

### Defects (each reproduced by a failing test at 6615d0d)

| ID | Test | Observed on 40d3184 | Fix on audit branch |
|---|---|---|---|
| D-1 | `test_defect_negative_stored_daily_losses_must_not_widen_daily_cap` | stored `losses:"-1000"` → six $12 losses ($72) admitted the same day, no halt | `decode` rejects negative, non-finite or non-string amounts |
| D-2 | `test_defect_non_finite_equity_is_rejected_on_load` (Infinity) | `equity:"Infinity"` loads and admits a trade | as above |
| D-3 | same test (NaN) | `decimal.InvalidOperation` escapes instead of the documented `ValueError` | as above |
| D-4 | `test_defect_duplicate_state_rows_cannot_erase_a_halt` | two rows (fresh + halted): the fresh one is read and admits, then `UPDATE` overwrites **both** rows unhalted, **erasing the halt** | `mutation`/`_before_apply` require exactly one row |
| D-5 | `test_defect_reservation_api_must_not_admit_exposure_after_research_halt` | `apply(..., proposal=...)` returned a new revision after a halt | `ReservationStore._before_apply` hook runs inside `apply`'s transaction; `DurableLossStore` blocks on a halt or pending position |
| D-6 | `test_defect_loss_settlement_supersedes_earlier_observations` | revision unchanged by loss mutations | `mutation` increments `account.revision` in the same transaction |
| D-7 | `test_defect_non_boolean_or_missing_fields_are_rejected` | unknown keys and non-boolean `halted` accepted | exact key set; `halted` must be a JSON boolean; pending day must equal the account day |

## 4. Month-end strategy

| Aspect | Verdict | Evidence |
|---|---|---|
| Price causality (direction and stop from closed bars only) | **PASS** | Executed: changing the entry bar's prices leaves the decision set unchanged (`test_direction_uses_only_closed_prices`, synthetic). Inspected: `direction_for` receives history through the signal bar plus only the entry *date* |
| Fade sign and prior-month reference | **PASS (inspected)** | `int(close < prior) - int(close > prior)`; January handled; matches the preregistration |
| **Calendar causality** | **FAIL — UNRESOLVED** | `ends` is computed from the *next bar's date label* across the full file. `test_entry_decision_must_not_depend_on_later_bar_dates` (synthetic): 28 Feb 2018 is traded with the full series but not when the series is cut at that bar. This is a lookahead on dates, not prices, and needs an independently sourced, pre-supplied session calendar. Left as a documented expected failure; I did not change strategy code |
| **Sunday stub sessions** | **FAIL vs the stated rationale (ledger, executed)** | **4 of 34** entries are Sunday-dated stubs: 2018-09-30, 2019-03-31, 2019-06-30, 2020-05-31. In each, the signal is the Friday close (the real last business day) and the trade happens *after* month-end. That literally satisfies "final source session" but contradicts the month-end rebalancing mechanism. Effect on totals: Sunday trades −$1.46; the other 30 trades −$18.34. **The rejection holds either way.** Sunday stubs also enter the 20-bar ATR (inspected; size of the effect not measurable without data) |
| Position sizing | **PASS (ledger + inspected)** | Every trade is 1,000 AUD under the $1,000 cap; 9 of 34 are 2,000 AUD under $1,500; $2,000 equals $1,500 because the reserve binds. $0.10/pip per 1,000 AUD is correct for a USD-quoted pair in a USD account. **UNRESOLVED:** the broker screenshot shows GBP margin display, so account-currency conversion is unverified |
| Execution model | **INSPECTED; UNRESOLVED (broker)** | Entry at the open's ask (long) or bid (short); stop tested on the correct-side extreme; exit at the same-bar close, or trigger/extreme on a stop; costs additive and unsourced. **New gap:** a 00:00–24:00 UTC D1 bar spans the usual broker rollover (≈21:00–22:00 UTC), so these "same-session" trades are held over rollover and would usually incur swap (triple on Wednesdays). Financing is not modelled. Intrabar ordering of stop versus close is unknowable from D1 data |

## 5. Reproduction of the reported results (from committed evidence only)

Output: `audit/ledger_reconciliation.txt`.
- I recomputed every scenario's net, closed drawdown, profit factor and equity path from the trade rows. All of them **agree exactly** with the stored metrics.
- In every scenario, each signal precedes its entry, both fall in the same month, and the units are consistent with the cap.

| Scenario | Trades | Net USD | Closed DD | End equity | Halt | Blocked |
|---|---:|---:|---:|---:|---|---|
| $1,000 / 2 pip / threshold ("ordinary") | **34** | **−19.7975** | 34.3575 | 4,980.2025 | none | 1 (`risk_budget`, 2020-03-31) |
| $1,000 / 2 pip / adverse | **8** | **−10.21** | 13.94 | 4,989.79 | 2018-08-31 `reserved_loss_exceeded` | **27** `halted`; 0 trades after the breach |
| $1,500 / 2 / threshold | 34 | −27.15925 | 41.71925 | 4,972.84075 | none | 1 |
| $2,000 / 2 / threshold | identical to $1,500 | | | | | |
| shock-fade / 2 / adverse | 2 | −9.70 | 9.70 | 4,990.30 | 2018-03-16 | 37 `halted` |

- The adverse and threshold runs take the same 8 sessions. P/L differs only on the two stop days (2018-04-30, 2018-08-31).
- Threshold 2018–19: −$23.8605. 2020 (10 trades): +$4.063.
- **Limitation:** this confirms that the committed ledger is internally consistent and matches the reported figures. It does **not** confirm that the ledger is what the code produces from the archive, because that run was not possible here.

## 6. Verdict

- **Durable store @40d3184: FAIL (7 integrity defects, D-1 to D-7).**
- **Store with audit-branch fixes: PASS for offline research use.** The broker-dependent items listed as UNRESOLVED above remain open.
- **Month-end strategy: REJECTED** (unchanged). There is one unresolved calendar-causality property and one rationale inconsistency (Sunday stubs). The strategy should not be retuned.
- **Reported 34-trade and 8-trade results: CONSISTENT with committed evidence; NOT independently regenerated.**

Owner, Codex or broker actions needed:
1. Codex reviews and adopts the audit-branch fixes, or reimplements them, on its own branch.
2. Supply an independent session calendar, plus the broker reset time and rollover/swap terms.
3. Add tamper evidence (an append-only, hash-chained loss journal) before any broker-adjacent use.
4. Provide the EV archive to a second runner if regenerating the ledgers matters.
