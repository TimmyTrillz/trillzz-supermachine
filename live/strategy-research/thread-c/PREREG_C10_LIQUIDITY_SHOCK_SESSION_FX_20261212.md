# C10: FX liquidity-shock reversal and Asia-session decomposition (pre-registered 2026-12-12, before any return was computed)
Directive TB-EXEC-002 Search C items: "liquidity recovery following abnormal price movements", "overnight versus intraday
return decomposition". FX only (owner rule). Only event COUNTS and the volume-ratio distribution at shock bars were looked
at before writing this (needed to set thresholds); no forward returns.

Registry check: B batch 2 H1 (hourly overreaction fade/follow, no volume condition), B batch 10 K1 (fade of the
move from the session open 2-4 h after open), B batch 3 H3 (prior 21:00 close +/- k ATR breakouts). C10 differs:
L conditions a single 15-minute shock on its tick-volume (liquidity-demand vs informed) and excludes scheduled news;
S anchors on the Asia session alone (01:00-07:00 UTC) and trades it into Europe. Not M80, M36 or month-end.

Economic logic. L: a large 15-min move on thin volume is a liquidity-demand shock (one large order in a thin book);
dealers who absorb it are paid by a partial reversal once liquidity returns (Grossman-Miller; Campbell-Grossman-Wang
1993; Nagel 2012). A large move on heavy volume is more likely informed and may continue. S: European and dollar
pairs move on thin Asian liquidity; when European dealers arrive at 07:00 the Asian move may be corrected (fade) or
extended once local participants confirm it (follow).

Data: MetaQuotes-Demo M15 BID + spread_points, 2010-2024 (USDJPY/USDCHF from 2012). FX7 = EURUSD GBPUSD AUDUSD NZDUSD
USDJPY USDCAD USDCHF; X10 = AUDJPY AUDNZD CADJPY EURAUD EURCHF EURJPY GBPAUD GBPCAD GBPJPY GBPNZD. Server time -> UTC
by the EU DST rule (c5_struct.to_utc). D = 2010-2017, V = 2018-2024. 2025+ sealed, not opened.

## Family L (liquidity shock), 24 variants
- z = 15-min log return / std of the prior 1,920 15-min returns (20 days). vr = bar tick_volume / median tick_volume
  of the same UTC hour over the prior 20 days.
- Shock bar: UTC hour 07-18, weekday, not in the first 4 h of the week, |z| >= k (k 3, 4).
- Volume condition: all; thin = vr < 1.25; thick = vr >= 2.0.
- News: skip shock bars from 15 min before to 30 min after a High-impact ForexFactory release in either currency
  (calendar covers to 2023-03-31; no news filter after that, stated as a limitation; diagnostic V to 2023-03 reported).
- Direction: fade (against the shock bar) or follow.
- Entry: open of the next bar. Exit: H = 1 h (4 bars); stop 0.5 x daily ATR20 (prior days). Also no exit after 19:45 UTC.
- One open position per pair; pooled over the unit. Units FX7, X10. 2 k x 3 vol x 2 dir x 2 units = 24.

## Family S (Asia session), 16 variants
- A = close of the 06:45 bar minus open of the 01:00 bar (UTC). Signal if |A| >= q x daily ATR20 (q 0.25, 0.5).
- Fade or follow. Entry 07:00 bar open. Exit at 12:00 or 16:00 UTC bar open. Stop 0.5 x daily ATR20.
- Units FX7, X10. 2 q x 2 dir x 2 exit x 2 units = 16.

Total 40 variants. Holm over all 40.

## Costs and sizing ($37.50 risk per trade, research basis)
Spread max(bar spread_points, table) (table: EURUSD 1.0, AUDUSD 1.2, GBPUSD 1.4, NZDUSD 1.6, USDJPY 1.0, USDCAD 1.6,
USDCHF 1.6, crosses 2.0 pips); commission $7/lot/side; slippage 0.3 pip/side; stop slippage +1 pip. Stress: spread
x1.5, slippage 0.5/side, stop slippage +2 pips. Trades whose 0.01-lot stop risk exceeds $37.50 are skipped.
R = net P&L / stop distance.

## Gates (as C9)
G1 V mean R > 0 under base and stress, month-clustered t, Holm p <= 0.05. G2 random-sign twin test on V gross with
real costs, p <= 0.05. G3 >= 5 of 7 V years positive. G4 D mean R > 0. G5 shared challenge_sim v2 report() at $25 and
$37.50: pass-both >= 2x the zero-edge reference and financial breach <= 25%. Survivor robustness before it counts:
one-bar-later entry, drop top 5% of trades, drop best pair, V restricted to news-covered 2018-2023-03.
Reporting: the TB-EXEC-002 mandatory table; anything not supported is "unknown".
