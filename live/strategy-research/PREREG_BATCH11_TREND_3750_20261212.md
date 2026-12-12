# Batch 11 pre-registration — slow trend and carry at $37.50 research risk (2026-12-12)
Owner approved research at $37.50/trade on 2026-12-12 11:25 (card). Live risk policy unchanged. Written before any
batch-11 statistic. Only the risk budget changes vs earlier batches: sizing feasibility uses $37.50 instead of $25
(still 0.01-lot minimum, max 2 open per basket, margin/notional caps as before). R = net P&L / risk, so it is unitless.
Universe and periods (per class; 2025-26 sealed):
- METALS: XAUUSD, XAGUSD — D 2010-2017, V 2018-2024.
- FX18: 7 majors + EURGBP + 10 crosses — D 2010-2017, V 2018-2024.
- CRYPTO4: BTC ETH XRP LTC (Binance) — D 2017-09..2019, V 2020-2024.
- US13 stocks — D 2010-2021, V 2022-2024. IDX: US500 US30 DE40 AUS200 EUSTX50 JPN225 HK50 — D 2018-2021, V 2022-2024
  (true M15 only; IDX3 years < 2018 dropped).
Families (no target; time exit T):
- T1 time-series momentum: at each Monday's close, sign of the N-day return (N 60, 120, 250); long-only or long-short;
  hold T (20, 60) days; stop k ATR20 (3, 5).
- T2 long-horizon Donchian breakout: close above N-day high (long) / below N-day low (short), N 50, 100, 200; side +/-;
  stop k ATR (3, 5); hold T (20, 60, 120).
- C (FX18 only): the 60 batch-10 carry variants re-run unchanged except the $37.50 budget.
Costs: as each class's earlier batch, plus a rollover/entry floor: FX and metals entries pay 2 extra table spreads
(gold +$0.30/oz), because daily entries happen at the 21:00 UTC open.
Evaluation: per symbol (except crypto and C, which are pooled only) and pooled per class basket.
Selection: D >= 60 trades single / 100 pooled (C and CRYPTO4 pooled: 60), D mean > 0, t >= 2; V >= 50;
BH q=0.10 across all batch-11 D-passers; V mean > 0 at base and stress; >= half of V years positive; neighbours >= 60%.
