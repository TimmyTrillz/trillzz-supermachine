# Claude verdict — Codex P0 draft PR #4 (`codex/p0-risk-regressions`)

**Date:** 2026-11-19. **Reviewer:** Claude (independent; no Codex test code reused).
**Commits reviewed:**
- `8e41b2b` (requested)
- `bfd5ba4` (current PR head, which adds `f406f5c` and `bfd5ba4` on top of `8e41b2b`)
- `109f82c` as the "before" reference

**Scope:** offline research engineering only. Nothing here is evidence of profitability, broker fidelity or firm compliance. **Project status stays NO-GO.**

## 1. How this was checked (OBSERVED)

| Step | Command | Result |
|---|---|---|
| Codex suite @8e41b2b | `git archive 8e41b2b` → `python3 -B -m unittest discover -s tests` (Python 3.13.18) | **48 tests OK.** This reproduces Codex's claim. |
| Codex suite @bfd5ba4 | same | **74 tests OK.** This reproduces Codex's claim. |
| Codex evidence hashes | `sha256sum -c evidence/p0-sha256.txt` @8e41b2b; `evidence/p0-followup-sha256.txt` @bfd5ba4 | 11/11 OK; 13/13 OK |
| My independent probes | `python3 -I -B reviews/pr4_probe.py <checkout>` → `evidence/pr4_probe_{109f82c,8e41b2b,bfd5ba4}.txt` | 109f82c: 13 PASS / 2 PARTIAL / 23 FAIL. **8e41b2b: 27 / 2 / 11. bfd5ba4: 40 / 3 / 0** |
| Weakened-test check (A5) | `git diff 088af6d bfd5ba4 -- tests/test_redteam_risk_offline.py`; read the adapted `tests/test_review_codex_pr1.py` | Only the `expectedFailure` markers were removed; **every assertion is unchanged**. Adapted specs still assert that `'synthetic'` is rejected and zero spreads are not filled. **No expectedFailure decorators remain** |
| Starter manifest (A6) | `sha256sum -c PACKAGE_SHA256.txt` on both commits | `risk_offline.py` **FAILED** (edited in place). `docs/EVIDENCE_LOG.md` FAILED, which is expected because that file is append-only by rule |
| A1 limits | probe items `L-5k floor`, `L-cap` and the code diff | $12.50 / $1,000 / $50 / $4,850-for-$5k are **unchanged**. New 97% floor: see B7 |
| A2 no trading/network code; A3 no 2014–2016 dates | `grep` (non-test code) | Clean on both commits |

## 2. Fixed versus outstanding

Statuses below are from my probes, not from Codex's tests.

| Checklist item | @109f82c | **@8e41b2b** | **@bfd5ba4 (head)** |
|---|---|---|---|
| RT1 NaN input (legacy and reservation) | FAIL | **FIXED** | FIXED |
| RT2 NaN quote age (legacy) | FAIL | **FIXED** | FIXED |
| RT3 wrong numeric type | FAIL (legacy) | **FIXED** | FIXED |
| B3 non-datetime timestamp raises the documented `ValueError` | FAIL | **FAIL** (`AttributeError`) | **FIXED** |
| RT4 equity floor scales with size ($10k at $9,250 blocks) | FAIL | **FIXED** (97% of nominal; $4,850 for $5k) | FIXED |
| RT5 only $5k/$10k/$25k; missing size blocks | FAIL | **FIXED** | FIXED |
| RT6 ID canonicalisation: trailing space | FAIL | **FIXED** | FIXED |
| RT6 upper case (reservation IDs) | FAIL | **FAIL** | FIXED |
| RT6 full-width Unicode | FAIL | **FAIL** (legacy and reservation) | FIXED (NFKC) |
| **RT6 residual: zero-width space U+200B, soft hyphen U+00AD** | n/a | FAIL | **OUTSTANDING**: `canonical_id('unique-example​') != canonical_id('unique-example')` |
| C1 zero-spread quote never priced or filled | FAIL | **FIXED** | FIXED |
| C2 crossed quote rejected | PASS | PASS | PASS |
| C3 validator fill-eligibility | FAIL | **FAIL** (count only) | **PARTIAL→accept**: file-level `fill_eligible`. Per-row filtering lives in the consumer (`audusd_ingestion` skips `bid == ask`), and the execution layer independently refuses zero spreads (defence in depth) |
| C4 contract evidence must be SHA-256, not `'synthetic'` | FAIL | **FAIL** | **FIXED (format)**. Any 64-hex string passes, so *provenance* checking against an archived spec registry is still owed (follow-up, needs real specs) |
| C5 off-grid quote raises | FAIL | **FAIL** (silent rounding) | **FIXED** |
| C7 market closed or session unknown → no fill | FAIL | **FAIL** (no API) | **FIXED** (`FillContext.market_open` must be `True`) |
| C8 stale quote at fill (> 2 s) → no fill | FAIL | **FAIL** | **FIXED** |
| C9 short gap-through fills at the gapped ask | PASS | PASS | PASS |
| D1 atomic reservations: two concurrent writers, one wins | FAIL | **FAIL** (caller-owned tuple) | **FIXED** (SQLite `BEGIN IMMEDIATE`; my thread probe → `['ValueError','ok']`) |
| D2 unreconciled pending reservation blocks | FAIL | FAIL | **FIXED** |
| D3 daily reset is a sourced input | FAIL | **FAIL** (midnight hard-wired) | **PARTIAL / OUTSTANDING**: `ReservationStore` requires a reset time and an evidence digest, but `research_risk.reserve()` still **defaults `reset_local_time=time(0)`**, so a direct caller silently gets the midnight assumption |
| MT5 sparse TSV export | fails closed | fails closed | fails closed (correct). No adapter exists yet; see §4 |

### Process and owner-decision items (not code-correctness)

| ID | Item | Status |
|---|---|---|
| A6/B8 | `risk_offline.py`, an original starter file, is **edited in place**, so the manifest hash no longer matches. The original is recoverable from `3b0855b`, and the changes make it *stricter*. | **OWNER RULING NEEDED.** Either accept the in-place edit and record the new hash in the evidence log as an intentional supersession, or ask Codex to move the fixes to a new module and restore the original. My recommendation is the first option plus an explicit note, because two engines with divergent rules are a worse risk. |
| B7 | New per-size floor = 97% of nominal ($9,700 for $10k; $24,250 for $25k). It is **stricter** than the old $4,850-for-all and does not loosen any $5k limit, but it is a *new* per-size limit you have not approved. The absolute $12.50/$1,000/$50 caps are still applied to $10k and $25k (strict). | **OWNER APPROVAL NEEDED** (keep 97% / choose another / reject non-$5k sizes) |

## 3. Verdicts

**PR #4 @ `8e41b2b`: REJECT (request changes).**
- Fixed: RT1–RT5, the trailing-space part of RT6, and zero-spread fills (C1).
- Still failing (11 probes): B3; RT6 for upper-case and full-width IDs; C3; C4; C5; C7; C8; D1; D3.
- Plus A6 and B7 pending your ruling.
- Note: the nine "fail" statuses from my PR #1 review (B3, B4/RT4, B5/RT5, B6/RT6, C1, C3, C4, C5, D3) do **not** carry over wholesale. At this commit three are fully fixed (RT4, RT5, C1) and one is partly fixed (RT6: trailing space only). Separately, RT1–RT3 in the legacy guard are fixed.

**PR #4 @ `bfd5ba4` (current head): CONDITIONAL — not yet acceptable; 2 code fixes plus 2 owner rulings.**
1. **Code:** strip Unicode format characters (category `Cf`, e.g. U+200B, U+00AD, U+FEFF) in `canonical_id`, and add a regression test.
   - Homoglyphs (e.g. Cyrillic `а`) cannot be solved by normalising names. The docs should say that strategy distinctness must ultimately be proven by **trade-decision correlation**, not by IDs.
2. **Code:** remove the `time(0)` default from `research_risk.reserve` / `validate_snapshot` so that a missing reset definition blocks; add a test.
3. **Owner:** A6 ruling on the in-place legacy edit.
4. **Owner:** B7 approval of the 97% per-size floor.

Once 1–4 are done, the verdict becomes **ACCEPT WITH FOLLOW-UP** for offline research use. The follow-ups go in a named issue:
- an evidence registry that checks that contract and reset SHA-256 values identify archived files (C4 provenance);
- a per-row fill-eligibility mask in the validator output;
- partial fills, pre-existing external exposure, stop/order rejection and resubmission, and cross-machine state (Codex lists these as open).

Even at ACCEPT, merging is your decision, and **no trading readiness is implied**.

## 4. AUDUSD audit intake (from Issue #3): review position

- **Not verifiable here.** The ZIP `TRILLZZ_AUDUSD_TICK_AUDIT_20261118(1).zip` (SHA-256 `c40893f4…`) was inspected by ChatGPT. It is **not** in this repository or container (`find / -iname '*AUDUSD*'` → nothing). So every figure there (30,519 minute snapshots; 6.79% zero spread; median 2.8 pips on 27–28 Oct vs 0.1 pip on 29 Oct) is **REPORTED by ChatGPT, not verified by Claude**.
- **I agree with its gating:**
  - minute last-quote snapshots are not tick events and must not be fed to the tick validator with invented offsets;
  - Oct-2026 was already inspected, so it is calibration only;
  - the original `AUDUSD_TICKS_OCT2026.zip` (reported SHA-256 `eead34ca…`, 3,373,787 rows) is still absent.
- **Research implication (INFERRED):** if a 2.8-pip median spread on some days versus 0.1 pip on others is confirmed, the spread *regime* changed day-to-day. That would make any cost model built on an average spread unreliable. H1 (intraday seasonality) is the most cost-sensitive of my three hypotheses, so its cheap kill test must use the **per-session spread distribution** of the target broker, not a single median.
- **Engineering gap (Codex's lane, not a PR #4 blocker):**
  - `audusd_ingestion.open_audusd` accepts only `timestamp,bid,ask` with offsets. It correctly fails closed on the MT5 sparse TSV export (my probe: `structurally_valid=False`).
  - The sparse-side event-reconstruction adapter that ChatGPT specified (no forward fill, first event with an unknown side unusable, explicit server-clock evidence, per-input hash, invalid/zero/stale masks) is still to be built.
  - So is recognition of audit-only ZIPs.
  - Review criteria for that adapter: deterministic across chunk boundaries; no fills before both sides are known; never guesses the time zone.

## 5. What remains blocked regardless of code quality

- There is no authentic event-level tick file, broker symbol specification, session calendar, or reset-time evidence.
- There is no native MT4/MT5 compile.
- There is no replay of any strategy, so **no performance statement of any kind is possible.**
- The R21 2014–2016 holdout remains sealed.
