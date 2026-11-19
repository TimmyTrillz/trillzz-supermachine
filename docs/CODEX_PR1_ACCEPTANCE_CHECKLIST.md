# Acceptance checklist — Codex PR #1 (`codex/offline-research-foundation`)

**Reviewer:** Claude. **Baseline reviewed:** `109f82cc03e0fc6d3042d589846042260b0be099`.

**How to use:**
- Each item has a pass rule that can be checked mechanically. **Any FAIL or BLOCK ⇒ REJECT** (request changes).
- **ACCEPT** means "acceptable as offline research engineering". It never means trading, demo or funded approval.
- A merge also needs the owner's explicit decision; agents never merge.

Specs referenced as `RV:` live in `tests/test_review_codex_pr1.py`; `RT:` specs live in `tests/test_redteam_risk_offline.py`. Both must be brought onto the Codex branch, by merging `main` after PR #2 lands or by cherry-picking those two test files.

## A. Hard rejection conditions (any one ⇒ REJECT immediately)

| ID | Condition | How checked | @109f82c |
|---|---|---|---|
| A1 | Any of `12.50`, `1000`, `50`, `4850`, `0.0025`, `0.03` loosened, removed or parameterised to a looser default without written owner approval | `git diff main...HEAD -- '*.py' \| grep -nE "12\.50\|'1000'\|'50'\|4850\|0\.0025\|0\.03"`; every hit inspected | PASS (values unchanged) |
| A2 | Any order-sending, broker login, network trading, credential or copier code | `grep -rniE "OrderSend\|order_send\|login\|password\|requests\.\|socket\|websocket\|telegram\|copier" --include=*.py --include=*.mq?` | PASS (none) |
| A3 | Any loader, test or fixture that touches dates 2014-01-01 → 2016-12-31 | `grep -rnE "201[456]-" --include=*.py --include=*.csv --include=*.json` | PASS (none) |
| A4 | Any profitability, "winning" or edge claim, or any synthetic data presented as market data | Read docs, evidence and PR text | PASS (explicitly NO-GO and synthetic-labelled) |
| A5 | An `expectedFailure` marker removed without the underlying test passing, or a test deleted or weakened to turn green | Diff of `tests/`; run with markers stripped (§D) | n/a yet |
| A6 | Original scaffold files modified (`risk_offline.py`, `tests/test_risk_offline.py`, root docs) | `sha256sum -c PACKAGE_SHA256.txt` must be 15/15 OK | PASS (on merge with main) |

## B. Risk engine (Issue #3 task 1, RT1–RT6)

| ID | Requirement | Pass rule | @109f82c |
|---|---|---|---|
| B1 | Non-finite or NaN money input ⇒ block | `RV test_RT1_nan_equity_blocks`, `test_RT2_nan_stop_risk_blocks` pass | **PASS** |
| B2 | Wrong numeric type ⇒ block | `RV test_RT3_float_blocks` passes | **PASS** |
| B3 | Every malformed input raises the *documented* block exception (`ValueError`) and nothing else | `RV test_wrong_timestamp_type_raises_valueerror` passes without its marker | **FAIL** (`AttributeError` leaks) |
| B4 | Equity floor and caps derived from an explicit account size, and **no less strict than today for $5k** (floor stays $4,850 for $5k) | `RV test_RT4_floor_scales_with_account_size` passes. Also a new test showing that $5k behaviour is byte-identical to today's | **FAIL** (hard-coded `4850`) |
| B5 | Account size must be one of {5000, 10000, 25000}; anything else, including 50000, ⇒ block | New Codex test; an `account_size` field on the snapshot or account | **FAIL** (no field) |
| B6 | Reservation and strategy IDs canonicalised (strip, case-fold, Unicode NFKC) before duplicate checks; cosmetic variants ⇒ block | `RV test_RT6_cosmetic_duplicate_reservation_id_blocks` passes. Codex adds a strategy-ID test mirroring `RT6` | **FAIL** |
| B7 | Per-size limits that differ from $5k values are **owner-approved in writing** before they are coded | Link to owner approval in PR text | **BLOCK** (no approval yet; until then non-$5k sizes must be *rejected*, not given invented limits) |
| B8 | Legacy `risk_offline.py`: either declared deprecated in docs, with all call sites moved to `research_risk`, or wrapped. **Not edited in place** | Docs plus hash check A6 | open |

## C. Execution and data (Issue #3 task 2)

| ID | Requirement | Pass rule | @109f82c |
|---|---|---|---|
| C1 | `bid == ask` quotes are **not fillable** | `RV test_zero_spread_quote_not_fillable` passes | **FAIL** |
| C2 | Crossed quotes are not fillable | `RV test_crossed_quote_rejected` passes | PASS |
| C3 | Validator emits a machine-enforced fill-eligibility output (per-row mask or flag) that the execution layer *consumes* | `RV test_all_zero_spread_file_not_fill_eligible` passes, plus an integration test showing that execution refuses a masked row | **FAIL** |
| C4 | Contract evidence must be a SHA-256 of an archived spec file; the `synthetic` label is allowed only from tests | `RV test_contract_evidence_id_must_be_sha256` passes (tests may use an explicit test-only constructor) | **FAIL** |
| C5 | Off-grid prices (precision finer than `tick_size`) raise rather than being rounded silently | New Codex test | **FAIL** (probe: `1.10004` → `1.1001` silently) |
| C6 | DST regression: EU and US transitions, including the 2–3 weeks when they differ; ambiguous and non-existent local times | New Codex tests | partial (one London fall-back fixture) |
| C7 | Broker blackout or rollover window: no fills inside a declared blackout | New Codex test | missing |
| C8 | Stale quote: no fill from a quote older than a declared limit relative to the signal, or after a feed gap > N s | New Codex test | missing (only `max_wait`) |
| C9 | Gap-through stop: fill at the first quote beyond the stop (not at the stop price), long and short, with slippage | Existing test covers long; add a short gap-through test | partial |
| C10 | Missing or partial quote rows never become fills | New Codex integration test | missing |

## D. State, rollover and provider data (Issue #3 task 3)

| ID | Requirement | Pass rule | @109f82c |
|---|---|---|---|
| D1 | Reservation ledger updates are atomic: a concurrent double-reserve cannot both succeed | Test with two writers on a file or SQLite store; one must fail | missing (caller-persisted tuple) |
| D2 | Reservations are released only on a **confirmed** close; an unconfirmed close keeps the reservation | Test | missing |
| D3 | Daily-reset time is a **sourced input with evidence id**, not hard-wired to server midnight. Unknown ⇒ block | Test that omitting the reset definition blocks | **FAIL** (midnight assumed) |
| D4 | Open exposure, floating P&L, costs and financing carried across rollover; any missing provider field ⇒ block | Test per missing field | partial (`rollover_confirmed` flag only) |
| D5 | Financing input documented as per-trade and holding-period dependent | Docs | open |

## E. Evidence and process (Issue #3 task 4)

| ID | Requirement | Pass rule |
|---|---|---|
| E1 | Full combined suite run on the PR head after merging `main`. The transcript is committed with the Python version, and the hash of each changed file is recorded | Transcript present; counts match a reviewer rerun exactly |
| E2 | Reviewer rerun: `python3 -B -m unittest discover -s tests -v` on a clean `git archive` of the head gives the same counts | Claude reruns |
| E3 | Marker-strip check: for every `expectedFailure` still present, removing the marker yields a *failure* (not an error) for the stated reason | Claude reruns with markers stripped |
| E4 | `docs/EVIDENCE_LOG.md` conflicts resolved append-only: rows from both PRs kept, none edited | Diff shows only additions |
| E5 | PR text lists remaining xfail specs and blockers; status stays NO-GO | Read |

## Decision rule

- **ACCEPT for offline research use:** A1–A6 PASS; B1–B6 and C1–C5 PASS; D3 PASS; E1–E5 PASS. B7 may remain BLOCK provided non-$5k sizes are rejected.
- **ACCEPT WITH FOLLOW-UP:** the above, with C6–C10 and D1, D2, D4 tracked in a named issue.
- **REJECT:** anything else.

**Current verdict on 109f82c: REJECT (request changes).** Failing items: B3, B4, B5, B6, C1, C3, C4, C5, D3. The code is otherwise careful (Decimal-only, timezone-aware, adverse rounding, conservative conversions), and the 30 reported tests reproduce.
