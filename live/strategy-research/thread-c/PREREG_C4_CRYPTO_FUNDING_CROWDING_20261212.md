# Thread C batch C4: crypto perpetual-funding crowding, contrarian (pre-registered 2026-12-12 ~12:35 UTC)
Written before any funding-rate statistic was computed. Only a 2-row API connectivity check has been seen.

## Idea and lane
When perpetual-futures funding is extremely positive, leveraged longs are crowded and later liquidations or unwinds push
prices down. Extremely negative funding is the opposite. The signal is futures positioning data that no thread has used
(lane A tested CFTC COT on FX: no effect; crypto funding is a different market and data source). It is traded on FundedNext
crypto CFDs at daily resolution. It is not price trend or carry (A), and not intraday, stocks, ML or pairs (B).

## Data (free, Binance public API, fetched in the laptop's browser pane; computed there by code saved as
code/c4_browser.js, with results saved to results/C4_*)
- Funding: fapi.binance.com/fapi/v1/fundingRate, 8-hourly. Daily klines: api.binance.com/api/v3/klines 1d (UTC days).
- Universe (fixed): BTC, ETH, XRP, LTC, ADA, DOGE, BNB, SOL vs USDT. A symbol enters once it has 120 days of funding history.
- Periods: D = 2020-01-01..2022-06-30, V = 2022-07-01..2024-12-31. 2025+ is sealed (not fetched).

## Signal (computed at a UTC day's close, entry at the next day's open)
f3 = mean of the last 9 funding prints (3 days). z = (f3 - mean of f3 over the prior 90 days) / sd over the same 90 days.
Short if z >= +Z, long if z <= -Z. Hold T days (exit at the open T days after entry) or stop at k = 3 x ATR14 (daily
high/low; stop checked on daily high/low, gap-through fills at the open). One position per symbol at a time.

## Variants (4, all counted): Z in {1.5, 2.0} x T in {3, 7}. Pooled across symbols. Max 4 open at once (first come, first served).

## Costs (FundedNext crypto CFD terms not verified -> conservative)
Per side: spread 0.05% + commission 0.035% + slippage 0.02%. Financing -0.06%/day on BOTH sides (~22%/yr). Stress: all x2.
R = net move / stop distance. Size feasibility at $37.50 with a 0.01-lot minimum (assume 0.01 lot = 0.01 coin for BTC/ETH,
1 coin for XRP/ADA/DOGE, 0.01 for BNB/SOL/LTC... recorded as an assumption): skip trades whose minimum size risks > $37.50.

## Gates (protocol standard)
D: n >= 60, mean R > 0, t >= 2. V (only for D-passers): BH q 0.10 across the 4 variants on V one-sided p; V mean > 0 at base
AND stress; n >= 40; >= 2 of 3 V years positive; the other T at the same Z also has V mean > 0 (neighbour check).
Survivor -> shared challenge_sim.py + candidate for the 2025-26 holdout. Labels: NO-GO / VALIDATED-HOLDOUT-PENDING.
