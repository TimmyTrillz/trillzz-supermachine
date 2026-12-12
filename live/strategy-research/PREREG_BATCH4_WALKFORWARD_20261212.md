# Batch 4 pre-registration — walk-forward "pick what recently worked" meta-strategy (2026-12-12)
Written before computing any batch-4 result. Batches 1-3 (~20,600 variants) found nothing that validated.

Question: if each year we pick the rules that worked best over the previous L years and trade only those next year,
does that adaptive selection make money out of sample? Each configuration is ONE strategy, so the multiple-testing
burden is small (9 configurations).

- Pool: the 14,856 batch-1 single-market daily variants (same costs/sizing; indices excluded because of their
  short history).
- Each January 1 of year Y (Y = 2013..2024): score every variant by mean net R (base costs) over trades entered in
  [Y-L, Y), requiring >= 15 trades; take the top N; at most 3 variants per symbol (to avoid one market dominating).
- Trade all their year-Y trades with the portfolio cap of 2 open positions ($25 each), earlier entry first, ties by
  score rank.
- L in {2, 3, 5} years, N in {5, 10, 20}. (L = 5 starts in 2015.)
- D = years 2013-2017, V = years 2018-2024. Pass: D mean net R > 0 with t >= 2.0 and >= 100 trades; V mean net R > 0
  at base and stress costs, >= 60 trades, >= 4 of 7 years positive, BH q = 0.10 across the 9 configurations.
