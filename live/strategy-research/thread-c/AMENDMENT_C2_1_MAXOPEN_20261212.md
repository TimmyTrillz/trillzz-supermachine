# Amendment C2-1 (2026-12-12 ~12:30 UTC, before any out-of-universe data exists)
Basis: dry run of the C2 combiner on the US13 SELECTION set only (already-seen data; results/C2_DRYRUN_US13_SELECTION_SET_*).
Finding: the shared challenge_sim.py counts every open trade at its stop when checking the $200 daily limit. With 5 open at
$37.50 ($187.50 worst-case floating), almost any realised loss breaches (dry-run breach 96%). This is a property of the
rules, not of returns.
Change: portfolio max open = floor($150 / risk), i.e. 4 at $37.50 and 6 at $25. The portfolio stream for G1-G4 uses the
$37.50 setting (max 4). G5 is scored at both settings. Nothing else changes.
Dry-run facts recorded honestly (selection set, NOT a verdict): K2+K3 mean +0.144 R (t 2.7) but the always-long control
made +0.172 R on US13, so on US13 the result is stock-market drift / survivorship, not an edge. Challenge pass within 365 days
was 1.6% at $25: ~48 trades/yr x 0.14 R is far too slow. C2 can only work if K1 adds many trades and the out-of-universe
edge clearly beats the control.
