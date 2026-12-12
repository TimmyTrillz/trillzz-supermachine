---
name: forward-shadow
description: Shadow forward-test harness (no orders) for near-miss strategies; read before scoring candidates live
---
- Prereg: /mnt/project-files/strategy-research/PREREG_FORWARD_SHADOW_20261212.md (sha 3b3ba1d6...). Forward bars start 2026-12-14; 2025-01-01..2026-12-13 is warm-up only, never scored.
- Code: /mnt/project-files/strategy-research/shared/forward/forward.py. Input folder of SYMBOL.csv (date,open,high,low,close,volume). Writes FORWARD_LEDGER.csv + FORWARD_REPORT.md. Usage: python forward.py <data_dir> --start 2026-12-14
- Candidates: FWD-A1 US13 long Donchian N100, 3 ATR stop + 3 ATR trail, max 2 open, $37.50 (thread A). FWD-A2 same on CRYPTO4 (thread A). FWD-B1 PEAD gap>1.5 ATR & vol>3x median, follow, 10-day hold, 2 ATR stop (thread B).
- 2026-12-12 12:50: FWD-A2 (crypto) DROPPED by AMENDMENT_5_FORWARD_DROP_CRYPTO.md (owner: no crypto until 1-2 bots are live). Tracker now runs A1 + B1 only.
- Gate: >=30 forward trades, mean R > 0 and t >= 1.5, then score with shared/challenge_sim.py.
- Mechanics check on 2022-24 (already-viewed V data): A1 34 trades +0.155 R, A2 30 trades -0.025 R, B1 41 trades +0.091 R. Mechanics only, not evidence.
- Data refresh (built 2026-12-12): laptop script C:\Users\joshp\trillzz-shared\scripts\refresh_forward_data.py writes data\forward_daily\SYMBOL.csv (Binance klines for CRYPTO4; Yahoo/yfinance adjusted daily for US13 + JPM XOM JNJ PG extras) + MANIFEST.csv with sha256, and a dated copy in snapshots\YYYYMMDD\. Stooq fallback is behind a browser check (don't bypass); if Yahoo fails, last good file is kept. Not scheduled on the laptop; thread A runs it weekly via Remote Control then stages and runs forward.py.
- First pipeline run 2026-12-12 (data to 2026-12-11): 0 forward trades, as expected. Never run forward.py with --start before 2026-12-14: 2025-26 is the sealed holdout.
