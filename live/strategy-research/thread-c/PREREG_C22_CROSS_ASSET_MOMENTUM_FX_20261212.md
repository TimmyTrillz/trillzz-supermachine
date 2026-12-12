# C22: cross-asset momentum into FX, weekly (pre-registered 2026-12-12, before any return was computed)
Owner card 13:41 (FX, multi-day); C owns cross-asset signals into FX. Mechanism: slow-moving global risk appetite and
commodity cycles: weeks of equity gains (risk-on) support carry/commodity currencies against JPY/USD; weeks of gold
strength support AUD/NZD/CAD. FX may price these with a lag because real-money FX hedging/positioning adjusts slowly.
Registry check: batch 1 F9 used ONE-day index/gold moves for next-day FX; C9 (VIX regime, next 1-5 days), C11 (intraday),
C19 (relative equity performance), C21 (gold-beta gap catch-up). Lane A trend used each FX pair's own momentum. No
test has used 20-60 day equity or gold momentum to hold FX for a week.

Signal on Monday m from the prior Friday's daily closes: mom = N-day log return of the driver (N 20 or 60).
Drivers and units: US500 -> RISK6 (AUDUSD NZDUSD USDJPY AUDJPY CADJPY EURJPY; risk-on = long all six);
XAUUSD -> COMM3 (AUDUSD NZDUSD long, USDCAD short when gold momentum > 0).
Direction: follow (as above) or contrarian. Filter: none, or |mom| >= trailing 52-week std of mom.
Trade Monday 07:00 UTC to Friday 19:45 UTC, stop 1.5 x ATR20, weekly re-entry; each pair one position.
Variants: 2 drivers x 2 N x 2 directions x 2 filters = 16. Holm over 16.
D: US500 2012-2017 (2012-15 daily bars), gold 2010-2017; V 2018-2024; 2025+ sealed. Costs as C18; $37.50; gates as C10.
