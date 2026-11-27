# Reviewer binding ruling #6: random-direction twins (applies to ALL EMOM implementations), 2026-11-27

Made before any real-data returns. It answers Chat 4's question about fixed-schedule twins whose scheduled stop is inconsistent with the flipped price path.

**Ruling:** twins are **path-consistent**. For each twin i (≥ 10,000, fixed seed 20261127):
1. **Same** as the actual run: every entry date, instrument, lot size (0.01), entry mark, stop distance (the 1.5σ distance computed at entry), the cost model (stress case: 2× swaps, ruling #5 conversions) and the month-end rebalance exits.
2. **Randomised:** the long/short direction of each position, independently, with equal probability.
3. **The stop is re-placed** on the twin's own side at the same distance (`entry − side × distance`). The twin exits at the first daily close beyond ITS stop (with stop slippage, charged once), otherwise at the scheduled month-end rebalance. There is no re-entry before the next rebalance.
4. **Risk limits:** apply the same per-position, basket, daily and floor checks to each twin. A twin position whose stressed risk exceeds $50 at its own side's swaps is still held (it keeps the sample matched) and is FLAGGED. Report the share of flagged twins. The actual run still skips size_infeasible positions as sealed. The twins are built only from the positions the actual run actually opened.
5. **p-value** = (1 + #{twin stressed net ≥ actual stressed net}) / (N + 1), one-sided.
6. Report: the twin distribution summary (mean, sd, percentiles), the share of flagged twins, and the seed.
The "schedule conflict" flags of the fixed-schedule design are no longer needed.
