# TRILLZZ v14: decision-grade corrections, data gap plan and next experiment

20 November 2026, claude-opus-5-5. Research only. Nothing was traded, purchased or downloaded. No protected 2025+ prices were read. Risk limits are unchanged.

v13 is preserved as delivered. v14 corrects how v13 should be read.

## 1. The "−$511" was a sum of 23 separate accounts, not a tradable result
v13's P0 row added up 23 independent per-strategy simulations. Each had its own $5,000 account, its own $50 pause and its own $150 shutdown, with no shared notional. **That sum is withdrawn as an account result.**

`portfolio/shared_account_sim.py` now runs **one chronological $5,000 account** under the APPROVED P0 rules:
- shared open gross notional of at most $1,000;
- at most $12.50 stop risk per trade;
- a $50 daily pause and a $150 shutdown, both on realised P&L;
- 500 random tie-break orders, because many strategies enter at the same 10:00 bar.

| Set (2023-24 development data) | Costs | Signals | Sum of separate runs | **One shared account** | Tie-order 5–95% | Blocked by notional cap | Blocked after shutdown | Shutdown |
|---|---|---:|---:|---:|---|---:|---:|---|
| All 23 Arena strategies (diagnostic; mostly rejected) | base | 1,836 | −$519 | **−$150.11** | −152.15 to −150.05 | 508 | 683 | **2024-04-08** |
| All 23 | stress | 1,836 | −$848 | **−$151.19** | −152.80 to −150.10 | 307 | 1,196 | **2023-08-17** |
| 6 non-rejected screens (D1-B, D1-C, D2-03, D2-04, D2-10, D2-19) | base | 73 | +$33.53 | **+$23.05** | +23.05 | 12 | 0 | — |
| Same 6 | stress | 73 | +$25.16 | **+$15.71** | +15.71 | 12 | 0 | — |

How to read this:
- The shared $1,000 cap means about one AUDUSD 0.01 position at a time. Overlapping strategies crowd each other out.
- Only closed P&L exists in the inputs, so the guards trigger later than they would on floating equity. The −$150 figures understate the real loss path.
- The "6 non-rejected" set is **selection-biased**: its members were chosen because their 2023-24 results were positive. +$23 over two years is about $11.50 a year, and it is not evidence of an edge.

## 2. N7 reclassified: UNDERPOWERED, UNRESOLVED (`n7/n7_reclassification.json`)
The frozen label NOT_SUPPORTED is kept as history. What the experiment actually supports:

| | Gross (spot + policy carry) | Net (assumed 0.5 pip/night markup) |
|---|---|---|
| Point estimate | −0.77%/yr | −2.68%/yr |
| 95% CI | −4.43 to +2.88 | −6.33 to +0.97 |
| Power to detect a true +2%/yr at t ≥ 3.0 | **2.7%** | 2.7% |
| Months needed for 80% power at +3%/yr | **≈1,240 (≈100 years)** | — |

- **What it establishes:**
  - a gross value premium above about +2.9%/yr is disfavoured;
  - the net result is negative only *if* the unverified financing markup holds;
  - there is no evidence *for* value in this design.
- **What it does not establish:** the absence of a plausible 1–3%/yr premium.

The four-currency design can never resolve this. N7 is closed as **uninformative at the plausible effect size**, not as "no effect".

## 3. Registry finalised against an immutable Opus snapshot
- **The snapshot** (`../trillzz_reconciliation_v13/snapshots/opus_batch6_20261120T2219Z/`) comes from the Opus session's own sealed batch-6 handoff.
  - The handoff zip sha 71e5b4f6… matches its .sha256 file.
  - All 88 extracted output files match `CHECKPOINT_BATCH6_SHA256.txt` (the checkpoint file itself excepted).
  - The files are read-only.
  - TRIAL_LEDGER sha b677aad0… (479 rows).
- **The rebuild:** `registry/build_registry_v14.py` reads only the snapshot. The counts are unchanged and now version-pinned:
  - **40 executed implementations;**
  - **29 distinct narrow mechanisms;**
  - **17 families;**
  - **0 independently validated**.
- **S004:** updated to *BLOCKED_DATA, power gate failed* (batch 6).
- **Hashes:** every input is hashed in `INPUT_PROVENANCE.csv` (55 files).
- **Shared-file discipline:** v14 wrote only inside `trillzz_reconciliation_v14/`, plus one append-only line in the shared memory index.
  - Nothing in the Opus folder or the factory was modified.
  - The v13 memory note was also an append, made while the Opus session was editing the same index. Future memory updates should stay append-only.

## 4. Every positive-looking result vs a validated edge (`evidence/positive_looking_inventory.csv`)
**No validated edge exists.** All 23 positive-looking items fall into one of these classes:

| Class | Items |
|---|---|
| INVALID_RESULT | S008 primary (+$61 base / +$45 stress; leg-drop bug; corrected −$124.59) |
| RESEARCH_ONLY_NON_DEPLOYABLE | **S011** (+$122.60, 16 days, p 0.043 vs 0.0014; 2024 rests on 2 confounded days; 4 legs ≈ $3.6k gross); **S019** carry (+3.44%/yr theoretical, fails 0.0026; no value beyond USD) |
| GROSS_POSITIVE_BELOW_COST | **S003** (+$173.87 gross over 2,072 trades = 0.84 pip/trade), **S005** (0.96 pip/trade), S006 (0.05 pip/trade), all against a 2.4-pip round trip |
| PIT_DEFECT_NOT_EVIDENCE | D2-02 (+$33.67) |
| INCONCLUSIVE_INSUFFICIENT_SAMPLE | D2-03 (42 trades, 22 dates), D2-10 (13), D2-19 (3), D2-04 (1), D1-B (9) |
| REJECTED_ON_STRESS / VALIDATION | D1-C, D1-F, D2-05, D2-15, D2-16, D2-18, S012 |
| POST-HOC / DIAGNOSTIC ONLY | S011 variants, S017 benchmarks, D2-20 positive mean-R artefact |
| SELECTION_BIASED_COMBINATION | The 6-screen shared account (+$23.05) |

A historically positive simulation is a development-sample number. A validated edge needs a frozen rule that is positive after realistic costs on data not used to build it. **No item meets that.**

## 5. Data gap plan (`data_plan/`)
- **What is already on disk:** `data_inventory.csv` covers 18 datasets across both lineages.
  - **R01 adds no pre-2025 history.** It starts 2022-10, like the development files, and runs into protected 2025+. NZD is missing 3 of its 6 parts. It was scanned by timestamp only, stopping at the first post-2024 line, and is **quarantined**.
  - Its contract snapshot is MetaQuotes-Demo, not FundedNext.
- **The commercial yardstick under P0:** $1 per 10 pips at 0.01 lot of AUDUSD or NZDUSD. Reaching $400 needs about **4,000 net pips**; for USDJPY 0.01 it is about 6,000. Only mechanisms with hundreds of events a year and several net pips per event can matter.

| # | Gap | Why it matters | Source | Cost | Essential? |
|---|---|---|---|---|---|
| 1 | **Real FundedNext execution terms and spreads** (symbol spec, commission basis, swaps, server timezone, tick/spread export) | The only gross edges found (S003, S005) are 0.8–1.0 pip a trade. Real cost decides everything | Your own MT5 terminal | $0 (you fetch it) | **Yes, for every candidate** |
| 2 | **Sealed pre-2023 intraday bid/ask, 4 pairs, 2015/2018–2022** | Power: event strategies with 8–52 events a year cannot be validated on two years | HistData (free; terms already checked) | $0 | **Yes, for any validation** |
| 3 | **USDJPY intraday bid/ask 2010–2024** | Enables the one new, daily, flow-based family below | HistData (free) | $0 | **Yes, for the next experiment** |
| 4–9 | ALFRED vintages; CPI/forwards; non-USD equity; DTCC option trades; consensus surprises; CLS order flow | See CSV | Free-but-blocked, or paid | $0 to several $k/yr | No (low value, or paid and not authorised) |

## 6. Recommended next experiment: X1, Tokyo 9:55 JST fixing / gotobi USD demand (USDJPY)
**Why this one** (and not more four-pair price patterns, which are now nearly all siblings in the registry):
- **A real, price-insensitive flow.** Japanese importers buy USD at the 9:55 Tokyo fixing, most heavily on gotobi settlement days (5th, 10th, … of the month). It is a benchmark-flow mechanism with a known source of demand, like the London fix.
  - **Family F24 is not in the known registry.**
  - Literature: Ito & Yamada (2017, JIMF), "Puzzles in the Tokyo fixing". It is cited from memory and **must be read before freezing**.
- **Power.** It recurs on about 245 days a year (about 60 of them gotobi days), so 2010–2024 gives about 3,600 events, or about 900 gotobi events. Assuming a 10-pip pre-fix hourly standard deviation, the MDE at t = 3 is about 0.6–1.3 pips. Compare N7, which needed 1,240 months.
- **P0-feasible.** USDJPY 0.01 = USD 1,000 notional, exactly at the cap, so it can only be held alone. A $12.50 stop allows about 180 pips.
  - The entry window (about 02:00–03:55 broker time) is outside the 00:00–02:00 settlement window, but this must be checked against the actual server timezone.
- **Commercial test.** About 245 events a year × ≥ 4 pips net ≈ 980 pips, roughly $65 a year at 0.01 lot. That alone does not reach $400 quickly; it would be one diversified component. The stage gate below kills it early if costs eat it, as they did for S003.

**Protocol (not frozen; needs your approval for item 3 of the data plan, plus item 1 for real costs):**
- **Stage 0, magnitudes only (no signed returns):**
  - Read the paper. Compute event counts, the pre-fix 15-minute volatility and real Tokyo-morning USDJPY spreads from ticks.
  - **PASS only if:** MDE ≤ 1.5 pips, and realistic round-trip cost ≤ 0.5 × the paper's reported pre-fix move.
  - If it fails, stop and record it. Do not tune.
- **Stage 1, if Stage 0 passes:**
  - Freeze one rule: long USDJPY from about 9:00 JST to the 9:55 fixing, on gotobi days only. There is one optional, pre-declared all-days comparison and no variants.
  - Develop on 2010–2019. Run a sealed validation on 2020–2022, then a sealed confirmation on 2023–24 USDJPY, which nobody has used.
  - Run it as one P0 account with base, stress and real costs.
- **Kill criteria:** after-cost mean ≤ 0 in validation; t < 3.0 overall; or the real-cost round trip ≥ the gross move.

If X1 fails Stage 0, the evidence says **stop strategy discovery** until gaps 1 and 2 are filled. Without them, no result here can become independently defensible.

## Files and reproduction
```powershell
$py = "C:\Users\joshp\ClipForgeAI\.venv\Scripts\python.exe"; cd C:\Users\joshp\Downloads\workspace-01a1fae7-9df0-745d-99b4-d6786a0e1f6a\trillzz_reconciliation_v14; & $py -I registry\build_registry_v14.py; & $py -I portfolio\shared_account_sim.py; & $py -I n7\n7_power_reclass.py; & $py -I data_plan\r01_guarded_scan.py; & $py -I provenance.py
```
