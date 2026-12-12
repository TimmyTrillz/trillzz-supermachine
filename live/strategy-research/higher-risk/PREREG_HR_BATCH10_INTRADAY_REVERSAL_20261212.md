# Search B batch 10: intraday reversal (pre-registered 2026-12-12, before any result). $37.50 basis.
Same units, periods, costs, time rules and selection as batch 8 (FX8 + XAU: D 2015-17 / V 2018-24; IDX3: D 2018-20 /
V 2021-24; US13: D 2015-21 / V 2022-24; stock spread 0.05%, stress 0.10%; $5k stock notional cap applied in stats).
- K1 session extreme fade: at h hours after session open (h 2, 4; FX/XAU open = 07:00 UTC; cash open for IDX3/US13),
  if price moved >= k x ATR14 from the session open (k 0.5, 0.75, 1.0), trade against the move at the next bar open,
  stop 0.5 ATR, exit session end. Filter: none, or "with trend" = fade only moves against the daily SMA50 trend.
  12 per unit x 4 units = 48.
- K2 cross-sectional stock reversal (US13): at h hours after the cash open (h 1, 2, 3) rank stocks by return since
  prior cash close (in ATR units); buy the n weakest and short the n strongest (n 1, 2), or only the long leg; stop
  0.5 ATR, exit at cash close. 3 x 2 x 2 = 12.
Total 60. One-bar-delay robustness for any survivor; 2025-26 sealed.
