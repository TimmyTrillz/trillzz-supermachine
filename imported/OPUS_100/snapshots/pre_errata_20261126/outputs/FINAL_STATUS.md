# FINAL STATUS (after batches 1-2, quality gate, and next research phase)

Model: Sonnet 5.5 (`claude-sonnet-5-5`). Challenge **not complete**: target 100, honestly supported so far far fewer. Previous status text is preserved in `snapshots/pre_v2_20261119/outputs/FINAL_STATUS.md`.

## Counts
| Item | Number |
|---|---|
| Strategy IDs fully implemented and tested | **31** (S001-S030, S034) |
| Conceptual only | 0 implemented-or-rejected; S035, S036, S037, S039 were registered and tested only as diagnostics (not implemented, rejected by pre-registered criteria); S038, S040-S043 planned/blocked |
| Distinct ideas / mechanism families | 31 ideas / 7 families (S034 belongs to the clock-time/flow family G with S006, S008, S013, S020, S021, S030) |
| Parameter/strategy trials (ledger) | 91 configurations; 183 ledger rows (original 181 untouched + 2 appended for S034) |
| Diagnostic records this phase | 17 rows in `NEXT_BATCH_RESULTS.csv` (every diagnostic and the S034 backtests) |
| Validated profitable strategies | **0** |
| Candidates meriting referee holdout | **0 recommended** (S030 and S034 are weak watchlist items, see below) |
| Data used | 4 CSVs, 2022-10 warm-up, trading 2023-01-01..2024-12-31; no 2025+ data accessed; no other workspace accessed |
| Uncensored trades (selected variants, base cost, v1 engine) | 38,206 for S001-S030, plus 519 for S034 |

## What was executed this phase (and result)
1. **Snapshot** of all existing files before changes: 194 files + SHA-256 list. Verified afterwards: 193 identical; ledger differs only by 2 appended rows. PASS.
2. **Engine v2.0.0** (`engine_v2.py`) fixing stop-gap/target-gap fills, floating-equity accounting, swap hook (not modelled), trade records; v1 untouched. Regression + differential tests (`ENGINE_V2_TESTS.md`): **29/29 PASS**. Effect on the 30 old strategies: 141 gap fills of 38,206 trades, total net -$6,089.61 (v1) vs -$6,100.22 (v2), no sign changes. See `ENGINE_V2_DELTA.md`.
3. **Research**: full texts retrieved and read (pdftotext) for Breedon & Ranaldo, Baltas & Kosowski, Moreira & Muir, Verdelhan (2013 draft); Menkhoff et al retrieved but only partially parsed; Moskowitz et al **not** retrieved. Corrections recorded (my plan misattributed a t-stat trend filter to Baltas-Kosowski; Moreira-Muir scale continuously, not gate; Verdelhan is contemporaneous only; Breedon-Ranaldo found only EURUSD profitable after costs).
4. **Pre-registration** of five hypotheses (S034, S035, S036, S037, S039) with parameters, expected trades, costs and falsification criteria, SHA-256 locked before any diagnostic: `NEXT_BATCH_REGISTER.csv`.
5. **Diagnostics** (block bootstrap, 5000 resamples, seed fixed; 2023/2024 split; break-even): 
   - S034 EURUSD EU-session SELL leg: **passed** pre-registered criteria, barely (gross +1.89 pips, break-even 1.4, 95% CI lower bound +0.005, not multiplicity-corrected). US-session BUY leg: failed. Other pairs: secondary only, nothing significant.
   - S035 (J=8w): **failed** (pooled -3.65 pips; 2023 negative; CI includes 0); J=1/4/12 sensitivities inconclusive and sign-inconsistent.
   - S036 gate: **failed**/uninformative. S037 dollar factor: **failed** (CI includes 0). S039 cross-sectional momentum: **failed** (negative both years; sign reversed).
6. **Strategy implementation**: only S034 leg A (one configuration). Engine v2: base cost **+$6.47** over 519 trades (2023 +$3.90, 2024 +$2.57; PF 1.01; naive t ~0.5), stress cost **-$41.14** (both years negative), max daily-equity drawdown $38 (base). Economically nil; no profitability claim.

## What failed / limitations
- 4 of 5 pre-registered hypotheses failed their criteria; the fifth passed a single leg marginally and is not economically meaningful after costs.
- Both years had been seen before registration; hypotheses were chosen after seeing batch 1-2 results; power of weekly tests is very low (~100 weeks).
- Unverified: broker clock = New York + 7h and DST mismatch weeks (S034); actual spreads/commission; swap not modelled.
- S036's volatility tercile design was uninformative (241 of 334 pair-weeks in 'low'); not redefined post hoc.
- Moskowitz et al and PBO paper not read in full; Menkhoff et al partially parsed.
- Funded-account rules remain third-party/unverified; the previous feasibility file is unchanged.

## Referee holdout
No candidate qualifies. `TOP_FIVE_FROZEN.json` stays empty. S030 (52 trades, proxy variable) and S034 (519 trades, net +$6.47 base / -$41 stress) are the only weak watchlist items; neither should be described as profitable.

## Next highest-value experiment
Pre-registered robustness test of S034 leg A against its two unverified assumptions (clock offset +-1h; exclude EU/US DST-mismatch weeks) using the cost grid in `RESEARCH_DIAGNOSTICS_NEXT.md`; then obtain real EURUSD spread/commission for 09:00-15:00 broker time (DATA_REQUIREMENTS #5/#6). Do **not** generate further M15 indicator ideas.

## Files this phase
`ENGINE_V2_DELTA.md`, `ENGINE_V2_TESTS.md`, `RESEARCH_DIAGNOSTICS_NEXT.md`, `NEXT_BATCH_REGISTER.csv` (+ `.sha256`), `NEXT_BATCH_RESULTS.csv`, this file; code in `outputs/code` (`engine_v2.py`, `tests_v2.py`, `make_register.py`, `diagnostics_next.py`, `run_next.py`, `write_docs_next.py`); full-text sources in `research_sources/` (PDFs + extracted text; untrusted downloads, parsed only with pdftotext); snapshot in `snapshots/`.

## Continuation checklist
- [ ] S034 robustness test (pre-register first), then stop unless costs are verified.
- [ ] Re-score all S001-S030 signals under engine v2 as the standard in future reports (differences are small).
- [ ] Obtain DATA_REQUIREMENTS #5/#6 data from the user before attempting any cost-sensitive idea.
- [ ] Read Moskowitz et al, Krohn et al and the rest of Menkhoff et al in full before citing them as support.
- [ ] Do not claim profitability without positive 2023 and 2024 under stress costs, >=100 trades, and independent confirmation.
