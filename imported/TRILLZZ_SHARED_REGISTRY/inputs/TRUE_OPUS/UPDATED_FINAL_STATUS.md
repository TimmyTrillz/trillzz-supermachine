# Updated final status (after the execution-readiness infrastructure milestone)

Date: 2026-11-21. Model: claude-opus-5-5 (system-stated; the user's `/status` row in MODEL_ID.md is still blank).

The previous version is in `outputs/archive_pre_execution_readiness/UPDATED_FINAL_STATUS.md`.

## Research decisions (unchanged; all findings preserved)
| Status | IDs |
|---|---|
| Eligible for funded execution or the final holdout | **none** |
| RESEARCH ONLY | S011, S019 |
| REJECTED | S001-S003, S005-S010, S012, S013, S017, S018. S008's original results are INVALID |
| BLOCKED_DATA | S004, S014, S015, S016 |
| BLOCKED (power/feasibility gate) | H1 weekend reopen; currency value (batch 8, verdict B and C) |

**Slow macro-strategy discovery is stopped** (owner decision). No new strategy batch was started.

## This milestone: broker specification and execution readiness
1. **Specification layer**:
   - `src/fxlab/broker_spec.py` is a read-only, offline import and validation tool. It handles transcribed CSVs and
     copied MT4/MT5 Specification text.
   - It has 4 evidence categories, and the category is always explicit:
     - **A** official published;
     - **B** actual FundedNext server;
     - **C** demo or third-party;
     - **D** conservative assumption.
   - **ACTUAL mode uses B only and never substitutes** A, C or D (tested).
   - CONSERVATIVE mode takes the **most adverse** available value, never the most favourable.
2. **Execution checks** (`src/fxlab/execution_readiness.py`; 16 deterministic tests): minimum-lot feasibility,
   round-trip costs, a swap schedule with a triple day, gaps through stops, floating drawdown against $50 and $150,
   margin and notional against P0/P1, and aggregate $25.
3. **Evidence:**
   - 8 official FundedNext pages re-read on 2026-11-21 (ACCOUNT_RULES_EVIDENCE.md).
   - **8 conflicts listed and reconciled to the stricter reading:**
     - 5 vs 2 minimum days;
     - equity vs balance floor;
     - triple-swap wording;
     - commission basis;
     - EA platform scope;
     - leverage table unreadable;
     - swaps in loss limits but not the 3% rule (different metrics, not a contradiction);
     - add-on account sizes missing from the size table (irrelevant at $5,000).
4. **Result today:**
   - **0 of 80 required server facts (B) exist.** Every actual-mode check is **BLOCKED_UNKNOWN**.
   - Conservative research results at 0.01 lot:
     - round-trip cost $0.34-0.40;
     - largest stop inside $12.50 about 121 pips;
     - EURUSD and GBPUSD exceed the P0 $1,000 notional;
     - a 100-pip gap past a stop breaches $12.50, and a 1,000-pip gap breaches $50 daily.
5. **Tests:** 154 passed (the 138 earlier tests unchanged, plus 16 new), 5 expected failures.

## Precise remaining blockers to future strategy testing
1. **Actual server specification (B)** for the four pairs: minimum lot and step, stops level, swap long/short with
   unit and triple day, commission basis, leverage, stop-out. **Owner action**; no trade needed.
2. **Commission lot basis:** $0.07 vs $0.14 per 0.01-lot round trip.
3. **Actual swaps:** they decide whether any multi-day hold is viable.
4. **Platform and region:** US clients get Match-Trader only, where no EA is allowed.
5. **Account-rule conflicts** needing the owner's account facts: purchase date (2 vs 5 days); equity vs balance floor.
6. **No strategy has passed the research gates.** Execution readiness removes cost uncertainty; it does not create an
   edge.
7. **P0 notional:** it admits a single 0.01-lot AUDUSD or NZDUSD position only.

## Standing constraints (unchanged)
- **Risk limits:** P0 ($1,000) is the baseline; P1 is research only. $12.50 / $25 / $50 / $150.
- **Data and trading:** no live trades, purchases, EA deployment, broker connection, or 2025-26 data access.

## Update 2026-11-24: owner account clarification and demo specification import
- **Account facts:**
  - The owner has **not** purchased a FundedNext account; FundedNext server facts (B) stay UNKNOWN, which is no
    longer treated as a research blocker.
  - The owner runs a $5,000 **MT5 demo**.
- **Readiness model v2** (`src/fxlab/broker_spec_v2.py`; v1 preserved): categories A FundedNext published, B
  FundedNext server, C owner demo, D third-party data, E assumptions. It has three views:
  - FundedNext actual: BLOCKED, as expected;
  - demo: **PARTIAL** (spreads, commission and leverage unknown);
  - research: READY, using conservative values.
- **Demo import:** the owner's 15 screenshots were validated one by one against `DEMO_SPECIFICATIONS.json`, and 81
  records were imported as C (`outputs/DEMO_SPEC_IMPORT_REPORT.md`).
  - **Swaps are in points** (10 points = 1 pip), with a Wednesday ×3 rollover.
  - Commission, leverage and server name are **not** invented.
- **MQL5 read-only tooling** (`mql5/`): SpecExport, AccountReport, HistoryExport (hard 2024-12-31 cutoff), and
  RiskTests with the Python-generated vectors.
  - **0 errors, 0 warnings** with the local MetaEditor.
  - **Not yet run** on the terminal.
  - No order calls exist (tested).
- **Tests:** 171 passed, 5 expected failures.
- **Unchanged:** every earlier strategy decision. **No strategy has shown positive expectancy after costs.**

## Update 2026-11-24 (later): MT5 terminal validation, history export, next gates
- **Terminal runs, actually executed in MT5 build 6327 on MetaQuotes-Demo** (startup-file runs; no EA; 0 positions or
  orders):
  - RiskTests: **53/53 pass** (MQL5 = Python).
  - SpecExport: account currency **GBP**, leverage 1:100, stop-out 30%; **64/64 fields match the screenshots**.
  - AccountReport: no demo deals, so **commission is UNKNOWN**.
- **Project data provenance:** the development candles (2022-10..2024-12) are **identical** to MetaQuotes-Demo M15
  bars.
- **History:**
  - M15/H1/D1 available for every year 2010-2024. M1 returned 0 bars. Ticks from 2012.
  - Full guarded export: 60 chunks, 1,487,450 bars, 0 records after 2024. No duplicates or OHLC errors.
  - Server clock UTC+2/+3 (EU rule) **from 2015**. **2010-2014 convention differs and is unverified.**
  - Bar spread field unusable for costs (often zero).
- **Next three gates** (sealed `9aa7ad18…`), using no returns:
  - G1 weekend reopen, 10 years: needs 7.7 vs 5.8 pips allowed;
  - G2 Tokyo fix: cost alone exceeds the allowance;
  - G3 weekly dollar reversal: Sharpe 0.152 vs 0.15 (marginal).
  - **All FAIL. No strategy built.**
- **Next highest-value step:** a broader currency universe (needs approval), and the real account's cost basis.
- **Tests:** 180 passed, 5 expected failures.

## Update 2026-11-26: controlled multi-currency expansion (USDJPY, USDCHF, USDCAD, EURGBP)
- **Currency safety** (`outputs/DEMO_GBP_USD_CURRENCY_AUDIT.md`): the demo is a **£5,000 GBP** account; profit maths
  pass on all 8 symbols at 1%. Risk limits stay in **USD** ($12.50 / $25 / $50 / $150). Conversion uses only historical
  own-close rates and fails closed.
- **Terminal runs, actually executed** (the owner closed MT5; the terminal auto-updated to build 6331 first):
  - Pilot (4 months per symbol, plus USDJPY and EURGBP ticks for 13-17 May 2024): clean.
  - Full export 2010-2024: 60 files, about 372k bars per symbol, **0 records after 2024**, no duplicates or OHLC errors.
    EURGBP matches EURUSD / GBPUSD within about 1 bp (median). Clock is the same as the original four (resolved from 2015).
- **Gates** (sealed `8134f2b8…` on 2026-11-24, before any new-symbol number):
  - X1 Tokyo fix in USDJPY: needs 4.46 vs 2.41 pips allowed; **cost alone (3.28) exceeds the allowance**. Still fails
    with zero commission. **FAIL.**
  - X2 G7 carry: **FAIL (data)**, no historical financing series.
  - X3 safe-haven rotation: **FAIL (data)**, no licensed equity-stress series.
  - EURJPY not added (only planned if a gate passed). **No strategy built.**
- **Deliverables:** DEMO_GBP_USD_CURRENCY_AUDIT.md, MULTI_CURRENCY_SYMBOL_SPECIFICATIONS.csv,
  NEW_SYMBOL_DATA_AVAILABILITY.csv, MULTI_CURRENCY_DATA_QUALITY.md, EXPANDED_UNIVERSE_POWER_GATES.md,
  EXPANDED_UNIVERSE_RESEARCH_RESULTS.csv, MULTI_CURRENCY_BEGINNER_DASHBOARD.html.
- **Overall:** about 28 hypotheses gated or tested; **none shows positive expectancy after costs.** Statuses unchanged
  (S011 and S019 RESEARCH ONLY; S004 BLOCKED_DATA; S017, S018 and the weekend hypothesis REJECTED or BLOCKED; S008's
  original results INVALIDATED).
- **Tests:** 192 passed, 5 expected failures.
