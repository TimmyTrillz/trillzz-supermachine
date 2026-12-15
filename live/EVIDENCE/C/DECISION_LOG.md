# Search C: high-frequency untested edges — decision log

Date (UTC) | Candidate | Decision | Reason | Evidence
---|---|---|---|---
2026-12-12 | C10 liquidity shock + Asia session | REJECT | gross ~0 vs 0.12 R cost | thread-c/results/
2026-12-12 | C11 equity->FX intraday | REJECT | transmission within one bar | thread-c/results/
2026-12-12 | C12 vol-regime transition | REJECT | Holm 1.0; sign flips majors/crosses; shadow seed only | thread-c/results/
2026-12-12 | C13 daily fix USD | REJECT | 0.5 pip effect | thread-c/results/
2026-12-12 | C14 round numbers | REJECT | gross <= 0 | thread-c/results/
2026-12-12 | C15 limit-entry shock fade | REJECT | adverse selection | thread-c/results/
2026-12-12 | C16 currency strength | REJECT | look-ahead fixed; gross ~1 pip | thread-c/results/
2026-12-12 | C17 session persistence | REJECT | gross ~0 | thread-c/results/
2026-12-12 | C18 rate-change momentum | REJECT | D negative | thread-c/results/
2026-12-12 | C19 Hau-Rey rebalancing | REJECT | wrong sign | thread-c/results/
2026-12-12 | C20 news vs no-news | REJECT | inconsistent; shadow seed only | thread-c/results/
2026-12-12 | C21 gold->AUD/NZD/CAD | REJECT | catch-up negative in D | thread-c/results/
2026-12-12 | C22 cross-asset momentum | REJECT | D ~0; shadow seed only | thread-c/results/
2026-12-12 | Register | STOP parameter searches | see FX_MECHANISM_EXHAUSTION_REGISTER_20261212.md | thread-c/results/
2026-12-12 | C23 daily 2y differentials | REJECT | Holm 1.0; weekly mom +0.03 R | thread-c/results/C23_RESULT_20261212.md
2026-12-15 | C24 Tokyo pre-fix leg (register X15) | OPEN, not run | prereg PREREG_C24 (sha 06cdd430) + code/c24.py frozen; needs >= 5 trading days of hour-0 USDJPY/JPY-cross ticks from A's collector (started 2026-12-14); scheduled check 2026-12-21 10:00 UTC. C owns it; C to confirm status per TB-EXEC-005 | thread-c/PREREG_C24_*, thread-c/code/c24.py
