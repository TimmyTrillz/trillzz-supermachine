# Batch 12 pre-registration — trend portfolio designs at $37.50 research risk (2026-12-12)
Lane (hard split): slow, wide-stop trend only. Written before any batch-12 statistic. Data, costs, sizing ($37.50,
0.01-lot minimum, notional caps), entry-cost floors and simulator exactly as batch 11.
Universe ALL44: FX18, XAUUSD, XAGUSD, US500 US30 DE40 (2018+) AUS200 EUSTX50 JPN225 HK50, US13 stocks, CRYPTO4.
Common periods for this batch: D = first usable date .. 2021-12-31, V = 2022-01-01 .. 2024-12-31 (2025-26 sealed).
Families:
- X1 cross-asset trend ranking: each Monday, score = N-day return / (20-day daily sd x sqrt(N)) for every instrument with
  data; take the top 2 by score (long) or top 2 by |score| (long/short by sign). N 60/120/250; hold T 20/60; stop k ATR 3/5.
  One strategy over ALL44, max 2 open.
- X2 multi-timeframe breakout: batch-11 T2 breakout (N 50/100/200, side +/-) taken only when the 20-, 60- and 250-day
  returns all have the trade's sign; k 3/5; T 20/60/120. Per symbol, pooled per class, and pooled ALL44.
- X3 trend pullback: trend = sign of N-day return (N 120/250); entry when the 5-day return is against the trend by more
  than z x (20-day sd x sqrt 5), z 1.0/1.5; side long-only / short-only / both; k 3/5; T 20/60. Per symbol, per class, ALL44.
Selection: D >= 60 single / 100 pooled, D mean > 0, t >= 2; V >= 50; BH q=0.10 across batch-12 D-passers;
V mean > 0 base and stress; >= 2 of 3 V years positive; neighbours >= 60% positive in V; survivorship flag for US13.
