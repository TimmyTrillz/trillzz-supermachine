# PREREG C9 — Volatility regime (VIX) -> next-day FX risk currencies (thread C, 2026-12-12)
Lane: C high-frequency FX edges from new sources (owner 12:48: forex first, no crypto). Source new to the project: CBOE VIX / VIX3M daily (data/cboe, mirror, SOURCE.md).
## Economic reason
Implied-vol shocks force de-risking (vol targeting, VaR limits); risk currencies (AUD) fall and havens (JPY) rise beyond fair value, then partly recover as the variance risk premium is earned (fade). Alternatively, de-risking is slow and continues the next day (follow). Inverted VIX term structure (VIX > VIX3M) marks acute stress, after which risk assets historically earn a premium.
Disclosed neighbour: M80/C6 (US500 day move -> next-day risk FX reversal) failed with ~0 gross on AUDJPY; VIX change is ~-0.8 correlated with the US500 move, so SF/SM overlap with it. TS (term structure) is the new signal.
## Data
VIX, VIX3M daily closes (data/cboe/vix_vix9d_vix3m_2004_2024.csv). FX M15 BID + spread: AUDJPY (strategy-research/data/mt5_newsymbols, 2010-24), AUDUSD (thread-c/data/mt5_fx 2010-24), USDJPY (mt5_fx 2012-24). Server time -> UTC (core.py DST rule).
## Signals (VIX close of US day d; trade the next FX weekday d+1)
- z = (ln VIX_d - ln VIX_{d-1}) / stdev of that daily change over the previous 60 days.
- TS (term structure): VIX_d / VIX3M_d >= 1.0 -> RISK-ON position (long AUDJPY, long AUDUSD, long USDJPY).
- SF (spike fade): z >= 1.5 -> RISK-ON; z <= -1.5 -> RISK-OFF (short the three).
- SM (spike follow): z >= 1.5 -> RISK-OFF; z <= -1.5 -> RISK-ON.
## Execution
Entry at the open of the first M15 bar >= 01:00 UTC on d+1. Exit at the open of the first bar >= 19:45 UTC on the T-th FX day (T=1 same day). Catastrophic stop 2 x ATR20 (UTC daily bars known at entry). One position per unit; signals while open are skipped. Feasibility: 0.01-lot stop risk <= $37.50.
Costs as C6: spread max(bar, table AUDJPY 2.0 / AUDUSD 1.2 / USDJPY 1.0 pips), slippage 0.3 pip/side, commission $0.14 per 0.01 lot RT, +1 pip if stopped, swap -0.5 pip/night (x3 Wed). Stress: spread x1.5, slip x5/3, stop +2 pips, swap x1.5.
## Variants (18)
Units {AUDJPY, AUDUSD, USDJPY} x {TS T1, TS T5, SF T1, SF T3, SM T1, SM T3}.
## Periods
D = 2010-01-01..2017-12-31 (USDJPY from 2012-03); V = 2018-01-01..2024-12-31. 2025+ sealed.
## Gates (Holm over 18 for G1)
G1 V mean net R > 0 base and stress, month-clustered t >= 2 (Holm p <= 0.05). G2 V twin p <= 0.05 (1,000 sign flips of gross, seed 20261212). G3 >= 5/7 V years positive. G4 D mean > 0. G5 challenge_sim v2 at $37.50, 365 d: pass >= 2x zero-edge (demeaned) and breach <= 25%. Also report trades/year (component usefulness for D needs >= 100/yr pooled), net $, max DD.
Pass -> hand to thread D as a candidate component + forward shadow. Otherwise NO-GO. No changes after hashing.
