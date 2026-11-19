# Claude research audit v2 — 2026-11-19 (supersedes the conclusions of v1 where stated)

**Scope:** respond to GitHub Issue #3 and to the independent reviews on PR #1 (Codex) and PR #2 (Claude); audit Codex's code against the red-team cases; correct the unsupported statistics in v1.
**Overall status:** `STATUS=NO-GO`. No market data, broker specification, strategy source or trade ledger exists in the repository. Every historical performance figure remains **REPORTED, NOT RE-RUN**.

Labels:
- **OBSERVED** — I ran it this session; output is under `evidence/`.
- **REPORTED** — a claim in `PROJECT_STATE.md`, files absent.
- **ILLUSTRATIVE** — a what-if calculation on assumed inputs; it is not a finding.
- **INFERRED** — judgement, stated with what would falsify it.

## 1. What changed since v1 (OBSERVED)

| Item | Observation |
|---|---|
| `main` | `0a5c212` restores `.gitignore`. Its SHA-256 is `80a6de12cea3a269fc5805a151e029217df8ebca68ef4f8dbd64deaa726a8b27`, which **matches** `PACKAGE_SHA256.txt`. The manifest is now 15/15. Merged into the Claude branch. |
| Codex PR #1 | Head `109f82c` (branch `codex/offline-research-foundation`). Adds `execution_offline.py`, `research_risk.py`, `tick_validation.py`, `tests/test_research.py`, docs and evidence. Leaves `risk_offline.py` unmodified. |
| Codex's claimed 30/30 | **Reproduced.** I ran `git archive` of `109f82c` and `python3 -B -m unittest discover -s tests` → `Ran 30 tests … OK`. Python here is 3.13.18; Codex used 3.12.14. All 8 hashes in Codex's `evidence/sprint-sha256.txt` verify OK. |
| Combined suite (Codex + `main` + Claude, scratch merge only, **not pushed**) | `Ran 59 tests … OK (expected failures=12)`. Only one merge conflict: `docs/EVIDENCE_LOG.md`, where both agents appended rows. It resolves by keeping both sets of rows. |
| Independent confirmation | The owner's comment on Issue #3 reproduces RT6 (trailing-space strategy ID passes) and RT2 (NaN quote age raises `InvalidOperation`) from the untouched starter ZIP. |
| Market data, broker specs, R21 artefacts | **Still absent.** G0 = FAIL. |

## 2. Corrections to v1 (Issue #3 items and PR #2 review)

| # | v1 statement | Problem | Corrected position |
|---|---|---|---|
| C1 | "≥26 research iterations; E[max t] among 26 null strategies = 1.98; R21's plausible t is below what luck would produce" (v1 §3, §4.1) | The R-numbering does not establish how many **independent** hypotheses were tested. Correlation between trials, power and protocol are unknown. | **Withdrawn as a finding.** The max-of-N figures are now labelled ILLUSTRATIVE in `research/reported_claims_arithmetic.py`. The real trial count, covariance and protocol must come from recovered logs (backlog B4) before any deflation is applied. |
| C2 | Per-trade SD table with "t ≈ 1.4–1.7, which matches the negative bootstrap bound" (v1 §3) | The R21 per-trade P&L distribution is unavailable, so no t-statistic can be computed. | **Withdrawn as inference.** The table is kept only as a labelled hypothetical. The only statistical fact on record is the **REPORTED** negative clustered-bootstrap lower bound, which is itself unverified. |
| C3 | Sealed final test 2024-07-01 → 2026-06-30 (v1 §6) | Those years may already have been examined in this project (R01 multi-FX archives, R23–R26, QS02 and the Oct-2026 AUDUSD replay are all recent work). | **Revised:** see §4. No historical window is called "unseen" until its viewing history is established. The only period certain to be unseen is **forward data collected after the strategy spec hash is committed.** |
| C4 | "Under current caps the challenge targets are not reachable in a reasonable time by any credible strategy" (v1 §4.5) | This needs a defined horizon and a measured edge. Neither exists. | **Withdrawn.** It is replaced by `research/target_attainability.py`, which maps *assumed* edge, dispersion and room to the loss floor onto a pass probability and expected trade count (§5). What remains true is arithmetic only: at the minimum lot and the $1,000 notional cap, per-trade dollar P&L is small, so reaching the target needs many trades. "Reasonable" depends on trade frequency, which is unmeasured. |
| C5 | GOLD02 "Wilson CI [43.6%, 74.4%] … compatible with a coin flip … anecdote" (v1 §2) | A win-rate interval says nothing about expectancy without the payoff distribution. | **Corrected:** the interval neither confirms nor refutes positive expectancy. GOLD02 stays rejected for *this account design* on two other grounds: it is not executable under the internal $1,000 notional cap at minimum lot (gold notional ≈ gold price > $1,000), and its source trades are absent (G0). |
| C6 | "Cost multiple that zeroes P&L = 5.30×" (R21) | This assumes the "doubled costs" run scaled every cost item linearly. | Kept, **labelled as resting on that assumption**. It is unverifiable without the R21 cost configuration. |

Unchanged and still valid: the data inventory; the R21 conflict-resolution protocol by hash chain; the R21 NO-GO, which rests on *reported* failed G3 and G5 gates and not on my statistics; the R26 tick-value hypotheses (falsifiable from the snapshot); and the minimum-lot feasibility arithmetic, which assumes a 100,000-unit contract and 0.01 minimum lot and must be verified.

v1 (`docs/CLAUDE_RESEARCH_REVIEW.md`) is kept for the record, with a banner pointing here.

## 3. Codex PR #1 against the red-team cases (OBSERVED)

Codex added a new reservation engine (`research_risk.reserve`) rather than patching `risk_offline.py`. I ported each red-team case to the new engine as an executable spec in `tests/test_review_codex_pr1.py`. The specs skip where Codex's modules are absent and run where they are present. I removed every `expectedFailure` marker once to confirm each case fails for the stated reason and not for an unrelated error.

| Case | Legacy `risk_offline.py` | Codex `research_risk` / `execution_offline` @109f82c | Evidence |
|---|---|---|---|
| RT1 NaN money input | crashes (`InvalidOperation`) | **Fixed by design**: `require_numbers` checks type and finiteness before any comparison and raises `ValueError` (the documented block) | `test_RT1_nan_equity_blocks` ok |
| RT2 NaN risk or quote age | crashes | **Fixed** for reservation sizes. `reserve` has no quote-age input; its snapshot age is computed from timestamps | `test_RT2_nan_stop_risk_blocks` ok |
| RT3 float instead of Decimal | crashes (`AttributeError`) | **Fixed** for numerics. **New gap:** a non-datetime timestamp still raises `AttributeError`, not `ValueError` | `test_RT3_float_blocks` ok; `test_wrong_timestamp_type_raises_valueerror` xfail |
| RT4 equity floor tied to the $5k size | passes a $10k account at $9,250 | **Still present**: `D('4850')` is hard-coded and `Snapshot` has no account-size field | `test_RT4_floor_scales_with_account_size` xfail: "ValueError not raised" |
| RT5 only $5k / $10k / $25k sizes | any size from $0.01 to $49,999 | **Not addressed**: no account-size input exists to validate | Needs an API change (checklist A5) |
| RT6 cosmetic ID variant | trailing-space strategy ID passes | **Still present** in a new form: reservation IDs `'one'` and `'one '` both accepted. There is no strategy-ID concept in `reserve` at all | `test_RT6_cosmetic_duplicate_reservation_id_blocks` xfail |
| ChatGPT PR#1 (1): zero spread fills | n/a | **Present**: `Quote(bid == ask)` is accepted and `entry_fill` returns a fill at 1.1000 | `test_zero_spread_quote_not_fillable` xfail |
| ChatGPT PR#1 (2): validator only counts | n/a | **Present**: a file whose only row is zero-spread reports `structurally_valid: true` and has no fill-eligibility mask | `test_all_zero_spread_file_not_fill_eligible` xfail |
| Synthetic spec passes as real | n/a | **Present**: `Contract(..., evidence_id='synthetic')` is accepted. Nothing ties a contract to a hashed spec file | `test_contract_evidence_id_must_be_sha256` xfail |
| Crossed quotes | n/a | **Correct**: rejected at `Quote` construction and counted as structurally invalid by the validator | 2 ok tests |

Further review annotations. These are observed by probe and not yet turned into tests; I'm leaving that to Codex to avoid duplicating its work.
- **Off-grid prices are rounded silently.** A 5-digit quote on a 4-digit-tick contract (`ask=1.10004`, tick `0.0001`) fills at `1.1001` with no error. The rounding is in the adverse direction, but a data/contract mismatch should raise.
- **Daily reset is hard-wired to server midnight.** `reserve` requires the day-open timestamp to fall at 00:00:00 in `server_zone`. The FundedNext reset clock is **unverified**, so this is an assumption that must be sourced, not a default.
- **`financing_per_lot` is a single number** with no holding-period input, and negative values (swap credits) are forbidden. That is conservative, but the caller must compute it per trade, and that needs documenting.
- **The ledger is caller-persisted with no release on close.** Codex already flags this. Stale reservations will accumulate until an atomic store exists (Issue #3 task 3).
- **No floating-P&L input per open position.** Floating loss enters only through `day_open_equity − equity`. That is acceptable if equity is real-time, but it is unverified against the firm's own definition of daily loss.

Merge note: both PRs edit `docs/EVIDENCE_LOG.md` in append-only fashion. Proposed rule: whichever PR merges second resolves by **keeping every row from both sides, in date order, and editing none**. This was tested in the scratch merge and is clean.

## 4. Revised data-period policy (supersedes v1 §6 split)

1. **2014-01-01 → 2016-12-31 stays sealed and quarantined** for every symbol. It is never loaded.
2. **Every other historical period is "provenance-pending".** It may be used for development only after the recovered R01–R26 manifests and logs (B1/B4) record which symbols, timeframes and dates have been examined. A period shown to be previously examined is **development-only** and can never serve as confirmation.
3. **Final confirmation = forward data only.** Quotes must be collected (demo feed, no orders) strictly after the frozen `strategy_spec.json` hash is committed. Its length is set by a power calculation from development variance, not by calendar weeks.
4. The Oct-2026 AUDUSD quotes were already inspected (QS02). They are for **execution and cost calibration only**.
5. Any historical development/validation split must be declared in a committed file **before** its results are seen, together with the viewing-history evidence that justifies it.

The three candidate hypotheses in v1 (H1 intraday home-hours seasonality, H2 time-series momentum, H3 month-end fix flow) are unchanged as *candidates*. Their prior literature is a reason to test them, not evidence for this broker. None has been tested.

## 5. Conditional attainability (ILLUSTRATIVE; replaces C4)

`python3 -I research/target_attainability.py` → `evidence/target_attainability_output.txt`. The model is a drifted random walk between +$400 (target) and the loss floor; it ignores the daily cap and assumes iid trades. Selected rows:

| assumed μ $/trade | assumed σ $/trade | room to floor | P(target first) | E[trades] |
|---|---|---|---|---|
| 0.00 | 10 | $150 (internal $4,850) | 0.273 | 600 |
| 0.25 | 10 | $150 | 0.564 | 640 |
| 1.00 | 10 | $150 | 0.950 | 373 |
| 0.00 | 10 | $400 (firm 8%) | 0.500 | 1,600 |
| 0.25 | 10 | $400 | 0.881 | 1,219 |

Reading:
- With **zero edge** the pass probability is simply room ÷ (target + room).
- With a genuine positive edge, the pass probability can be high, but at the minimum lot the expected path is **hundreds of trades**.
- Whether that is "reasonable" depends on trade frequency and horizon, which are unmeasured.
- No row describes a real strategy. The internal caps are unchanged; changing them is a human decision (backlog B5).

## 6. Division of labour with Codex (no duplicated programming)

| Work | Owner | Claude's contribution |
|---|---|---|
| Fail-closed validation for NaN, types, account-size limits, ID normalisation, supported sizes (Issue #3 T1) | **Codex** | Executable specs: `tests/test_redteam_risk_offline.py` (legacy) and `tests/test_review_codex_pr1.py` (new engine) |
| Zero-spread / crossed-quote fill prohibition plus a fill-eligibility mask (T2) | **Codex** | Specs `test_zero_spread_quote_not_fillable`, `test_all_zero_spread_file_not_fill_eligible` |
| Regression tests for DST, broker blackout, stale quotes, gap-through stops, partial or missing quotes (T2) | **Codex** | Acceptance criteria in the checklist; no code from me |
| Atomic reservations; trade P&L, costs, open exposure, rollover; missing provider data ⇒ block (T3) | **Codex** | Acceptance criteria A9–A12 |
| Combined suite rerun with hashes; independent review PR (T4) | **Codex** | I review against `docs/CODEX_PR1_ACCEPTANCE_CHECKLIST.md` |
| Statistical corrections, data-period policy, R21 evidence chain, hypothesis pre-registration | **Claude** | This document |
| Legacy `risk_offline.py` | **Nobody edits** (it is original source) | Its 6 xfail tests document its defects. Codex should either declare it deprecated in favour of `research_risk` or wrap it. Its RT tests stay as a historical record |

## 7. WHAT DONE / VERIFIED / BLOCKED / NEXT

**DONE**
- Read Issue #3, PR #1, PR #2 and their review comments.
- Reproduced Codex's 30/30 tests and verified its 8 sprint hashes.
- Built a scratch combined merge (59 tests, 12 xfail, never pushed).
- Ported RT1–RT6 and the ChatGPT findings to Codex's engine as 12 executable specs.
- Corrected C1–C6, relabelled the arithmetic script's output, and added the conditional attainability calculator.
- Wrote the acceptance checklist and merged `main` (`.gitignore`) into the Claude branch.

**VERIFIED**
- On the Claude branch: 49 tests run, OK, with 12 skipped (the Codex specs skip without its modules) and 6 expected failures.
- On the combined scratch merge: 59 tests OK, 12 expected failures. Each expected failure was confirmed to fail for its stated reason.
- The manifest is 15/15.

**BLOCKED**
- All profitability, R21, R26 and hypothesis work: no original data or broker specs (G0/G2).
- The daily-reset definition and the account platform (MT4/MT5) are unverified.

**NEXT**
- **Codex:** fix the checklist items in PR #1 and flip the xfail specs.
- **Owner:** provide one development-period bid/ask export plus its broker symbol specification (Issue #3 data gate); decide B5.
- **Claude:** review Codex's next push against the checklist; run the R26 check and the H1 cheap kill test as soon as data and specs arrive.
