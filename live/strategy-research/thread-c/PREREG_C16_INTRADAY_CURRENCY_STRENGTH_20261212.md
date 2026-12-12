# C16: cross-sectional intraday currency-strength ranking (pre-registered 2026-12-12, before any return was computed)
Directive TB-EXEC-003 Search C: "executable short-horizon market dislocations", "distinct mechanisms capable of
sufficient trade frequency". FX only.
Registry check: batch 3 (COT/price cross-sectional ranks, 5-20 day holds) and batch 12 X1 (cross-asset trend ranking,
weeks) are slow; B batch 2/10 intraday rules are single-pair; B ML batch 4 used one USD basket feature. No test has ranked
all 8 currencies intraday. Logic: a currency-specific order flow (one central bank, one country's real-money flow)
spreads across every pair containing that currency with lags through crosses; the most dislocated cross-rate between
the strongest and weakest currency may continue (flow persistence) or revert (temporary price pressure).

Data: 17 pairs M15 BID (FX7 + X10), common timestamps from 2012 (USDJPY/USDCHF start). Strength of currency c over the
last L hours = mean over the 17 pairs containing c of the signed log return (+ if c is base, - if quote).
Decision times: each full hour 08:00-17:00 UTC, weekdays, not first 4 h of week, only when no C16 position is open
(one position at a time across all pairs). Among the 17 pairs, choose the pair with the largest |strength(base) -
strength(quote)|; mom = trade in the direction of the gap (buy the stronger), rev = against it.
Filter: none, or extreme = that gap >= its rolling 80th percentile over the prior 20 days of decision times.
Exit after H (1 h or 4 h; cap 19:45 UTC), stop 0.5 x daily ATR20.
Variants: L (1, 4, 24 h) x dir (mom, rev) x H (1, 4) x filter (none, extreme) = 24. Holm over 24.
D 2012-2017, V 2018-2024; 2025+ sealed. Costs, sizing, gates as C10 (G3 >= 5 of 7 V years).
