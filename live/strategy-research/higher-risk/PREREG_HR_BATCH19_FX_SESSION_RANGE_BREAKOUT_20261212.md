# Search B batch 19: FX session-range breakouts with range-width filters (pre-registered 2026-12-12, before any result)
Owner rule 13:41: forex only. Registry check: batch-1 F8 tested breakouts of the first 1-2 h of each session with range
stops (huge cost share). Not tested before: breakouts of the WHOLE prior session's range (Asia 01:00-07:00 UTC -> London;
London morning 07:00-12:00 -> New York), conditioned on how narrow that range is relative to daily ATR, with ATR-based
stops instead of range stops (keeps costs a small share of R). Search C owns multi-day FX; this is intraday only.
Units: FX8 pooled (EURUSD GBPUSD AUDUSD NZDUSD USDJPY USDCAD USDCHF EURGBP).
- S1 Asia range -> London: range = high/low 01:00-07:00 UTC. Trade the first break between 07:00 and 11:00 (stop order
  at the range edge, long at ask). Filter: range width / ATR14 <= w (w 0.25, 0.40, 1.0 = no filter). Stop: 0.5 ATR or
  opposite range edge (whichever is larger: "max"), or 0.5 ATR fixed. Exit: 16:00 UTC or 1.5R target.
  3 x 2 x 2 = 12.
- S2 London morning range -> New York: range 07:00-12:00, breaks 12:00-15:00, exit 19:45 or 1.5R; same filters/stops. 12.
- Direction modes: breakout only (fade versions were tested as H5 false breaks).
Total 24. D 2010-2017, V 2018-2024 (>= 4 of 7). FX costs (table spread floor, $7/lot/side, 0.3 pip slip, stops +1 pip;
stress 1.5x spread) and $37.50 sizing. Selection as batch 8; one-bar-late entry check for any survivor.
