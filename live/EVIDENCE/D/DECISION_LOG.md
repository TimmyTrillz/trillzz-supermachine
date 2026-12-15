# Search D: combined portfolio and bot engineering — decision log

Filled 2026-12-15 01:40 UTC by the mirror thread from Search D's own result files and memory/search-d-portfolio.md.
Search D will append new rows itself (A13 audit rows are pending from Search D under TB-EXEC-005). Paper/tester only; no live orders.

Date (UTC) | Item | Decision | Reason | Evidence
---|---|---|---|---
2026-12-12 | D1 portfolio K1+E1+K2+K3 ($37.50, max 4) | REJECTED | OOS 2022-24 +0.17 R, 6.9 trades/mo, 365-day pass 8%; K3 is drift (always-long control alone passes more) | thread-d/PREREG_D1_PORTFOLIO_20261212.md (sha 1f3ea8e2), thread-d/D1_D2_RESULT_20261212.md, results/D1_scores.csv
2026-12-12 | D2 sizing rules (12 rules) | REJECTED | breach ~0% under guard, best 1-yr pass ~23% base / ~11% stress, expected net after fee negative; sizing can't fix a slow stream | thread-d/PREREG_D2_SIZING_20261212.md (sha fb543d7d), results/D2_sizing.csv
2026-12-12 | TB-EXEC-002 report: D1 bot vs control | REJECTED (combination hides drift) | D1 11.5% 1-yr pass vs always-long control 16.7%; 14-day payout 0% for all | results/D_REPORT_TBEXEC002.csv
2026-12-12 | Keep-alive / maintenance trades | KEPT as engine feature | removes inactivity fails at <$1/yr, no pass gain | results/D4_MAINTENANCE.csv, D3_D4_RESULT_20261212.md
2026-12-12 | Stock components (K1/E1/K2/K3) | DROPPED | owner forex-only rule 13:41 | memory/search-d-portfolio.md
2026-12-12 | D3 reconcile on shared sim v4 (10 seeds) | RECORDED | A best near-miss 6.5% vs D1 11.4% vs control 17.4%; report multi-seed | results/D3_SEEDS_v4.csv, D3_RECONCILE_*.csv
2026-12-12 | Paper EA v0.11 -> v0.14 (dedupe, atomic state, guards, fail-closed, exposure caps) | BUILT, tester only | v0.12 tester run found 5 defects, fixed in v0.13; v0.14 adds fail-closed and caps. Algo Trading kept off | memory/search-d-portfolio.md; shared/ea/, shared/risk_engine/
2026-12-12 | D5 forward-candidate reconciliation | RECORDED | engine takes 55-85% of each shadow candidate's signals; B22 bot subset -0.10 R; B24/C22 one-bet sizing | thread-d/D5_FORWARD_RECONCILE_20261212.md, results/D5_FORWARD_RECONCILE.csv
2026-12-15 | A13 tester evidence recovery | OPEN (TB-EXEC-005, Search D owns) | hashes, Run 2-5 coverage, F1-F5 reconciliation, SUMMARY.txt + ea_test_A13_audit.zip pending | DIRECTIVES/TB-EXEC-005.md
2026-12-15 | A13 audit: hashes, Run 2-5 coverage, F1-F5 vs signal ids | DONE (paper/tester) | A13 = v0.13 logic; ids reconcile exactly in all 5 A13 runs, 0 duplicates; F1-F5 fixed; A's Run 2 completed 12 Dec 22:02 but output never saved; D13R R2 rerun stopped at 13 Dec 2024 (Algo switched on for CVM); Run 5 manual-state R5A/B/C/E done, R5D invalid | A13/SUMMARY.txt, A13/ea_test_A13_audit.zip (sha 36d545b1)
2026-12-15 | Persistence defects: corrupt/missing state, lost pending queue, unrecorded acted id | FIXED in source, final v0.18 (sha 33bbe62e), compiled 0 errors; NOT tester-verified | R5C balance 0, R5D fail-open by code, R5E 8 pending lost, R2 one id missing from acted.csv | shared/ea (v0.16 sha 8542897a), archive v0.14/v0.15
2026-12-15 | Main laptop MT5 for tester runs | STOPPED (owner "CVM only") | tester launches unloaded the CVM demo bot; further tests need a portable MT5 copy (owner OK pending) | A13/SUMMARY.txt
