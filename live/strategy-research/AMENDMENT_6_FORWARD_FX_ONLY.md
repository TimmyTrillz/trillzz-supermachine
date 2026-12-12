# AMENDMENT 6 to PREREG_FORWARD_SHADOW_20261212 (2026-12-12 15:40 UTC): forward tracker becomes FX only

Reason: owner rule 2026-12-12 13:41 "forex only". Changes (no forward bar has been scored yet; first scored bar 2026-12-14):
1. RETIRED before any forward bar: FWD-A1 (US13 long Donchian) and FWD-B1 (US13 PEAD). Their code stays in forward.py for the record.
2. ADDED, frozen as they are (no re-optimisation):
   FWD-AFX1 = lane A batch 12 X3 trend pullback, FX18 pooled, long only, N=250, z=1.0, stop 3 ATR, 20-day time exit, max 2 open.
   Seen-data record: D 2010-17 +0.051 R (n 254, t 0.8), V 2018-24 +0.069 R (n 78, t 0.6). It did NOT pass its batch gate; it is
   tracked as a near-miss only. Execution differences vs the backtest, stated up front: daily bars from Yahoo FX (not MT5), ATR(20)
   (backtest ATR(14)), entry at the next daily open, costs = shared fx_costs base tier with the rollover-hour spread on both legs
   (conservative), signed swap with Wednesday triple.
   B and C FX near-misses: each lane names up to 3, frozen with code and parameters, before their first signal date; they are
   appended to this file with a sha line, and only signals AFTER the append time count.
3. Data: forward FX daily bars come from the laptop refresh (Yahoo, symbols EURUSD=X etc.), SHA256 manifest per run. Intraday
   candidates need MT5 M15 forward bars (read-only export, refusing dates before 2026-12-14 for scoring).
   Warm-up: as in the original prereg, bars before 2026-12-14 only set indicator state; they are never scored or summarised.
4. Gate unchanged: >= 30 forward trades, mean R > 0 and t >= 1.5, then challenge_sim V4 (strict, exempt, maintenance).
5. Interest-rate inputs for swaps: fx_costs reads FX_RATES_CSV (refreshed FRED/OECD monthly series from the laptop); until then
   the last 2024 rates are used, and this is flagged in every report.

## Appendix C (added 2026-12-12 15:50 UTC): Search C shadow observations (NOT candidates; all failed their gates, Holm p 0.89-1.0)
Frozen as specified by Search C (code root thread-c/code; UTC; MT5 M15 BID bars via c5_struct.to_utc; daily = UTC calendar weekdays;
ATR20 = mean TR of prior 20 daily bars; $37.50 risk; skip if 0.01-lot stop risk > $37.50; one open position per pair). Need M15 forward bars.
- FWD-C12: FX7 (EURUSD GBPUSD AUDUSD NZDUSD USDJPY USDCAD USDCHF). Day d TR >= 2.5 x ATR20 (prior 20, excl. d) -> next weekday enter
  07:00 bar open in direction sign(close_d - open_d); stop 1.0 x ATR20 (incl. d); exit 19:45 bar open on day 3 (entry day = 1). (c12.py)
- FWD-C20: FX7. |close_d - open_d| >= 1.5 x ATR20 AND >= 1 High-impact release for either currency 00:00-20:00 UTC on d (live: MT5
  calendar importance HIGH; backtest ForexFactory) -> next weekday 07:00 open, direction of the day; stop 1.0 x ATR20; exit 19:45 day 3. (c20.py)
- FWD-C22: Mondays: mom = 60-day log return of US500 daily closes to prior Friday; act if |mom| >= trailing 260-day std of mom;
  mom > 0 -> SHORT AUDUSD NZDUSD USDJPY AUDJPY CADJPY EURJPY, mom < 0 -> LONG all six; Monday 07:00 open to Friday 19:45 open; stop
  1.5 x ATR20 per leg (six legs = one correlated bet). (c22.py)
Only signals after this append count. Engine: forward M15 runner (to be built with the MT5 forward bar export).
