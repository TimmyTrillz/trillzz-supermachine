# PREREG C7 — M36 macro surprise vs consensus with free data (thread C, 2026-12-12)
## Why now
M36 was parked since 2026-11-27 because consensus forecasts looked paid-only (FMP ~$69-100/mo, Trading Economics). A free archive exists: ForexFactory calendar history (actual, forecast, previous; US Eastern times) published as a public GitHub dataset, 2010-01..2023-03 (data/ff_calendar, SOURCE.md, SHA256.txt). Live/forward use would read the free MT5 built-in calendar instead. Nothing from this archive has been tested before.
## Data
- Calendar: data/ff_calendar (161 monthly files). Events used: Impact "High Impact Expected" (and "Medium" where stated), numeric Actual and Forecast both present, currency in {USD, EUR, GBP, JPY, AUD, NZD, CAD, CHF}. Excluded: Crude Oil / Natural Gas inventories, auctions, anything without numeric values.
- Value parsing: strip %, K, M, B, T suffixes (same unit for actual and forecast in a row). Direction: +1 (higher = good for the currency) except descriptions containing "Unemployment Rate", "Unemployment Claims", "Claimant Count", "Unemployment Change" (-1 when it is a count of unemployed; "Employment Change" stays +1).
- Surprise s = dir x (actual - forecast). Standardized z = s / stdev of that event's previous surprises (needs >= 8 prior releases; else z = NaN, the event still counts for sign-only rules).
- Prices: thread-c/data/mt5_fx M15 BID + spread (EURUSD, GBPUSD, AUDUSD, NZDUSD, USDCAD 2010-2023; USDJPY, USDCHF 2012-2023). Server time converted to UTC with the core.py DST rule; ET converted to UTC with America/New_York.
## Instruments
Currency -> pair: EUR EURUSD, GBP GBPUSD, AUD AUDUSD, NZD NZDUSD, CAD USDCAD, JPY USDJPY, CHF USDCHF. USD releases trade EURUSD and USDJPY.
## Family E1 — post-release drift (event)
- Entry at the open of the first M15 bar >= release time + 30 min (skips the spike). Position: buy the releasing currency if s > 0, sell if s < 0 (s = 0 no trade).
- Exit after H hours (open of first bar >= entry + H), or at the stop: 1.5 x ATR20 (daily UTC bars known at entry). One position per pair; later signals while open are skipped. Releases between 20:00 and 01:00 UTC skipped (rollover).
- Variants (8): impact {High, High+Medium} x H {4, 24} x size filter {all, |z| >= 1}.
## Family E2 — surprise-index drift (slow, cross-sectional)
- SI_c(t) = sum of z over the currency's High+Medium releases in the last W calendar days (z NaN -> skipped). Score per pair = SI_base - SI_quote (USD side uses SI_USD).
- Every Monday 08:00 UTC: rank the 7 pairs by score; long the top 2, short the bottom 2 (pair orientation), hold K weeks (exit Monday 08:00), stop 3 x ATR20. Max 4 open; no overlap per pair (with K=4, rebalance only every 4th Monday).
- Variants (4): W {30, 90} x K {1, 4}.
## Costs (FundedNext view)
Spread max(bar spread, table EURUSD 1.0, GBPUSD 1.4, AUDUSD 1.2, NZDUSD 1.6, USDJPY 1.0, USDCAD 1.6, USDCHF 1.6 pips); slippage 0.3 pip/side; E1 extra news slippage 1 pip; commission $0.14 per 0.01 lot round trip; extra 1 pip if stopped; swap -0.5 pip/night (x3 Wed). Stress: spread x1.5, slippage x5/3, news slippage 2 pips, swap x1.5. Sizing feasibility: 0.01-lot stop risk <= $37.50 else skip.
## Periods
D = 2010-01-01..2016-12-31; V = 2017-01-01..2023-03-31. 2023-04+ has no archive data; forward test would use the MT5 calendar. 2025+ sealed regardless.
## Gates (12 variants; Holm over 12 for G1)
- G1: V mean net R > 0 base and stress; month-clustered t >= 2 (Holm p <= 0.05).
- G2: V random-direction twin test (1,000 sign flips of gross, seed 20261212) p <= 0.05.
- G3: >= 4 of 6 full V years (2017-2022) net positive.
- G4: D mean net R > 0 (base).
- G5: shared challenge_sim bootstrap at $37.50 (365 d): pass >= 2x the zero-edge (demeaned) reference and breach <= 25%.
- Report per variant: net $ at $37.50, max drawdown, trades/month, pass and breach odds.
- Pass all -> candidate for a forward shadow test on the MT5 calendar. Otherwise NO-GO. No changes after hashing.
