# Pre-registration: higher-risk branch, batch 7 — gold weekly time-series momentum — 2026-12-12 (before any result)
Rationale: time-series momentum is a documented multi-decade effect across futures incl. gold; batch 1 only tested
10-55 day breakouts / MA crosses. Inherits HR costs (gold $0.35/oz RT min, swaps long 6.5%/short 2% p.a., stress),
B = $50 sizing and selection rules.
Rule: each Monday 07:00 UTC (first M15 bar at/after; skip the week if missing) take a position for one week in the
direction of gold's return over the last N weeks (N in {4, 13, 26, 52}), measured on Friday closes up to the prior
Friday. Exit next Monday 07:00 UTC (each week is a separate trade; costs charged every week, conservative). Stop k x
daily ATR(14), k in {3, 5}. Mode {long-short, long-only (flat when signal negative)}. Vol filter {none, trade only
when ATR(14)/ATR 100-day mean < 1.2}. Variants 4 x 2 x 2 x 2 = 32.
Periods: D = 2010-2017, V = 2018-2024 (>= 4/7 years positive). No holdout data for gold. BH q 0.10 over batch-7
D-passers. Branch running total 4,656.
