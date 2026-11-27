---
name: trillzz-opus-duel-progress
description: "State of the TRILLZZ FX research: MT5 demo (MetaQuotes-Demo, GBP acct); 8 symbols exported 2010-24; ~28 hypotheses gated, all FAIL incl. multi-currency X1-X3; no profitable strategy"
metadata:
  node_type: memory
  type: project
  originSessionId: 179cea08-4644-4873-a3f2-48731fe2743b
  modified: 2026-11-20T15:57:39.705Z
---

State as of 2026-11-20 (model claude-opus-5-5):

**Strategy status**
- S001-S017 registered. Nothing is eligible for holdout.
- S011 is RESEARCH ONLY. S017 is REJECTED.
- S008 is REJECTED on corrected evidence. The original results are INVALID: v1's per-symbol `<=` overlap filter dropped one leg in 42 of 82 weeks. The corrected basket S008R lost -$124.59 against the invalid +$53.

**Engines**
- Engines v1-v8 are all preserved.
- v8 (src/fxlab/engine_v8.py) is the risk-policy layer:
  - causal admission;
  - lot-scaled P&L;
  - $25 aggregate stop-risk cap;
  - $50 daily / $150 overall stops on floating equity marked at bar extremes;
  - margin reporting;
  - alone-first then reject-all allocation.
- Tests: 80 pass plus 5 strict xfails. Three of these are v7 limitations: spread look-ahead, lot size ignored in P&L, close-only equity marks.

**Risk-policy scenarios**
- The $1,000 ceiling is INTERNAL. FundedNext has no fixed lot cap; its mandatory limits are 4% daily and 8% max loss, plus the funded-stage 3% risk rule. Stellar Lite leverage is NOT confirmed (the table is an image).
- The preregistered criteria select P0 ($1,000). P1 ($5k) is an owner-decision exception: it fails only the worst 15-min move on a full book ($67.50 > $50). P2 ($10k) fails the 5% shock test.
- At 0.01 lot, P1 = P2 for every strategy. No valid strategy is profitable after costs under any ceiling.

**Feasibility and errata**
- "$64/yr" is volatility, not profit.
- "About 6 yrs to $400" holds only under P0. Under P1/P2 it is 2.5-3.7 yrs at Sharpe 1.
- The $12.50 (0.25%) per-trade budget, not the ceiling, is the main brake.

**Owner decisions**
- Resolved 2026-11-20: P0 is the baseline and P1 is research-only; the rate-data download was approved and done.
- Still open: whether the $12.50 per-trade budget is permanent; the actual account region, programme and platform symbol specification.

**Batch 4 (2026-11-20, owner-authorised):**
- Free official rate data was downloaded with server-side end dates (rates to 2024-12-31, H.10 FX to 2022-09-30) into external_data/raw/.
- S018 / H-RD (rate-differential change drift) was REJECTED: 4 of 5 gates failed; 5-day t was -0.45.
- Owner decision: P0 stays the baseline; P1 is research/simulation only. The stress test shows a 5% gap on any book above $1,000 breaches the $50 daily stop, so P1 is not deployable.
- Stellar Lite leverage is unconfirmed (image-only table); 1:30 is assumed.
- Carry level (AUD/NZD) looked positive only as a secondary diagnostic. It would need its own preregistration and broker swaps.

**Batch 5 (S019 equally weighted 4-currency carry vs USD, monthly, 3-business-day lag):** RESEARCH ONLY.
- Theoretical return +3.44%/yr (Holm p 0.0247; fails the project-wide 0.0026 threshold).
- No value beyond USD exposure (p 0.31). The executable proxy is not significant, and it is negative under the 0.5 pip/night swap.
- FundedNext publishes no swap history.
- P0 can't hold the basket; under P1, stops are hit in 56-70% of positions.
- No strategy file was created. Scripts: carry_study_v10.py, carry_pit_audit.py.

**v11 (2026-11-20):**
- The referee found that S019 account dollars wrongly scaled equal-dollar % returns. The fixed 0.01-lot truth (2000-2022, unstopped): +$75.04/yr theoretical, S1 +$24.58, S3 -$66.09; worst -$511.79 (2008-09-30..10-31); notional above $5,000 in 13 months.
- fxlab/carry_accounting.py refuses the bad scaling, and a test guards it.
- Official FundedNext symbols-and-conditions page: Stellar Lite 1:100, $7 per side. The commission lot basis is unstated (likely $0.14 per 0.01 round trip).
- Dukascopy terms forbid automated download, so it was NOT used.
- HistData: 52-month sample, embargo guard <= 2024-11, raw ticks kept local only. (v11 said NY local time; corrected in v12, see below.)
- Gross edge of the frozen strategies is about $0. The commission basis is the biggest cost unknown.
- Next hypotheses: H1 weekend-reopen liquidity reversal is the most testable; nothing is registered.

**v12 (2026-11-20):**
- Five old carry pages bannered SUPERSEDED (src/supersede_v12.py); originals archived, hashes match CHECKPOINT_V10.
- A per-day timezone audit (src/tz_audit_v12.py) shows HistData 2019-24 stamps follow EU-DST dates: EU_DST fits 935/935 pair-days, NY_LOCAL fails all 54 mismatch days. 2018 files are NY local. Convention HISTDATA_V12 is in fxlab/ticks.py; the default is still NY_LOCAL so v11 reproduces.
- The v11 Sunday quotes were a conversion artefact (30,830 to 0). Impact on 2023-24 costs is at most $2.10.
- Four EURUSD audit months were added (2023-03/10, 2024-03/10).
- The weekend-reopen power gate (sealed sha b4898025) FAILED:
  - G2: large gaps need 11.1 pips gross vs a 4.9 ceiling, and the MDE alone (6.7) exceeds the ceiling;
  - G3b: 21% of windows touch provider gaps.
- Consequences: no extension download, no H1 frozen, no returns inspected.
- Recommended next mechanism: S004 month-end equity-hedge rebalancing, which needs owner approval for free equity-index data.
- Tests: 118 passed + 5 xfailed.

**Batch 6 (2026-11-20, S004 Melvin-Prins month-end equity hedging):**
- The 2013 ECB draft was read in full via the local stdlib PDF extractor src/tools/pdf_text_stdlib.py. The published 2015 JFM version is paywalled.
- Paper's finding: panel slope -0.0142, i.e. a 10% relative equity move gives 14 bps (about 15 pips EURUSD) over 15:00-16:00 London.
- Free daily equity data exists for USD only (FRED SP500/NASDAQCOM). EUR comes as ECB monthly averages, AUD as RBA month-end values, and GBP/NZD have none.
- The power gate (sealed sha 19229553) FAILED on Q1 (24 months < 60) and Q3 (equity data). Cost is NOT the blocker.
- Stopped before any returns. S004 stays BLOCKED_DATA; its Batch-1 stub is unchanged.
- Incident: an ECB probe without endPeriod showed 2026-10 monthly-average equity values. It is disclosed; guard_url now refuses unbounded URLs.
- Tests: 126 passed + 5 xfailed.
- Next action: an owner protocol decision on using pre-2023 HistData (2018-22) as a separately sealed sample.

**Batch 7 (2026-11-20, owner approved 2018-22 HistData as additional development data, not a holdout):**
- Equity data:
  - FRED Nasdaq country indices exist (NQEURO/NQGB/NQAU/NQNZ) but are USD-denominated, carry "Pre-Approval Required" and have no stated close times.
  - FRED SP500 is restricted beyond personal use.
  - Result: S004 stays BLOCKED_DATA, and the search has stopped.
- Power over 84 months, using OECD monthly equity dispersion: median relative move 1.3-2.2%; expected net per trade EUR +0.3, GBP +0.7, AUD -1.6, NZD -0.9 pips; panel t ~1.35 vs 3.34 needed.
- No FX downloaded: 20 of the 240 needed pair-months are cached; 220 (about 3.2 GB) were skipped.
- FOMC clock test confirms HISTDATA_V12: 2018 NY local; 2019 and 2021 EU; 2022 weaker. The autumn 2018-22 mismatch weeks are unverified.
- Horizon finding: costs are 23-39% of an hourly move but 1-3% of a weekly one.
- Ranked next steps: (0) the owner reads the platform specification; (1) currency value (PPP), probably underpowered; (2) a volatility overlay as a risk study.
- Tests: 132 passed + 5 xfailed.

**Batch 8 (2026-11-20, owner approved ONE bounded value gate):**
- MSSS accepted version read (open access, City repo): 22 currencies, 5y RER change, ~1-year predictability, Sharpe 0.44-0.51. The fundamental-adjusted version is not point-in-time.
- BIS REER is a revised index. OECD PPP returned 403 and FRED OECD CPI 404; neither was bypassed.
- Power was preregistered (sha fff50a0a): best expected t 1.9 vs 3.66 required (alpha 0.05/21, 80% power); the four pairs give m_eff 1.35.
- Account: the $12.50 stop is hit ~88% within 3 months; S3 swaps exceed $12.50 after ~8 months.
- Verdict B (also C). No returns, strategy or ID.
- Recommended stopping low-powered macro discovery pending broker specs, a broader universe or better data.
- Tests: 138 passed + 5 xfailed.

**Execution-readiness milestone (2026-11-21; owner stopped slow macro discovery):**
- src/fxlab/broker_spec.py is read-only and offline. Its categories are A_OFFICIAL / B_SERVER / C_THIRD / D_ASSUMPTION.
- Resolve modes:
  - actual = B only, raising UnknownSpec otherwise;
  - research = B > A > C > D;
  - conservative = B, else the most adverse of A, C and D.
- Spec files live in config/broker_specs. The CLI is src/import_broker_spec.py (MT4/MT5 spec text or CSV).
- src/fxlab/execution_readiness.py checks: min-lot feasibility, costs, triple-swap schedule, gaps, floating DD, margin, aggregate.
- FundedNext pages were re-read on 2026-11-21. Eight conflicts were reconciled to the stricter reading: 2 vs 5 min days, equity vs balance floor, triple-swap wording, commission basis, EA platform scope, leverage image unreadable, swaps in limits vs 3% rule, add-on sizes.
- Server facts: 0/80 (B), so every actual-mode check is BLOCKED_UNKNOWN.
- Tests: 154 passed + 5 xfailed.

**Owner clarification (2026-11-21/24):**
- The owner has NOT bought a FundedNext account; they run a $5,000 MT5 DEMO. Never ask for FundedNext credentials, and never treat missing FN server facts as a research blocker.
- broker_spec_v2.py categories:
  - A_FN_OFFICIAL;
  - B_FN_SERVER (unavailable; guard requires a FundedNext non-demo source);
  - C_OWNER_DEMO (alias C_OWNER_MT5_DEMO);
  - D_THIRD_PARTY;
  - E_ASSUMPTION.
- Views: fundednext_actual / demo_actual / research (the research view is most adverse; swaps normalised to pips).
- Demo specs from 15 iPhone screenshots (DEMO_SPECIFICATIONS.json) were validated image by image and imported as C:
  - swaps are in POINTS with Wed x3 (AUD long +6.3 / short -14.8 pts);
  - stops level 0; min/step 0.01; FOK (NZD also IOC);
  - commission, leverage and server name are UNKNOWN.
- mql5/ holds SpecExport, AccountReport and HistoryExport (hard cutoff 2024-12-31), plus RiskTests with Python-generated vectors (53 cases).
  - All compile 0/0 via "C:\Program Files\MetaTrader 5\MetaEditor64.exe" /compile; they have not been run on the terminal.
  - Never write into the MT5 data folder; the owner copies the files.
- Tests: 171 passed + 5 xfailed.
- Next: the owner runs RiskTests and SpecExport; history export only on owner approval; then gate up to 3 distinct mechanisms (daily-to-weekly horizon).

**MT5 history round (2026-11-24, owner approved a read-only history export to 2024-12-31):**
- How scripts run: terminal64.exe /config:config/mt5/run_<script>.ini ([StartUp] Script=TRILLZZ_OPUS\<name>, ShutdownTerminal=1), using the saved demo login.
  - Scripts write only to MQL5\Files\TRILLZZ_OPUS.
  - Never open other projects' TRZ_* files in MQL5\Files.
  - Never copy the account number or IP from the terminal journal.
- Results:
  - RiskTests 53/53.
  - SpecExport: MetaQuotes-Demo, GBP account, 1:100, stop-out 30%; 64/64 fields match the screenshots.
  - No demo deals, so commission is UNKNOWN.
- Data:
  - The project's DATA candles are byte-identical to MetaQuotes-Demo M15.
  - Server: M15/H1/D1 for 2010-2024; M1 returned 0; ticks from 2012.
  - Full export: 60 chunks, 1,487,450 bars, clean.
  - Clock is UTC+2/+3 EU from 2015; the 2010-14 convention differs and is unverified.
  - MqlRates.spread is unusable (often 0).
- Gates (sealed 9aa7ad18):
  - G1 weekend 10y: 7.7 vs 5.8 pips;
  - G2 Tokyo fix: cost exceeds the ceiling;
  - G3 weekly dollar reversal: Sharpe 0.152 vs 0.15.
  - All FAIL.
- Next: a broader universe (needs approval) and the real account's cost basis.
- Tests: 180 passed + 5 xfailed.

**Multi-currency round (2026-11-26):**
- MT5 had been occupied by another session's terminal; the owner closed it. The terminal auto-updated to build 6331 at the first /config launch, and LiveUpdate relaunched it with the same startup file. The runs worked.
- New symbols USDJPY, USDCHF, USDCAD, EURGBP: pilot and full 2010-24 M15 export are clean (about 372k bars each, 0 records after 2024). EURGBP is triangular-consistent (median < 2 bp).
- Currency audit v1.01: 8/8 PASS; the demo is £5,000 GBP; the risk model stays USD.
- Gates (sealed 8134f2b8):
  - X1 USDJPY Tokyo fix: 4.46 vs 2.41 pips, cost 3.28 alone over the ceiling; FAIL even with zero commission;
  - X2 G7 carry: FAIL (data);
  - X3 safe-haven: FAIL (data).
  - EURJPY not added.
- Scripts: src/mt5_expanded_gates.py, src/make_multi_currency_deliverables.py. Tests: 192 passed + 5 xfailed.
- Open owner items: confirm USD vs GBP target; commission basis; MODEL_ID /status row.

**Latest handoff:** HANDOFF_TRILLZZ_TRUE_OPUS_MULTI_CURRENCY_20261126.zip (330 files; raw MT5 chunks excluded; verified from a clean copy).

**Why:** an independent referee runs the real engine and hunts for hidden mutations, leakage and post-hoc tuning. The user forbids silent risk-limit changes and cosmetic strategies.

**How to apply:**
1. Never overwrite engines, frozen files or registers. Ledgers are append-only.
2. Preregister criteria before running replays.
3. Keep a criterion that fails as written, and report the trade-off instead.
4. Disclose any post-seal amendment (e.g. RA1/RA2).
5. Never open 2025+ data, and never download without approval.
