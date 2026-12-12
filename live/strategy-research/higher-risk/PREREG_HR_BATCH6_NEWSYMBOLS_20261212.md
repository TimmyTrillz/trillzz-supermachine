# Pre-registration: higher-risk branch, batch 6 — intraday on the new MT5 symbols — 2026-12-12
Written before any file of these symbols was opened (export still running). Inherits HR costs/sizing (B = $50), fill
bans and selection rules; data, cost and period rules for these symbols follow PREREG_BATCH8_NEWSYMBOLS_20261212.md
(usable symbol-year = genuine M15; V = 2022-01-01..2024-12-31; D = all usable years before 2022, minimum 2 full years,
else untestable = fail; >= 2 of 3 V years positive; index costs = export median spread, + 0.3 point slip/side; stocks
= export median spread + 0.004%/side commission + 0.03%/side slip, swaps per batch 8; crosses = FX model, table 2.0 pips).
Baskets: IDX6 (AUS200 EUSTX50 HK50 JPN225 USTEC UK100), XFX10 (GBPAUD GBPCAD GBPJPY GBPNZD EURJPY AUDJPY EURAUD EURCHF
AUDNZD CADJPY), US13 (batch-8 list without GOOGL). Run per basket, pooled (no single-symbol variants).
Cash sessions (local time, converted with tz rules): AUS200 10:00-16:00 Sydney; HK50 09:30-16:00 Hong Kong; JPN225
09:00-15:00 Tokyo; EUSTX50 09:00-17:30 Frankfurt; UK100 08:00-16:30 London; USTEC and US stocks 09:30-16:00 New York.
Exits capped at 19:45 UTC; no entries 20:00-01:00 UTC or in the first 4 h of the week (Asian cash sessions that start
before 01:00 UTC enter at the first allowed bar).
Families (grids identical to earlier HR batches, re-used verbatim):
- IDX6 and US13: I2 cash-open gap (72/4 units -> 18 per basket), I3 cash-open range (36 per basket), I4 open-to-close
  momentum (8 per basket), I5 overnight hold (8 per basket) -> 70 per basket, 140.
- XFX10: H1 overreaction (24), H3 ATR breakout (24), H5 false break (8), H7 late-day momentum (8) -> 64.
Total 204 variants. Branch running total 4,624.

## Amendment 1 (written after file headers/coverage were reported, before any rule result)
- Coverage per the export: IDX6 -> AUS200, EUSTX50, JPN225 (2019-04+), HK50 (2019-10+) testable (D = start..2021);
  USTEC (2022+) and UK100 (2020-09..2022-12) have < 2 full D years -> untestable, counted as fails. Basket = IDX4.
- Stock spread_points are all 0 in the export, so "export median spread" is unusable: stock spread = 0.02% of price
  (stress 0.04%). Unit = 1 share. META used only from 2022-06-09 (earlier data is a different instrument).
- Index points: AUS200/EUSTX50/HK50 point 0.1, JPN225 point 1 (from price decimals). $ conversion: AUS200 x AUDUSD,
  EUSTX50 x EURUSD, JPN225 / USDJPY, HK50 / 7.8. Crosses $ conversion via the matching USD pair.
- Crosses and stocks: D = 2015-01-01..2021-12-31 (clock verified from 2015), V = 2022-2024.
- Robustness (given the weekend-gap artifact): any variant that passes selection and enters at a session's first bar
  must also have mean R > 0 in V with entry delayed by one M15 bar, or it is labelled ARTIFACT.
