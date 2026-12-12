# PREREG Batch 14 (lane A, near-miss 4 fix): gold/silver trend pullback with tight stops
Date: 2026-12-12 (UTC). Risk basis $37.50/trade (research only). Sealed before any run.

## Why
Near-miss 4: gold/silver swing had positive V medians but ~0 sizable D trades because 3-5 ATR stops exceed $37.50
per 0.01 lot. Fix: enter on a pullback inside the trend so a 1.0-2.0 daily-ATR stop is enough.

## Universe and periods
XAUUSD, XAGUSD single, plus METALS pooled (max 2 open). MetaQuotes-Demo M15 -> daily (label floor(t+3h)).
D = 2010-01-01..2017-12-31, V = 2018-01-01..2024-12-31. 2025-26 stays sealed.

## Rules (signal on daily close t, enter next bar open, stop-first, gap-through stops, same engine as batch 11)
Trend tr = sign(close/close[N] - 1), N in {100, 200}; also require close vs SMA(N) on the same side.
Pullback trigger (one of 5):
  P-z: 5-day return * tr < -z * sd20 * sqrt(5), z in {0.5, 1.0, 1.5}
  P-x: close is the x-day extreme against the trend (lowest close of x days in uptrend), x in {3, 5}
Stop k in {1.0, 1.5, 2.0} x ATR(14). Time exit T in {5, 10, 20} days.
Side: long-only, both. => 2*5*3*3*2 = 180 per unit, 3 units = 540 variants.
Costs: trillzz-costs gold $0.35/oz RT (+slippage), silver table; stress pack (x1.5). 0.01-lot minimum, skip infeasible.

## Gates (same as protocol)
Discovery: D n >= 60, mean R > 0, t >= 2.0 (base costs). Validation: BH q=0.10 on one-sided V p (base), V mean > 0 under stress,
>= 4/7 positive V years, neighbour robustness >= 60%. Any survivor is re-tested with entry at 01:00 UTC (rollover rule)
and scored with shared/challenge_sim.py before it counts.
