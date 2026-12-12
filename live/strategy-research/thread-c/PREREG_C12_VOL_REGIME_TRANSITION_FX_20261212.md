# C12: FX volatility-regime transitions (pre-registered 2026-12-12, before any return was computed)
Directive TB-EXEC-002 Search C item "volatility-regime transitions". FX only.
Registry check: B batch 8 J1 (NR4/NR7 narrow-range breakouts) and J4 (hourly Bollinger squeeze breakouts) trade the
break out of a quiet period on the same day; B batch 2 F12 used vol regime as a filter on daily rules; C9 used VIX.
C12 instead trades the day AFTER a regime transition (a shock day that ends a calm regime, measured on the pair's own
daily ranges), over 1-3 days, with entries outside rollover.

Logic: a range shock after a long calm regime marks new information or a positioning unwind (vol clustering). Slow
participants (real-money hedgers, CTAs with vol-scaled sizing) adjust over the next days, so the shock direction may
persist (follow); alternatively a calm-regime shock is a liquidity event that reverts (fade).

Daily bars: UTC calendar days from M15 BID (weekdays only). TR = true range; ATR20 and ATR250 = means of the prior 20 and
250 days' TR (not including the shock day). Shock day d: TR_d >= m x ATR20 (m 2.0, 2.5). Regime: calm = ATR20/ATR250
<= 0.8 on day d; any = no regime condition. Direction of day d = sign(close_d - open_d).
Trade: enter at the 07:00 UTC bar open of the next weekday; follow (same sign) or fade (opposite). Exit at the 19:45 UTC
bar open of the entry day + (T-1) weekdays, T = 1 or 3. Stop 1.0 x ATR20 (including day d's TR, known at entry).
One open position per pair. Units FX7, X10 pooled. 2 m x 2 regime x 2 dir x 2 T x 2 units = 32. Holm over 32.
Costs as C10 plus 0.5 pip per night held (3 nights on Wednesday rolls); stress x1.5. $37.50 risk, skip unsizable.
D 2010-2017, V 2018-2024 (USDJPY/USDCHF from 2012), 2025+ sealed. Gates G1-G5 as C10 (G3 >= 5 of 7 V years).
Robustness for survivors: entry one bar later, drop top 5%, drop best pair, drop 2020 and 2022.
