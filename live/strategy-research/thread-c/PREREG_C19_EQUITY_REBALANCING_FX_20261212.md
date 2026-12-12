# C19: equity-flow rebalancing into FX, weekly (pre-registered 2026-12-12, before any return was computed)
Owner card 13:41: FX, multi-day. Mechanism: Hau and Rey (2006, RFS) portfolio rebalancing: when one country's equity market
outperforms another's, international investors' weights drift and they sell part of the winner's equities and its
currency; the outperforming market's currency tends to depreciate over the following weeks.
Registry check: C6/M80 used the prior US500 DAY to trade AUDJPY reversal; C9/C11 used equity/VIX as risk-on signals
(absolute moves). No test has used RELATIVE equity performance between two countries at multi-week horizons.

Pairs and equity legs (MT5 daily closes built from M15, UTC days): EURUSD vs DE40/US500 (from 2016), USDJPY vs
US500/JPN225, AUDUSD vs AUS200/US500 (from mid-2019). Signal on Monday m: rel = log return of the foreign (non-US) index
minus log return of US500 over the prior N trading days, closes through the prior Friday. "rebalance": rel > 0 (foreign
market outperformed) -> sell the foreign currency vs USD (short EURUSD/AUDUSD, long USDJPY); rel < 0 -> buy it.
"follow" = opposite (return-chasing flows). Filter: none, or |rel| >= its trailing 52-week std.
Trade: Monday 07:00 UTC to Friday 19:45 UTC, stop 1.5 x daily ATR20, weekly re-entry.
Units: EUR1 (EURUSD only, 2016-2024) and ALL3 (all three pairs pooled).
Variants: N (20, 60) x direction (rebalance, follow) x filter (none, big) x unit (EUR1, ALL3) = 16. Holm over 16.
D = 2016-2020 (ALL3 effectively mid-2019 onward for JPY/AUD), V = 2021-2024 (>= 3 of 4 years positive). 2025+ sealed.
Costs as C18 (incl. 0.5 pip/night); $37.50 risk; gates as C10.
Limitation stated up front: short history, ~50-150 trades/yr; a pass would need the 2025+ sealed check.
