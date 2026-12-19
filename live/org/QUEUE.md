# Work queue — updated 2026-12-19 12:15 UTC (TB-EXEC-006 on top of TB-EXEC-005; lanes update their own items)

# | Owner | Item | Status
---|---|---|---
1 | Mirror | Publish PROJECT_STATE, org/, 4 decision logs, register, job status; TB-EXEC-005 and -006 | DONE 2026-12-15
2 | Mirror | Publish A13 execution evidence and audit package | DONE 2026-12-15 09:15 (A13/SUMMARY.txt, A13/ea_test_A13_audit.zip)
3 | Search A | Recover strongest previously positive after-cost strategies | CVM rebuilt 2015-24 (real but tiny, +$31/yr at 0.01 lot, 0% challenge pass); 7 candidates ranked, none qualifies (EVIDENCE/A/RANK_TBEXEC006_RESULT_20261215.md). Paused on usage limit
4 | Search A | B23 audit (clustering, PIT news, swap, delay, overlap, raw prices) | DONE 12-15: downgraded to shadow observation (EVIDENCE/A/B23_AUDIT_RESULT_20261215.md)
5 | Search A | First forward tick-cost export (read-only, Algo Trading off) | BLOCKED (12-19): MT5_TESTER has no 2026 ticks and no login; main MT5 is CVM only. A dropped the export; weekly forward run uses Dukascopy free bars instead (no tick spreads)
6 | Search B | Distinct short-duration FX strategies with executed backtests; exclude S17/S18/F8. Done 12-15: B28-B32 all NO-GO; date-cluster audit: FWD-B22/B23/B24 rest on 3-5 event dates (watch-only) | WAITING on A's tick table (item 5) for the B-NM5 re-price
7 | Search D | A13 validation (steps 1-9) + critical safety defects | AUDIT DELIVERED (A13/). Portable MT5_TESTER approved by owner 04:34; no D test has run there (its tester needs an account login; owner action). EA source v0.19 in cloud, v0.18 on laptop, neither tester-verified. 12-15 09:30 incident: main MT5 switched account, CVM unloaded, no trades
8 | Search C | Structural/behavioural/institutional FX mechanisms; report C24 status and X15 ownership | C24 not run (no tick table yet), X15 = C, run moved to 2026-12-22 06:00 UTC. Executed: C25 MOF flows, C26 SNB sight deposits, C27 Fed/ECB balance sheets: all REJECT (0/48). C28 USD funding stress (old M31) REJECT: crisis-dependent near-miss, and C28B on unused 1999-2009 data FAILS (+0.004 R, 2008 -36.8 R)
9 | All searches | Rank candidates on the five TB-EXEC-006 objectives separately | Search A ranked 7 FX candidates 12-15 04:30: none qualifies, all forward entries WATCH-ONLY
10 | Search A | Weekly forward shadow refresh | SCHEDULED 2026-12-19 12:00 UTC
