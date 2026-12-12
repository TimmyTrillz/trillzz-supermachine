# C13: daily FX-fix USD pattern (pre-registered 2026-12-12, before any return was computed)
Directive TB-EXEC-002 Search C item "higher-frequency mechanisms supported by an economic explanation". FX only.
Source mechanism: Krohn, Mueller and Whelan (2024, Journal of Finance), "Foreign exchange fixings and returns around
the clock": the USD appreciates in the hour(s) before major daily fixes and depreciates after them, every trading day,
because dealers pre-hedge net USD purchases for fix orders and unwind after.
Registry check: B batch 16 = month-end London fix only; B batch 17 = Tokyo fix only; F7 (HR batch 1) = single-hour
time-of-day rules per pair without a fix anchor or USD-basket pooling. C13 tests the DAILY London 4pm and ECB 14:15 CET
fixes, pooled as a USD basket, and excludes month-end days in one arm so it is not the month-end mechanism.

Fixes: London WM/R 16:00 Europe/London; ECB reference 14:15 Europe/Berlin; both converted to UTC with DST.
Units: FX7 = EURUSD GBPUSD AUDUSD NZDUSD USDJPY USDCAD USDCHF, each traded in the USD direction (long USD = sell
EUR/GBP/AUD/NZD-USD, buy USD-JPY/CAD/CHF). One position per pair.
Legs: pre = long USD from fix - W to the fix bar open; post = short USD from the first bar opening >= fix + 15 min
(after the 5-min window) to W later. W = 1 h or 2 h. Days: all weekdays, or excluding the last 2 weekdays of each month.
Variants: 2 fixes x 2 legs x 2 W x 2 day sets = 16. Holm over 16. Stop 0.5 x daily ATR20. Costs, sizing, D/V split
(D 2010-17, V 2018-24), gates and robustness exactly as C10.
