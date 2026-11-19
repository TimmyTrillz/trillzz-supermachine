> **SUPERSEDED IN PART — read `docs/CLAUDE_RESEARCH_AUDIT_V2.md` first.** Following Issue #3 and the PR #2 review, these v1 statements are **withdrawn or corrected** (details in v2 §2):
> - C1: the max-of-N "luck" comparison. R-numbering does not establish the number of independent trials.
> - C2: the R21 t-statistic inference. There is no per-trade distribution, so it cannot be computed.
> - C3: the 2024-07 → 2026-06 sealed test. Those years may already have been examined; final confirmation is forward data only.
> - C4: "targets not reachable in a reasonable time". This depends on horizon and measured edge; see `research/target_attainability.py`.
> - C5: the GOLD02 win-rate interval. It does not bear on expectancy; GOLD02 stays rejected on G0/G5 grounds.
>
> The original text is kept unchanged below for the audit trail.

# Claude independent research review — 2026-11-19

**Author role:** independent research director / red-team critic (Claude Code, branch `claude/confident-goodall-lmch4u`).
**Baseline audited:** `main` @ `3b0855b40b7ef308dceffe094696de1094c9017e` ("Add files via upload", 2026-11-19 15:47:49 UTC).
**Overall status: `STATUS=NO-GO`.** No strategy, dataset or result in this repository supports trading in any form.

Evidence labels used throughout:
- **OBSERVED** — I ran a command in this session and saw the output (files under `evidence/`).
- **REPORTED** — a claim in `PROJECT_STATE.md` whose underlying files are not in the repository. Not verified.
- **DERIVED** — arithmetic on REPORTED numbers (`research/reported_claims_arithmetic.py`). Inherits the inputs' unverified status.
- **INFERRED** — my reasoning or judgement. It may be wrong, and each item says what would falsify it.

---

## 1. Data audit: what is actually available (OBSERVED)

Command: `python3 -I research/evidence_inventory.py <clean git-archive of main@3b0855b> --json evidence/inventory_main_3b0855b_20261119.json`

| Item | Status |
|---|---|
| Files in repository at baseline | 15 files, 38,998 bytes: documentation, prompts, a toy risk guard and its tests |
| `PACKAGE_SHA256.txt` vs repository | 14/15 listed files **hash-match exactly**. `.gitignore` is **MISSING**: it is listed in the manifest but was never uploaded (GitHub's web uploader commonly drops hidden dot-files) |
| Price data (ticks, bars, quotes) of any kind | **ABSENT** |
| R21 original ZIP / frozen source / full trade ledger | **ABSENT** |
| `TRILLZZ_R21_RECOVERY_GATE_20261118.json` | **ABSENT** |
| AUDUSD Oct-2026 quotes (~3,373,787 rows) | **ABSENT** |
| TRZ_RESEARCH_R01 multi-FX archives | **ABSENT** |
| MT4/MT5 tester logs, journals, `.set`/`.ini` tester configs | **ABSENT** |
| Broker symbol specifications / trade history | **ABSENT** |
| R26 tick-value snapshot; GOLD02 trade list | **ABSENT** |
| Any MQL4/MQL5 source or compiled EA | **ABSENT** |
| Codex branches / PRs on GitHub | **NONE**. Only branch `main` exists and there are 0 pull requests (checked through the GitHub API) |
| Other locations in this cloud container | Searched the filesystem for `*.zip *.csv *.parquet *.hst *.fxt *.mq4 *.mq5 *.ex4 *.ex5 *R21* *AUDUSD* *TRZ_*`: **nothing found** |

The repository exactly matches what README.md says it is: an engineering handoff scaffold. **Gate G0 (artifact chain) = FAIL.** Because no input data exists, every R-series number below is REPORTED, and none was rerun.

The CLAUDE.md task "recover the original evidence *if the workspace actually contains it*" therefore resolves to **not recoverable from this workspace**. I did not reconstruct, synthesize or "recover" any bytes.

## 2. Separating claims from verified results

| Claim (PROJECT_STATE.md) | Evidence level | Independent finding |
|---|---|---|
| EURUSD TradingView V1/V2 lost money | REPORTED | Accepted as negative and kept on the rejection list |
| GOLD02: 35 trades, 60% wins, PF 2.63 (provider economics) | REPORTED | DERIVED: the Wilson 95% CI on the win rate is **[43.6%, 74.4%]**, which is compatible with a coin flip. Implied avg-win/avg-loss = 1.75. With n=35 this is anecdote, not evidence. DERIVED and structural: at 0.01 lot × 100 oz (assumed contract), gold notional equals the gold price, which has been above $1,000 since about 2010, so **0 trades can ever pass the $1,000 notional cap**. This is consistent with the reported 0/35. Status: **REJECT for this account design.** |
| AUDUSD H1 D05: 630 trades, PF 0.83, −$150.07 | REPORTED | DERIVED: −$0.238 per trade; gross wins $732.69 vs gross losses $882.76. **REJECT** |
| R21: 102 trades, +$175.40 base, +$134.60 at 2× costs | REPORTED | See §3 |
| R23: +$33.90 base, +$8.50 at 2× costs | REPORTED | DERIVED: costs are **42.8%** of gross and P&L breaks even at only 2.33× costs. Cost-fragile. **REJECT** |
| R24, R25, NNFX-2025 EURUSD negative | REPORTED | Kept on the rejection list. The logs themselves are missing (see backlog B4) |
| QS02: 28/28 tests pass, diagnostic schedule −$14.70 | REPORTED | Passing tests show the harness works as coded. They say **nothing** about alpha |
| R26 tick value $1.00 vs $0.743389 | REPORTED | See §4.3. Very likely a currency-conversion artefact; this can be tested |
| `risk_offline.py`: 20/20 tests pass | **OBSERVED** (20/20 OK, 0.001 s, Python 3.13.18) | True as stated, but the guard has 6 fail-open/crash defects; see §5 |

## 3. R21: the competing 2026-11-18 recovery reports

| | Report A ("user-context") | Report B (`TRILLZZ_R21_RECOVERY_GATE_20261118.json`) |
|---|---|---|
| Claim | 102/102 trades replayed, 25/25 tests pass | Original ZIP bytes, complete row ledger and frozen source **were unavailable** to that audit |
| File present here? | No | No |
| Evidentiary level | REPORTED, no hash chain | REPORTED, no hash chain |

**Finding (INFERRED, high confidence):** the conflict **cannot be resolved from this workspace**, and I will not choose the more favourable report. A 102/102 replay *with* original bytes and B's "bytes unavailable" can both be true only if they ran in different sessions against different inputs. The only way to settle it is a hash chain:
1. Owner uploads the original R21 ZIP (unmodified) and the Recovery Gate JSON.
2. Record the SHA-256 of each one. If Report A's replay log names an input hash, it must equal the ZIP's SHA-256. If it doesn't, or names none, Report A is downgraded to "unverified replay".
3. Replaying 102/102 only shows **reproducibility of the same trades**. It is not evidence of an edge.

**Decision-relevant point:** *whichever* report is true, R21 stays **NO-GO**. It already fails on reported facts that neither report disputes:
- the reported clustered-bootstrap lower bound is negative (G3 fail);
- the original notional/risk gates fail (G5 fail);
- DERIVED: the mean is **$1.72/trade**. For a naive iid t ≥ 2 the per-trade SD must be ≤ $8.68. With a $12.50 stop cap a typical SD of $10–12.50 gives t ≈ 1.4–1.7, which matches the negative bootstrap bound;
- INFERRED multiple-testing context: the "R26" numbering implies at least ~26 research iterations. The expected *maximum* t-statistic among 26 strategies with **zero** edge is **1.98**. R21's plausible t is below what pure luck would produce for the best of that many tries.

**Sealed 2014–2016 holdout: NOT opened, NOT requested, NOT used.** I also recommend quarantining 2014-01-01 → 2016-12-31 for **every** new hypothesis on every FX symbol (§6). We do not know which symbols or timeframes R21 touched, so any reuse of that period risks contamination.

## 4. Forensic audit items

### 4.1 Repeated hypothesis mining and survivorship of strategies (INFERRED, high confidence)
PROJECT_STATE lists about 10 named attempts out of at least 26 numbered research iterations (R01…R26), plus GOLD02, D05, QS02, NNFX and the EURUSD V1/V2 attempts. R02–R20 and R22 are not described. Reporting only the notable attempts is **survivorship bias over strategies**. Any future candidate must be judged against the full count of hypotheses tried (deflated Sharpe / max-of-N null), and the missing rejection logs must be recovered or recorded as lost (backlog B4).

### 4.2 Timestamp / leakage risks to verify on import (cannot be tested without data)
- The MT4/MT5 server clock is usually EET (GMT+2, or GMT+3 during US DST), and vendor data is usually UTC. Mixing them shifts session filters by 2–3 hours and can make H1 signals look ahead.
- Bar timestamp convention (open time vs close time) and the Sunday-open partial bar.
- "Daily" bar boundary: 17:00 New York vs 00:00 UTC vs server midnight. The firm's daily-loss reset follows the firm's clock, which is unverified.
- **Zero-spread records** in the AUDUSD Oct-2026 replay: a simulator that fills at zero spread overstates profits. Those ticks must be flagged and excluded from fills, never treated as real liquidity.
- Spread spikes at rollover (≈ 21:00–23:00 UTC) must be filled at the actual quote, not at the median.

### 4.3 Tick-value discrepancy, R26 (DERIVED; falsifiable)
1 / 0.743389 = **1.34519**. A theoretical $1.00 per tick per lot only holds for an xxxUSD symbol in a USD account. The snapshot value matches, to 5–6 significant figures, a conversion rate of about 1.3452, i.e. one of:
(a) a CAD-quoted symbol with USDCAD ≈ 1.3452; (b) a JPY-quoted symbol (0.001 tick) with USDJPY ≈ 134.52; (c) a GBP-denominated account on an xxxUSD symbol with GBPUSD ≈ 1.3452.
**Test:** in the original snapshot, read `SYMBOL_CURRENCY_PROFIT`, `ACCOUNT_CURRENCY`, `SYMBOL_TRADE_TICK_SIZE`, `SYMBOL_TRADE_TICK_VALUE`, `SYMBOL_TRADE_CONTRACT_SIZE` and the conversion-pair price at the snapshot time. The hypothesis that reproduces 0.743389 explains the discrepancy. If none does, the discrepancy stays an open G2/G5 blocker. Until then, **no lot size may be computed from a hard-coded tick value.**

### 4.4 Minimum-lot feasibility under the internal $1,000 notional cap (DERIVED; assumes 100,000-unit contract, 0.01 min lot, which must be verified)
- Min-lot notional = 1,000 units of the **base** currency.
- **EUR-, GBP-base pairs and gold: infeasible** at minimum lot.
- **USD-base pairs (USDJPY/USDCHF/USDCAD):** exactly $1,000, which passes only because the code uses `> 1000`, and only for one position.
- **AUD- and NZD-base pairs:** feasible while AUD/NZD < 1 USD. Feasible universe ≈ {AUDUSD, NZDUSD, AUDJPY, NZDJPY, AUDCAD, AUDNZD, NZDCAD, …, USD-base at limit}, **one open position at a time**.
- The $12.50 stop cap allows stops of about 125 pips at min lot on xxxUSD, so **the notional cap is the binding constraint, not the stop cap.**

### 4.5 Structural tension the human must decide (DERIVED; this matters most for the project goal)
With the internal $1,000 notional cap, the Stellar Lite $5k phase-1 target (+$400) equals **40% of the largest position you are allowed to hold**; phase 2 (+$200) is 20%. At R21's reported $1.72/trade, phase 1 would take an expected **233 trades** and phase 2 **116**, before allowing for variance. Any real FX edge is small (a few basis points per trade after costs), so **under the current internal caps the challenge targets are not reachable in a reasonable time by any credible strategy.** This is not a reason to relax the caps quietly. It is a decision only you can make, and it needs an explicit, documented risk analysis either way. I have **not** changed any limit.

## 5. Red-team of `risk_offline.py` (OBSERVED; original file untouched)

Tests are in `tests/test_redteam_risk_offline.py`, marked `expectedFailure`. Each one flips to "unexpected success" once the defect is fixed.

| ID | Defect | Observed behaviour | Severity |
|---|---|---|---|
| RT1 | `size_usd = Decimal('NaN')` | raises `decimal.InvalidOperation` instead of returning a block | High: an exception is not a fail-closed decision; a careless caller can treat it as "no objection" |
| RT2 | `quote_age_seconds = NaN` | raises `InvalidOperation` | High (same reason) |
| RT3 | a `float` passed instead of `Decimal` | raises `AttributeError` | Medium: no type validation at the boundary |
| RT4 | equity floor hard-coded at $4,850 | a $10k account at $9,250 (7.5% down, $50 above the firm's 8% floor) **passes** | **High**: the internal floor is only meaningful for the $5k size |
| RT5 | any size from $0.01 to $49,999 allowed | `size_usd=1` passes; Stellar Lite EA sizes are only $5k/$10k/$25k | Low |
| RT6 | duplicate-strategy check uses exact string match | `'unique-example '` (trailing space) bypasses the funded duplicate check | **High in principle**: this is exactly the "superficial strategy-ID randomization" the rules forbid |

Also noted (not tested): the guard ignores floating P&L of open positions, and the funded 3% risk-at-any-time limit is enforced only incidentally through the $50 daily cap on $5k. Its docstring already says it is illustrative. These are inputs for Codex's implementation sprint; I did not fix them, because the instructions keep original source read-only and implementation is Codex's role.

## 6. Pre-registered hypotheses (at most three; none tested; no data present)

Common protocol, fixed **now, before any data is opened**:
- **Universe:** only symbols that pass §4.4 at minimum lot (AUDUSD, NZDUSD; USD-base only at the limit), one position at a time.
- **Chronological split (by calendar, not by sample count):**
  - Quarantine 2014-01-01 → 2016-12-31 (never used).
  - Development 2017-01-01 → 2021-12-31.
  - Validation 2022-01-01 → 2024-06-30.
  - Sealed final test 2024-07-01 → 2026-06-30, opened **once** and only after the frozen `strategy_spec.json` is committed with its hash.
  - Forward demo starts after this freeze.
  - The Oct-2026 AUDUSD quotes have already been inspected (QS02), so they may be used **only** to calibrate costs and execution, never as validation.
  - *Caveat:* if the recovered R21/R01 manifests show these years were already used for development on the same symbols, the split must be re-declared **before** any results are seen, and that must be logged.
- **Costs:** actual bid/ask fills; commission per the broker spec; swap per the broker spec. Stress grid: 1.0×, 1.5×, 2.0× spread plus commission, +1 pip adverse slippage on stop exits. Report all levels.
- **Inference:** block bootstrap clustered by calendar week, 10,000 resamples, plus a deflated-Sharpe adjustment for N_trials = total hypotheses tried in the project (≥ 26 from R01–R26 numbering alone; final count from B4).
- **Negative controls:** same schedule with randomised direction; same signal shifted ±1 bar (to detect leakage).
- **Universal kill criteria (any one ⇒ REJECT, no re-tuning on the same data):** dev net mean ≤ 0 at 1.0× costs; net mean ≤ 0 at 1.5× costs; fewer than 60% of calendar years positive; validation block-bootstrap 90% lower bound ≤ 0; a negative control performs as well as the strategy; parameters outside a ±20% neighbourhood flip the sign.

| Rank | Hypothesis | Economic rationale (prior literature, to be verified, not evidence for this broker) | Data needed | Key risk | Cheap first kill test |
|---|---|---|---|---|---|
| **H1** | **Intraday "home-hours" seasonality:** a currency tends to weaken during its own region's trading hours and strengthen during foreign hours. Long AUD vs USD in US hours, flat or short in Asia hours | Breedon & Ranaldo (2013), *Intraday patterns in FX returns and order flow*. Liquidity and order-flow mechanism | Hourly or tick **bid/ask** AUDUSD and NZDUSD, 2017–2026 | Effect size of a few bps vs ~1–2 pip round-trip cost; may be cost-fatal | Before any strategy code: on dev only, compare mean gross window return with the median observed spread. If gross < 1.5× spread ⇒ reject immediately |
| **H2** | **Time-series momentum, sign only (no vol scaling possible at min lot):** weekly rebalance on AUDUSD, NZDUSD, USDCAD, USDJPY | Moskowitz, Ooi & Pedersen (2012); Menkhoff et al. (2012). Slow-moving information and hedging flows. Decay in recent years is reported, so assume low power | Daily bid/ask closes, broker **swap** table | Low N (about 50 decisions per year per symbol); swap costs unknown (G2 blocker) | Gross dev Sharpe of the sign rule < 0.3 ⇒ reject |
| **H3** | **Month-end London 4pm-fix rebalancing flow:** foreign investors hedging US equity exposure sell USD at month-end after US equities outperform, and vice versa | Melvin & Prins (2015). Mechanical hedge-rebalancing flows | Intraday bid/ask around the fix plus month-to-date equity index returns (extra licensed data) | About 12 events per year: power is very low; fix-window spread widening | Simulated power check: with about 100 events, can the bootstrap rule out zero at the literature effect size? If not ⇒ shelve (do not test) |

None of these aims for a high win rate. They are ranked by (1) whether the raw data you are likely to have can test them, (2) whether they are feasible at minimum lot, and (3) statistical power. **Honest prior:** even if one survives, §4.5 means it will not pass a challenge quickly under the current caps.

## 7. Strict GO / NO-GO gate list (current status)

| Gate | Requirement (from `VALIDATION_GATES.md`) | Status 2026-11-19 | What unblocks it |
|---|---|---|---|
| G0 | Artifact chain, SHA-256, licence, clock/DST, bid/ask | **NO-GO**: no data present; `.gitignore` missing from the manifest | Owner imports originals (see `docs/OWNER_ACTIONS.md`) |
| G1 | Frozen spec + pre-registration | **NO-GO**: H1–H3 drafted here, not frozen as JSON | Commit `strategy_spec.json` and its hash before opening data |
| G2 | Executable cost model | **NO-GO**: no broker specs; R26 tick value unexplained | Symbol spec export; resolve §4.3 |
| G3 | Credible edge | **NO-GO**: no candidate. R21/R23 fail; D05/GOLD02 rejected | A pre-registered hypothesis survives the §6 kill criteria |
| G4 | No-peeking holdout | **HOLDING**: 2014–2016 sealed and quarantined; new split declared in §6 | Keep it |
| G5 | Funded executability | **NO-GO**: lot grid and contract unknown; floor defect RT4; cap-versus-target tension (§4.5) | Broker specs; human decision on caps |
| G6 | Code equivalence (MQL vs reference) | **NO-GO**: no EA; platform (MT4 vs MT5) unresolved | Not before G3 |
| G7 | Forward demo | **NO-GO** | Not before G6 |
| G8 | Account permission + human sign-off | **NO-GO**: no EA add-on approval evidence | Human, in writing, one account at a time |

## 8. Codex PR review

**As of 2026-11-19 there are no Codex branches or PRs** (GitHub: 1 branch `main`, 0 PRs), so there is nothing to review yet. When one arrives I will check these items, and any single failure blocks merge:
1. Does any test pass only because a synthetic symbol spec (tick value, contract size, lot step) is hard-coded? A test that needs a broker spec must **fail or skip with an explicit reason** when the spec file is absent.
2. Are stop fills on the correct side (long stop fills at bid, short stop fills at ask) and filled *through* gaps at the next available quote, not at the stop price?
3. Are signals computed only from bars that are **closed** at decision time (no `close[0]` / current-bar use)? Is there a ±1-bar shift test?
4. Are zero-spread and crossed quotes rejected for fills?
5. Is the timezone conversion tested across both EU and US DST transitions, including the weeks when the two differ?
6. Does any code read dates inside 2014-01-01 → 2016-12-31? (`grep` for the date range and any loader without an exclusion filter.)
7. Are risk limits changed in any way (`12.50`, `1000`, `50`, `4850`)? Any change needs an explicit human decision and must not be bundled with other changes.
8. Is there any order-sending, broker-login or network-trading code? This must not exist.
9. Do the reported results include **all** runs, including negative ones, with commands and hashes?

## 9. Prioritised, falsifiable research backlog

| # | Task | Owner | Done when (falsifiable) |
|---|---|---|---|
| B1 | Import original archives unmodified; run `research/evidence_inventory.py`; commit only the hash JSON (keep raw data out of Git if large or licence-restricted) | **Human**, then Claude | Every row in §1 is `CANDIDATE_PRESENT` with a SHA-256, or explicitly recorded as lost |
| B2 | Resolve the R21 report conflict by hash chain (§3) | Claude | The replay input hash equals the ZIP hash, or the replay claim is downgraded in PROJECT_STATE |
| B3 | Explain the R26 tick value (§4.3) | Claude + Codex | One hypothesis reproduces 0.743389 to 6 dp from the snapshot spec |
| B4 | Recover or record as lost the rejection logs for R02–R20, R22, R24, R25 | Human / Claude | Count of hypotheses tried is fixed and logged (used as N_trials) |
| B5 | Human decision on internal caps vs challenge target (§4.5) | **Human** | Written decision in PROJECT_STATE, with a risk analysis either way |
| B6 | Fix RT1–RT6 in a Codex PR without relaxing limits | Codex | The 6 red-team tests report unexpected success and their markers are removed |
| B7 | Data validator (Codex sprint item 3) run on the AUDUSD Oct-2026 file | Codex, reviewed by Claude | Report of zero-spread, crossed and stale counts, DST map, gaps |
| B8 | H1 cheap kill test on dev data only | Claude | Pass or reject per §6, logged either way |
| B9 | Restore the original `.gitignore` (hash `80a6de12…`) | Human | `sha256sum -c PACKAGE_SHA256.txt` reports all OK |

## 10. WHAT DONE / VERIFIED / BLOCKED / NEXT

**DONE**
- Read all repository docs and prompts.
- Ran a full data inventory, with a clean-export hash record in `evidence/`.
- Arithmetic audit of every reported number (`research/reported_claims_arithmetic.py` → `evidence/reported_claims_arithmetic_output.txt`).
- Red-team of the risk guard: 6 defects pinned as tests.
- Tests for the new tools.
- Three pre-registered hypotheses, the gate list, the Codex review checklist and the backlog.
- Appended `docs/EVIDENCE_LOG.md`; wrote `docs/OWNER_ACTIONS.md`.

**VERIFIED**
- 14/15 manifest hashes match; `.gitignore` is missing.
- The original suite passes 20/20.
- The extended suite runs 33 tests: OK, with 6 expected failures (`evidence/test_run_20261119.txt`).
- 0 Codex PRs exist.
- No data files exist in the repository or the container.

**BLOCKED**
- Every backtest, R21 reconciliation, tick-value check, data validation and hypothesis test is blocked on the owner's original files and broker symbol specs (G0/G2).
- The platform choice (MT4 vs MT5) is unresolved.

**NEXT** The owner performs B1, B5 and B9. Then Claude runs B2, B3 and B8. Codex runs B6 and B7.
