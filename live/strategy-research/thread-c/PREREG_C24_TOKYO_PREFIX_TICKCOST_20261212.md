# C24: Tokyo-fix pre-fix USD demand, costed with measured tick spreads (pre-registered 2026-12-12, BEFORE the tick data exists)
Register item X15 (DATA_LIMITED). B batch 17 tested only the post-fix leg; the pre-fix leg (Japanese importers buying USD
into the 9:55 JST = 00:55 UTC fix, heaviest on gotobi days) sits in the 20:00-01:00 UTC window where bar spreads are
unreliable (spread_points = bar minimum). A starts collecting MetaQuotes-Demo forward ticks on 2026-12-14
(shared/costs/FX_TICK_COSTS_BY_HOUR.csv via analyze_ticks.py), which gives measured spreads for UTC hours 23 and 0.
Design: gross move from MT5 M15 BID bars 2015-2024 (D 2015-2017, V 2018-2024, as B17); costs from the tick table.
Gotobi days: 5th, 10th, 15th, 20th, 25th and last day of month; if not a weekday, the prior weekday (as B17).
Trade: long USD vs JPY from entry bar open E to the 00:45 UTC bar open (exit before the fix bar). E = 23:45, 00:00 or 00:15 UTC.
Days: gotobi (hypothesis) or non-gotobi weekdays (control). Units: USDJPY; JPY4 = USDJPY, EURJPY, GBPJPY, AUDJPY (long the
cross = short JPY). No stop (window <= 60 min); a 0.5 x ATR20 hard stop is recorded but cannot trigger meaningfully.
Variants: 3 E x 2 day sets x 2 units = 12. Holm over 12.
Gross correction: bars are BID; mid move = bid move + (spread_exit - spread_entry)/2 using the tick table p50 for the entry
and exit hours. Net R = (mid move - cost) / (0.5 x ATR20), cost = tick p50 spread (stress p90) + $7/side commission +
measured slippage x2 (fallback 0.3/0.5 pip).
Gates: (1) gotobi USDJPY E=00:00 is the primary; V net mean > 0 base AND stress, Holm p <= 0.05; (2) gotobi minus non-gotobi
difference t >= 2 in V; (3) D mean > 0; (4) >= 5 of 7 V years positive. If the tick table has < 5 trading days of hour-0
data, the run waits. Expected frequency ~72 days/yr (USDJPY) or ~290 legs/yr (JPY4).
