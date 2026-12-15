# Search B batch 32: intraday short-USD premium before FOMC announcements (register item M12; pre-registered 2026-12-15)
Mechanism: Mueller, Tahbaz-Salehi & Vedolin (2017, RFS) find the USD depreciates against other currencies on FOMC days,
mostly before the announcement (compensation for monetary-policy uncertainty borne by dealers). Prior register: M12 OPEN,
"research only, 1 test"; the equity pre-FOMC drift is reported gone after 2015 (Kurov et al. 2021), which lowers the prior.
Overlap: batch 5 (A) traded FX across the announcement with 1-5 day holds; B13 pre-FOMC was stocks/indices; B26 was non-US
pre-meeting drift over days. No test has held short USD intraday and closed BEFORE the FOMC statement.
Events: 119 FOMC statement days 2010-2024 (data/US_EVENT_CALENDAR_2010_2024.csv), statement 14:00 New York.
Rule: short USD in each of FX7 (EURUSD GBPUSD AUDUSD NZDUSD long; USDJPY USDCAD USDCHF short), entry at S UTC on the
statement day (S = 01:00 or 07:00 UTC; 2 variants, both reported, 07:00 primary), exit at the open of the bar 15 min before
the statement (13:45 New York), stop 0.75 x daily ATR14. Pooled over FX7 (correlated legs: the test statistic is computed on
the per-event average R, n = events).
Gates: per-event pooled 2010-24 mean net R > 0 at fx_costs v3 base AND stress, event-level t >= 2.0, >= 60% of years
positive, D 2010-17 and V 2018-24 both > 0. Control (reported): same rule on the 7 business days before each FOMC day.
No parameter changes after running.
