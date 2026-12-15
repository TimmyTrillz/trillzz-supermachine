# TRILLZZ v13: registry reconciliation, feasibility and gated new research

20 November 2026. Model: claude-opus-5-5. This is research only. No orders, no spending, no change to the approved risk policy, and no access to the protected 2025+ holdout. Nothing was downloaded.

## Bottom line
- **D2-20 is not a new mechanism.** It is a child of S008 (cross-sectional 4-currency momentum). Two more D2 screens repeat earlier S-series mechanisms: **D2-06 = S003** and **D2-11 = S012**.
- **Known registry:** 40 executed implementations, 29 economically distinct narrow mechanisms, 17 broad families. **Zero independently validated candidates.**
- **Coverage is incomplete.** S041, X01, the "200-strategy" catalogue, the 108-row CSV and other agents' runs are missing. No global-novelty claim is made.
- **Sizing does not rescue anything.** Under NOT-APPROVED larger sizing, the summed measured development P&L of the 23 Arena implementations gets worse, from −$511 under P0 to −$2,265 under the firm-only scenario. Six of the 23 hit the shutdown.
- **The 82.3% figure is not a probability.** It assumes 50R per year. The best measured, non-defective implementation achieves about 2R per year, and that result is itself INCONCLUSIVE.
- **New gate:** nine new ideas were screened before any signed result was computed. Seven are DO_NOT_RUN and one more was only screened as an existing catalogue item.
- **One new study ran.** N7, currency value, was run as a preregistered bounding diagnostic and is **NOT_SUPPORTED**. Gross −0.77%/yr (95% CI −4.43 to +2.88); base after assumed financing −2.68%/yr.

---

## PART A: COMPLETED WORK

### A1. Registry corrections (errata to earlier Arena reports)
| ID | Correction | Evidence |
|---|---|---|
| **D2-20** | **CHILD_OF S008.** Same economic mechanism: rank the same 4 currencies, buy the winner, sell the loser, with ATR exits. Only the lookback (1 week vs 20 days), schedule (Tuesday vs Monday) and exits (1/2 ATR vs 2.5/5 ATR) differ. The economic-audit report cited S041 and S007 and **omitted S008**, so its "materially different" claim is withdrawn. D2-20 and its results are preserved unchanged. | `STRATEGY_CATALOG.csv` S008; `trillzz_economic_audit/01_FROZEN_RESEARCH.md` |
| S008 history | Its catalogue decision was REJECT_VAL (it failed the 2024 chronological validation). The original v1 results were later found **INVALID**: a leg was dropped in 42 of 82 weeks. The corrected basket **S008R lost −$124.59**. The family is therefore rejected twice: S008R and D2-20. | `S008_PAIR_INTEGRITY_AUDIT.md` |
| **D2-06** | **DUPLICATE_OF S003.** Same post-London-fix USD reversal (Krohn et al.), same 18:15 broker entry. Its spec cited only S013. | `trillzz_d2_continuation/02_FROZEN_NEW_SCREENS.md` |
| **D2-11** | **DUPLICATE_OF S012.** Same US 08:30 post-release continuation mechanism. Its spec did not cite S012. | `trillzz_factory/01_FROZEN_BATCH.md` |
| D2-18 | SIBLING of D1-B: a move in one USD pair catches up in a correlated pair. Not a new narrow mechanism. | |
| D2-03 / D2-07 | First executions of the blocked catalogue ideas S016 (risk-off) and S015 (commodity terms of trade). They are not new mechanisms. | |
| **D2-02** | **The known point-in-time defect is preserved.** Only 58 of 506 days can be reconstructed from prior-day vintages, and 2 selected observations were missing. It is flagged `PIT_DEFECT_NOT_EVIDENCE` in every table here. | `trillzz_factory/data/alfred_selected_event_audit.csv` |

Machine-readable files:
- `registry/mechanism_registry.csv` / `.json`: 55 rows, including blocked ideas and missing-source stubs;
- `registry/mechanism_families.csv`;
- `registry/corrected_d2_ledger_with_lineage.csv`: the original columns untouched, plus `mechanism_id`, `historical_parent_or_duplicate_of`, `counts_as_new_mechanism` and `evidence_flag`.

### A2. Independent-discovery counts (`registry/discovery_counts.json`)
| Count | Value |
|---|---:|
| Executed implementations (strategies, diagnostics and event studies with outcomes) | **40**: 16 Opus, 23 Arena, 1 v13 |
| Economically distinct **narrow** mechanisms executed | **29** |
| Economically distinct **broad families** executed | **17** |
| D2 screens that count as a new narrow mechanism within the known registry | **6 of 19**: D2-01, 08, 12, 13, 14, 15 |
| Implementations repeating an earlier mechanism | D2-06, D2-11, D2-20 |
| **Independently validated candidates** | **0** |
| Research-only (not validated) | S011, S019, N7 |
| Opus TRIAL_LEDGER configuration × scenario rows (not strategies) | 479 when last read; it is still growing, see A9 |

### A3. Coverage gaps (`registry/coverage_gaps.csv`): coverage is INCOMPLETE
- **S041:** "intraday single-pair momentum" is cited by the economic audit, but no S041 source exists in either workspace.
- **X01:** a weekday calendar screen is cited, but not supplied.
- **The "200-strategy" catalogue** is not supplied.
- **The 108-row CSV / 36 configurations / 2 placebos** were never imported. The current Opus ledger is later and larger.
- **The ENGINE_V4 zip and outputs(4).zip** are missing.
- **Other agents' runs** are not supplied.

A mechanism marked "new" here means new **within the known registry only**.

### A4. Risk safeguards: project rules vs FundedNext rules (unchanged)
| Limit | Source | Status |
|---|---|---|
| $1,000 gross notional ceiling | **User project safeguard**, not a FundedNext rule | **APPROVED, unchanged** |
| $12.50 nominal stop risk per trade | **User project safeguard** (0.25% of $5k) | **APPROVED, unchanged** |
| $50 daily pause / $150 overall shutdown | **User project safeguards** | **APPROVED, unchanged** |
| 4% daily ($200) / 8% maximum ($400) loss on Stellar Lite $5k; 3% funded-stage risk rule; no fixed general lot cap | **FundedNext published rules** (help-centre pages cited in the economic audit) | External; the account edition is still unverified |

### A5. Monte Carlo erratum
The 82.3% "Phase 1 pass" figure is **withdrawn as evidence**. It came from a toy model of iid ±1R trades at an *assumed* +0.10R net, 2 trades a day for 250 days. That is **50R a year**.

`feasibility/mc_assumption_vs_measured.csv` measures R per year from every executed Arena implementation:

| Measured (development, base costs) | R/yr | Assumed ÷ measured |
|---|---:|---:|
| Best non-defective: D2-03 (INCONCLUSIVE, 42 trades) | 1.97 | 25× |
| D2-10 (INCONCLUSIVE, 13 trades) | 0.94 | 53× |
| D2-02 (**PIT defect, not evidence**) | 4.66 | 11× |
| 13 of 23 implementations | ≤ 0 | n/a |

No implementation combines the assumed frequency with the assumed edge. **No pass probability is issued.** Any future estimate must bootstrap validated out-of-sample trades with real execution. None exist yet.

### A6. Feasibility: approved vs hypothetical sizing, from measured trades
`feasibility/feasibility_v13.py` rescales every measured base trade of the 23 Arena implementations.
- **Scaling rule:** each trade is scaled by the largest whole 0.01-lot multiple allowed by *both* the stop-risk cap and the notional cap. Costs scale with it.
- **Guards:** they are applied to closed P&L in time order. Floating equity is not in the files, so this **understates** how often the guards would trigger.

| Scenario | Status | Gross cap | Risk cap | Daily / overall | Implementations with net > 0 | Summed 2-yr net | $150 / $400 shutdowns |
|---|---|---:|---:|---|---:|---:|---:|
| **P0** | **APPROVED** | $1,000 | $12.50 | $50 / $150 | 12 / 23 | **−$511** | 0 |
| H1 | NOT APPROVED | $2,500 | $12.50 | $50 / $150 | 11 / 23 | −$827 | 6 |
| H2 | NOT APPROVED | $5,000 | $25 | $50 / $150 | 10 / 23 | −$808 | 6 |
| H3 (firm limits only) | NOT APPROVED | none | $50 | $200 / $400 | 11 / 23 | −$2,265 | 6 |

What the table shows:
- **Negative edges get worse with size.** D2-01 goes from −$119 under P0 to a shutdown on 2023-03-21 under H2. D2-06 and D2-13 behave the same way.
- **The best non-defective positive result, D2-03 (+$15.62 under P0), is INCONCLUSIVE.** Repeating its sample naively would take 51 years to reach $400 under P0, and 4.2 years under H3. That figure is not a forecast.
- **D2-20 has zero executable weeks under P0.** Its H1/H3 numbers move with the lot-weighting (+$5 / −$3 / +$21), which shows how weak the signal is.
- **The 12 "positive" P0 rows are mostly tiny samples** (1–15 trades), plus D2-02 (defective) and D2-03/D2-10 (inconclusive). None is validated.

Conclusion: the binding constraint is **missing demonstrated edge**, not the notional cap. No NOT-APPROVED policy is recommended.

### A7. New selection process (`gate/selection_gate.py`, `gate/gate_results.csv`)
Each idea passes five checks before any signed outcome is computed:
- **G1: duplication** against the registry;
- **G2: at least 40 independent observations**;
- **G3: plausible gross effect at least 1.5× cost**, with a G3b power check (MDE at t = 3.0, 80% power);
- **G4: executable under P0**;
- **G5: data available, point-in-time and ending on or before 2024**.

Ideas that fail G4 are tagged RESEARCH_ONLY rather than rejected, which separates edge discovery from approved-account execution.

| ID | Idea | Decision | Deciding check |
|---|---|---|---|
| N1 | S004 month-end equity hedge | DO_NOT_RUN | G1: catalogued; another session appears to be working on it (see note). G2: 26 month-ends |
| N2 | US-holiday thin liquidity | DO_NOT_RUN | G3: no documented magnitude; G2: ~22 events |
| N3 | CPI/NFP-day premium | DO_NOT_RUN | G3: no documented pre-release drift outside FOMC (sibling of S011) |
| N4 | 1-week cross-sectional reversal | DO_NOT_RUN | G1: sign-flip of S008/D2-20 after seeing its result |
| N5 | Gotobi / Tokyo fix | DO_NOT_RUN | G5: no USDJPY |
| N6 | Stop-loss cascades | DO_NOT_RUN | G3: plausible move below 3.6 pips (1.5× cost); sibling of S010 |
| **N7** | **Currency value** | **BOUNDING_DIAGNOSTIC + RESEARCH_ONLY** | G3b: MDE 8.6%/yr; G4: unstopped monthly hold |
| N8 | 12-month TS momentum | DO_NOT_RUN | G1: same mechanism as S001 |
| N9 | Dollar carry | DO_NOT_RUN | G1: carry family; S019 already found no value beyond USD exposure |

### A8. Executed new research: N7 currency value (family F22, new within the known registry)
- **Spec:** `research/N7_VALUE_FROZEN.md`, hash-locked (`research/N7_lock.json`, sha 9b1f6d98…) before the run. The script refuses to run on a hash mismatch.
- **Data:** FRED H.10 data on disk (2004-07..2022-09, 218 months, 4 currencies) and BIS policy rates for carry. These never overlap the M15 development or holdout windows.

| Series | Annual mean | Newey-West t | 95% CI (%/yr) |
|---|---:|---:|---|
| Gross (spot + policy-rate carry) | −0.77% | −0.42 | −4.43 to +2.88 |
| Base (2.4-pip turnover cost + 0.5 pip/night financing markup) | −2.68% | −1.44 | −6.33 to +0.97 |
| Stress | −4.58% | −2.46 | −8.23 to −0.93 |

- **Halves (base):** −2.11% and −3.23%.
- **Alpha vs an always-long-foreign basket:** −2.72%/yr (t −1.52).
- **Decision: NOT_SUPPORTED**, per the frozen rule.
- **Caveats:**
  - The gross CI still includes the plausible 1–3%/yr, so a small gross premium is not excluded.
  - After the assumed financing markup, the CI rules out more than about 1%/yr net.
  - The turnover cost follows the spec literally (each unit of position change costs one round trip), which is conservative. With about 4 changes a year it is a minor cost; the financing markup is the main one.
- **Account:** not executable under P0. AUD moves more than 125 pips ($12.50 at 0.01) in 65% of months. Not validated.

### A9. Reproduction and environment
- **Python:** the system Python has no pandas, so the ClipForgeAI venv (Python 3.11.9, pandas 3.0.5, numpy 2.4.6) was used read-only. Nothing was installed.
- **Factory check:** a re-run of factory batch_04 (D2-16) under this interpreter matched the archived trades and ledger **numerically exactly**; only the CRLF line endings differ.
- **Factory untouched:** the factory, engines, frozen files and ledgers were not modified. All outputs are in `trillzz_reconciliation_v13/`.

```powershell
$py = "C:\Users\joshp\ClipForgeAI\.venv\Scripts\python.exe"; cd C:\Users\joshp\Downloads\workspace-01a1fae7-9df0-745d-99b4-d6786a0e1f6a\trillzz_reconciliation_v13; & $py -I registry\build_registry.py; & $py -I feasibility\feasibility_v13.py; & $py -I gate\selection_gate.py; & $py -I research\n7_value_study.py
```

**Concurrent-session note:** while this work ran, another process was active in the Opus folder.
- It fetched an equity-index sample at 22:12Z.
- The TRIAL_LEDGER grew from 477 to 479 rows.

That folder was only read here. Its new results are **not** in this registry. Rebuild the registry once that session finishes.

---

## PART B: FUTURE PROPOSALS (not done, not approved)
1. **S004 month-end hedge flows: closed for now.** The concurrent Opus session reports that its S004 power gate FAILED (24 month-ends), which agrees with N1 here. Reopening it would need a much longer timestamped FX history.
2. **The bigger lever is more independent observations, not more mechanisms.** Every price-only family available in these four USD pairs is now in the registry. Further price-only ideas are mostly siblings.
   - Genuinely new families need data that is not on disk: signed customer flow, option open interest, forward points / real swap history, USDJPY.
   - Each needs owner approval before acquisition.
3. **Supply the missing catalogues** (S041, X01, the 200-strategy list), so the registry can be closed and novelty claims tightened.
4. **Account facts still open:** whether the $12.50 per-trade budget is permanent; the actual account edition, leverage, symbol specification and swap schedule.
