# C20: FX multi-day drift after big days with vs without scheduled news (pre-registered 2026-12-12, before any return was computed)
Owner card 13:41: FX, multi-day. Mechanism: Chan (2003, JFE) for stocks: large moves WITH public news continue (slow
information diffusion), large moves WITHOUT news reverse (liquidity/noise). FX analogue untested.
Registry check: C12 used range shocks without a news split (and found sign flips); C7 traded surprises intraday and a
weekly surprise index; batch 5 traded FOMC/NFP/CPI days by fixed direction. None conditions a big day's follow-up on
whether it had scheduled news.

Data: 17 pairs (FX7 + X10) M15 BID; UTC days. Big day d: |close_d - open_d| >= k x ATR20 (prior 20 days; k 1.0, 1.5).
News day: at least one ForexFactory High-impact release (either currency of the pair) between 00:00 and 20:00 UTC on d.
Calendar covers to 2023-03-31, so the sample ends there: D 2010-2017, V 2018-01..2023-03.
Trade: next weekday 07:00 UTC, follow (direction of d) or fade; exit 19:45 UTC after T = 1 or 3 days; stop 1.0 x ATR20.
One position per pair; pooled per unit.
Variants: news/no-news x follow/fade x T (1, 3) x k (1.0, 1.5) x unit (FX7, X10) = 32. Holm over 32.
Key test: news-follow and no-news-fade are the hypothesis arms; the others are controls.
Costs as C18 (incl. 0.5 pip/night), $37.50, gates as C10 with G3 >= 4 of 6 V years.
