# Search B batch 13: US macro events on indices and stocks, intraday (pre-registered 2026-12-12, before any result)
Calendar: data/US_EVENT_CALENDAR_2010_2024.csv (FOMC 14:00 ET, CPI/NFP 08:30 ET). Units: US2 = US500+US30 (true M15
2018+; D 2018-2020, V 2021-2024, >= 3 of 4 V years) and US13 stocks pooled (D 2015-2021, V 2022-2024, >= 2 of 3).
Costs as batches 3/9 (stock spread 0.05%); any entry within 60 min after an announcement pays 3x spread (stress 5x).
- E1 pre-FOMC drift (documented anomaly): long from entry {cash open of FOMC day; 19:00 UTC the day before} to the bar
  15 min before 14:00 ET; stop 1 ATR14. Filter {none; prior close > SMA50}. 2 x 2 x 2 units = 8.
- E2 post-FOMC reaction: at 14:00 ET + w (15, 30, 60 min) trade the move since 14:00 ET, follow or fade, stop 0.5 ATR,
  exit at cash close. 3 x 2 x 2 = 12.
- E3 CPI/NFP morning: move from prior cash close to cash open (the 08:30 reaction); at cash open + 15 min, follow or fade
  it, stop 0.5 ATR, exit cash close; filter {any; |move| >= 0.3 ATR}. event 2 x mode 2 x filt 2 x units 2 = 16.
Total 36. Selection as batch 8 (D n >= 40 is binding for E1/E2: ~8 FOMC a year per symbol).
