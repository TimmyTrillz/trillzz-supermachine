# A13 execution evidence and audit package

Status 2026-12-15 09:15 UTC: DELIVERED by Search D (TB-EXEC-005 steps 1-9, scope cut by TB-EXEC-006). Paper/tester only: no orders, no live account, no 2025-26 data.
- SUMMARY.txt: audit summary (processes, preserved originals, hashes, Runs 2-5, signal-id reconciliation, defects, fixes).
- ea_test_A13_audit.zip (+ .sha256) and EVIDENCE_SHA256.txt: evidence package. Cloud source: strategy-research/thread-d/a13_audit/.
Key findings: A13 = EA v0.13 logic; signal ids reconcile exactly in all 5 A13 runs with 0 duplicates; F1-F5 fixed. A's Run 2 completed 12 Dec 22:02 but its output was never saved; D's R2 rerun reached 13 Dec 2024 (~95%) before it stopped when Algo Trading was switched on for the owner's CVM bot. Run 5 manual-state cases R5A/B/C/E done, R5D invalid (tester delivered no seed files). Persistence defects (corrupt/missing state, lost pending queue, unrecorded acted id) fixed in source, current EA v0.18 (sha 33bbe62e), compiled with 0 errors, NOT yet tester-verified.
Blocker: owner rule "CVM only" reserves the main laptop MT5 for the CVM demo bot; further tester runs need a separate portable MT5 copy (owner decision pending).
