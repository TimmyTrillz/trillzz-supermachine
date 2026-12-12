# Search B batch 23: news-conditional multi-day FX reversal (pre-registered 2026-12-12, before any result)
Registry: unconditional daily mean reversion was tested as F3 (z-score/RSI), F4 (consecutive closes), X1 (cross-sectional
1-week reversal) and hourly pairs (batch 5); all failed. Not tested: splitting large daily moves by whether scheduled news
caused them. Logic: moves without news are liquidity/flow driven and should revert over days; moves on news days carry
information and should persist.
Universe FX18 pooled = FX8 + XFX10 crosses (crosses from 2015). Daily bars end 21:00 UTC. Big day: |close-to-close| >=
k x ATR14 (k 1.5, 2.0). News day for a pair: a US NFP/CPI/FOMC day for pairs containing USD (non-US central-bank days
are added in batch 24 once official dates are downloaded). Crosses: every big day counts as no-news in this batch.
Modes: nonews_fade (fade big no-news days), news_follow (follow big news days), all_fade (fade every big day: control).
Entry 01:00 UTC on the next day (outside the rollover window); exit at 01:00 UTC after H trading days (H 2, 5, 10);
stop s x ATR14 (s 1.5, 2.5). 2 x 3 x 3 x 2 = 36 variants. D = up to 2017 (majors 2010+, crosses 2015+), V 2018-2024
(>= 4 of 7). FX costs (table spread floor, commission, slippage, swaps) and $37.50 sizing (0.01-lot minimum).
Selection as batch 8 (BH q 0.10 over D-passers, stress > 0, >= 60% neighbours); one-day-later entry check for survivors.
