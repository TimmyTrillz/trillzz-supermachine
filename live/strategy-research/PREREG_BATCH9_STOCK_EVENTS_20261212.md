# Batch 9 pre-registration — US stock earnings-gap drift and weekly reversal (2026-12-12)
Written before any batch-9 statistic. Data, costs, sizing, exclusions: exactly batch 8 + Amendment 4 (US13 stocks,
MT5 M15 -> daily bars, stock day opens at the cash open, so no rollover fills). D 2010-01-01..2021-12-31,
V 2022-01-01..2024-12-31. 2025-26 sealed. Survivorship caveat: the 13 names are today's large caps.
Hypotheses (documented anomalies): post-earnings-announcement drift (PEAD) and short-term (1-2 week) reversal.
- E (earnings proxy, no paid calendar): an "event day" is a day whose open gaps |o - prior c| > g x ATR20 (g 1.0/1.5/2.0)
  and whose real_volume > v x 50-day median (v 2/3), both known at that day's close. Trade from the next day's open in the
  gap direction (follow = PEAD) or against it (fade); hold T (5,10,20) days; stop k ATR (2,3); no target.
- R (weekly reversal): each Monday close rank US13 by L-day return (L 5,10); long bottom-2 / short top-2 /
  long bottom-1 + short top-1; hold 5 days; stop k ATR (2,3). Pooled only.
Evaluation: E per stock and pooled US13 (max 2 open, one per symbol); R pooled.
Selection: as batch 8 (D >= 60 single / 100 pooled, D mean > 0, t >= 2; V >= 60; BH q=0.10 over batch-9 D-passers;
V mean > 0 base and stress; >= 2 of 3 V years positive), then neighbours (>= 60% positive in V).
