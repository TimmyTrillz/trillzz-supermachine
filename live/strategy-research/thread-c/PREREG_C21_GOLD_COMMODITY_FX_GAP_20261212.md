# C21: gold-to-commodity-currency catch-up, multi-day (pre-registered 2026-12-12, before any return was computed)
Owner card 13:41 (FX, multi-day); coordinator 13:46: C keeps cross-asset signals into FX (B owns pure FX mean reversion).
Mechanism: AUD and NZD (and CAD) are commodity currencies; gold is Australia's #2-3 export and a liquid real-time proxy for
the commodity/terms-of-trade shock. If the currency has not yet reflected a gold move (slow repricing of terms of trade
by FX real-money flows), it should catch up over the next days.
Registry check: B batch 5 pairs (XAU/XAG, AUD/NZD and others) traded spreads between two FX or two metal legs; batch 1
used gold-up days for US500; C9/C11 used equities/VIX. No test has used a gold-implied gap to trade only the FX leg.

Data: MT5 M15 BID XAUUSD, AUDUSD, NZDUSD, USDCAD 2010-2024 (UTC daily closes, weekdays). Orientation: USDCAD inverted
(CADUSD) for the signal; trades are in USDCAD with the matching sign.
Signal at day d close: beta = rolling 120-day OLS slope of daily pair returns on daily gold returns (days d-119..d);
gap = pair N-day log return - beta x gold N-day log return (N 5 or 10); z = gap / rolling 250-day std of gap.
"catchup": z <= -k -> buy the commodity currency; z >= k -> sell it. "follow" (control): the opposite. k 1.0 or 1.5.
Trade: enter next weekday 07:00 UTC, exit 19:45 UTC after T = 3 or 5 days, stop 1.5 x ATR20. One position per pair.
Units: AUD1 (AUDUSD) and COMM3 (AUDUSD, NZDUSD, USDCAD pooled).
Variants: 2 N x 2 k x 2 T x 2 direction x 2 units = 32. Holm over 32.
D 2010-2017, V 2018-2024, 2025+ sealed. Costs as C18 (0.5 pip/night), $37.50, gates as C10.
