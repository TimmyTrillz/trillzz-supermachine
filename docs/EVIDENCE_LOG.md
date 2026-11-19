# Evidence log — new work must append here

| UTC date | Agent | Artifact or dataset SHA256 | Command / environment | Observed output | Gate | Limitations |
|---|---|---|---|---|---|---|
| 2026-11-19 | Scaffold | See PACKAGE_SHA256.txt | `python -m unittest discover -s tests -v` | offline synthetic guard tests | RESEARCH ONLY | No strategy source, tick data, MQL compile, broker input, or real trading |
| 2026-11-19 | Claude | main@3b0855b; inventory JSON `evidence/inventory_main_3b0855b_20261119.json` | `python3 -I research/evidence_inventory.py <git archive of 3b0855b>` (Python 3.13.18, Linux) | 15 files/38,998 B; 14/15 manifest OK; `.gitignore` MISSING; all 10 expected owner artifacts ABSENT; no data anywhere in container | G0 FAIL | Searches limited to repo + container filesystem |
| 2026-11-19 | Claude | `research/reported_claims_arithmetic.py` | `python3 -I research/reported_claims_arithmetic.py` | see `evidence/reported_claims_arithmetic_output.txt` (R21 cost $0.40/trade, mean $1.72/trade; R23 cost share 42.8%; GOLD02 win-rate CI [0.436,0.744]; 1/0.743389=1.34519) | DERIVED ONLY | Inputs are unverified REPORTED numbers; not a rerun |
| 2026-11-19 | Claude | tests/test_redteam_risk_offline.py, tests/test_research_tools.py | `python3 -m unittest discover -s tests -v` | Ran 33 tests, OK (expected failures=6); original 20 still pass | RESEARCH ONLY | 6 expectedFailure = confirmed defects RT1–RT6 in risk_offline.py (unmodified) |
| 2026-11-19 | Claude | GitHub API | list branches / list PRs | 1 branch (main), 0 PRs | n/a | No Codex work to review yet |
