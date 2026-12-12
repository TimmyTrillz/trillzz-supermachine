# Search A: simulator audit and trend/carry: decision log
Rejected and abandoned rows are never deleted. Times are UTC, 2026-12-12 unless stated.

Date (UTC) | Item | Decision | Reason | Evidence (paths under strategy-research/)
---|---|---|---|---
2026-12-12 | Batches 1-5 ($25): daily FX/silver/index grids, pooled baskets, COT positioning, walk-forward top-backtest, US events (~21k variants) | NO-GO | 0 variants validated after BH correction; gross edge ~0 | search/LEDGER_BATCH1..5*, memory strategy-learnings.md
2026-12-12 | Batch 6 crypto daily grid | NO-GO | 0 discovery passers | search/LEDGER_BATCH6_CRYPTO.csv
2026-12-12 | Batch 7 BTC lead-lag for FX/indices | NO-GO | 1 D-passer, failed V | search/LEDGER_BATCH7_CRYPTO_LEADLAG.csv
2026-12-12 | Batch 8 new MT5 symbols (33,234 variants); EURJPY long-Monday survivor | REJECTED (artefact) | Weekly-open BID depressed by hidden spreads; 0.000 R when entering at 01:00/03:00 UTC | search/LEDGER_BATCH8_NEWSYMBOLS.csv, search/b8_shift.py
2026-12-12 | Batch 9 US13 earnings-gap/PEAD, weekly reversal | NO-GO (PEAD lead handed to B) | 4 D-passers, 0 validated; PEAD n too small | search/LEDGER_BATCH9_STOCK_EVENTS.csv
2026-12-12 | Batch 10 FX carry ($25) | NO-GO (untestable) | Wide monthly stops size-infeasible at 0.01-lot minimum | search/LEDGER_BATCH10*
2026-12-12 | Batches 11-13 trend at $37.50 (T1/T2, X1-X3, trailing exits; 8,328 variants) | NO-GO | 0 validated; US13 long trend positive but n small and survivorship-biased | search/LEDGER_BATCH11..13*
2026-12-12 | Batch 14 gold/silver pullback, tight stops (540) | NO-GO | 0 D-passers; gross ~+0.08 R eaten by costs + long swap | search/LEDGER_BATCH14_METALS_PULLBACK.csv, PREREG_BATCH14 (sha 475154e3)
2026-12-12 | Batch 15 US trend on out-of-universe stocks | HOLD (not run) | Waiting for B's US stock export; stocks status pending owner | PREREG_BATCH15_US_TREND_OOU.md (sha e7e265fb), search/search_b15.py
2026-12-12 | Batch 16 crypto trend on 12 unseen coins | NO-GO; crypto ABANDONED per owner rule 12:48 | +0.35 R but always-long control +0.20 R; difference t 1.1 < 2 | search/LEDGER_BATCH16_CRYPTO_OOU.csv, PREREG_BATCH16 (sha 20455681)
2026-12-12 | Batch 17 weekly FX carry/momentum/value composite (30) | NO-GO | All -0.02..-0.06 R net in D and V; gross ~0 | search/LEDGER_BATCH17_FX_XS.csv, PREREG_BATCH17 (sha 6845277e)
2026-12-12 | Forward shadow FWD-A2 (crypto) | ABANDONED before any forward bar | Owner no-crypto rule | AMENDMENT_5_FORWARD_DROP_CRYPTO.md
2026-12-12 12:45 | challenge_sim v1 | SUPERSEDED (kept in shared/archive/) | Outside review: 6 issues (stop-for-all breach, no netting, inactivity as breach, bootstrap overlaps, no floating, no exit cutoff) | shared/SIM_AUDIT_V2_20261212.md
2026-12-12 13:30 | challenge_sim v2 | SUPERSEDED (kept, sha 7485c52b) | TB04 probes 1-5 failed: reward clock, no independent schedule, MAE ignored, trading-day rule, reward timestamps | shared/archive/challenge_sim_v2_20261212.py, REVIEW/TB04
2026-12-12 13:30 | challenge_sim v3 | CURRENT | All 5 TB04 probes fixed and pinned as tests (20 tests); 3 reward options; Wilson CIs | shared/challenge_sim.py, shared/test_challenge_sim.py, shared/SIM_AUDIT_V3_20261212.md
2026-12-12 13:30 | Monday-exclusion check, lane A | NO DEFECT | Bar counts by weekday equal for FX; US stock Mondays 329 vs ~360 = real US Monday holidays; no weekday filter in loaders, sim or tracker | search/monday_audit.py output in SIM_AUDIT_V3
2026-12-12 13:35 | challenge_sim v3 | SUPERSEDED (kept, sha 2143cfaf) | ChatGPT TB04-V3: V3-01 duplicate profitable-day counting; V3-02 lifetime MAE applied at entry (future excursions in past states) | shared/archive/challenge_sim_v3_20261212.py, REVIEW/TB04
2026-12-12 13:35 | challenge_sim v4 | CURRENT | V3-01 and V3-02 fixed; timed observations; stress bound separate; censoring reported; bootstrap obs-shift bug found and fixed; strict/exempt/maintenance scenarios; 30 tests pass | shared/challenge_sim.py, shared/test_challenge_sim.py, shared/SIM_AUDIT_V4_20261212.md
2026-12-12 13:35 | Near-miss rescore V4 (11 candidates x 4 inactivity scenarios x $25/$37.50 x 1y/3y, n=300) | NO candidate validated; zero deployment candidates | Reproduces ChatGPT register (24/300, 154/300, 113/300; 1y best 20 vs 19). 1-year strict best 20/300; first reward eligible <=14d 0/300 everywhere. Weekly momentum max5 3y: observed breach 15% vs stress bound 45% | shared/NEARMISS_CHALLENGE_SCORES_V4.csv, NEARMISS_V4_START_LEVEL_OUTCOMES.csv.gz, NEARMISS_V4_TRADE_LEDGERS.csv.gz, search/nearmiss_v4*.py
