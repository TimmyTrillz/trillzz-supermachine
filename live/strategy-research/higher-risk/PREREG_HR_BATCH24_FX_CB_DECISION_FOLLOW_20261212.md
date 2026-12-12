# Search B batch 24: multi-day follow-through after non-US central-bank decisions (pre-registered 2026-12-12, before
# any central-bank date is loaded)
Motivation (seen data): batch 23 "news_follow" (follow a >= 1.5 ATR daily move on a US NFP/CPI/FOMC day for 2-10 days)
was ~0 in D 2010-17 but +0.13..+0.30 R in V 2018-24 (t up to 2.7). Because the US-news part has been seen, qualification
uses ONLY non-US central-bank decision days (ECB, BoE, BoJ, RBA, BoC, SNB, RBNZ), never used before.
Event days: official decision (announcement) dates from the banks' own data (laptop download, data/cb_rates_20261212):
(a) rate-change decisions; (b) all decision meetings where an official list exists. Currency map: ECB->EUR, BoE->GBP,
BoJ->JPY, RBA->AUD, BoC->CAD, SNB->CHF, RBNZ->NZD. Pairs: every FX18 pair containing that currency.
- C1 reaction follow: on a decision day, if the pair's 21:00-to-21:00 UTC move >= k x ATR14 (k 0.75, 1.5), follow it.
- C2 rate-change direction: on a rate-change day, buy the currency after a hike, sell after a cut (no move condition).
Entry 01:00 UTC next day; exit 01:00 UTC after H trading days (H 2, 5, 10); stop 1.5 or 2.5 ATR14.
C1: 2 x 3 x 2 x event set (a, b) = 24; C2: 3 x 2 = 6. Total 30.
Periods: D up to 2017, V 2018-2024 (majors 2010+, crosses 2015+). Pass: batch-8 selection rules (D n >= 40 may bind for
C2; then pooled D+V t >= 2.5 with >= 60% of years positive, stated now). Costs and $37.50 sizing as batch 23.
