# Search B batch 17: Tokyo 9:55 JST fix / gotobi days, USD-JPY flows (pre-registered 2026-12-12, before any result). FX only.
Logic: Japanese importers buy USD at the Tokyo fix (9:55 JST = 00:55 UTC), heaviest on gotobi days (5th, 10th, 15th,
20th, 25th and month-end; if not a weekday, the prior weekday). Pre-fix entries fall in the 20:00-01:00 UTC no-trade
window (unreliable spreads), so only the after-fix leg is tested: enter at 01:00 UTC.
Units: USDJPY alone; JPY4 pooled = USDJPY, EURJPY, GBPJPY, AUDJPY (crosses from the new-symbol export, 2.0-pip table
spread). Days: gotobi, non-gotobi, all weekdays. Side: short JPY-crosses' base vs JPY reversal (short = fade the
pre-fix USD buying) or long. Exit after 2 h or 4 h. Stop 0.5 x daily ATR14. 2 units x 3 x 2 x 2 = 24.
D 2015-2017 (cross clock verified from 2015), V 2018-2024, >= 4 of 7. Costs/sizing as batch 16.
