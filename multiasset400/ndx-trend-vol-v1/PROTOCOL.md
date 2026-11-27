# NDX-TREND-VOL-V1 preflight protocol

## Frozen data rules

- Instrument: Dukascopy USA 100 Technical Index, expected datafeed symbol `USATECHIDXUSD`; do not substitute another broker or instrument silently.
- Required history: M1 or hourly bid and ask candles for 2015-01-01 through 2020-12-31. Retain provider files, record each SHA256 and the full expected-versus-observed coverage (missing hours/days). Never forward-fill, interpolate, or synthesize bars.
- Build session daily bars ending at 16:00 America/New_York, with DST applied using the IANA timezone database. Only completed source candles may contribute.
- Before bulk retrieval, fetch a small sample and validate format, quote side, timestamp unit, timezone, price scaling, and bid/ask availability. On HTTP 429 or transient failures, back off exponentially with jitter and persist a resumable manifest. Limit concurrency; never retry 404s as rate limits.
- Keep 2021 onward sealed and untouched.

## Frozen signal and risk rules

Use only the strategy definition frozen in the shared register. At the 16:00 New York close, require close > SMA(100) and 20-day standard deviation of daily log returns below the trailing 252-day median of that volatility series. Enter next session at the first ask at/after 09:35 New York. Stop = entry − 2 × signal-day Wilder ATR(20), never widened, evaluated on bid; gaps fill at first observed bid. Exit at the stop, at next session first bid at/after 09:35 after the 16:00 filter turns false, or at the 09:35 bid 20 trading days after entry. Reentry only on the subsequent eligible session. One position at a time.

Apply the owner-set limits in `SHARED-STRATEGY-REGISTER.md`: at most $25 per trade including stressed costs to the stop; $50 aggregate open risk; $10,000 gross notional; $1,250 margin; $100 daily loss including floating losses; and $4,700 floating-equity floor. Use the 0.01/0.01 minimum/step as an account assumption until verified; retain 0.10/0.10 only as the explicitly requested lot sensitivity, not as the current account specification. Contract size 10 is the user's supplied verified input. Financing is labelled assumption at 8% and 16% annually on notional, nightly, with Friday triple swap. Charge both stipulated fee models, stressed spread and slippage, and weekend gaps. The earlier frozen $20 risk and $4,900 floor are historical only and superseded for any new calculation.

## Preflight outputs only

For blocks A (2015–2017) and B (2018–2020), and each lot assumption, report coverage and missing hours; signal dates and size-infeasible share; median stop points and dollars at minimum lot; executable trades per 180 weekdays after every owner-set constraint; median holding days and swap cost; the already-frozen preflight-ceiling net per trade; matched-exposure and full-block always-long benchmarks; maximum marked-equity drawdown versus the $4,700 floor and the $100 daily loss limit; and whether $400 in 180 weekdays is feasible within the $300 equity drawdown and all other owner limits. Recalculate the required $/trade as $400 divided by the projected executable fill count produced under these limits; the earlier $8.89 figure is historical and must not be reused. Also report the smallest risk cap allowing 90% of signals to size, as a diagnostic only, without changing the owner's $25 limit.

The ceiling is a feasibility bound, not a strategy result: subject to executable fills, sizing and account limits, take the best risk-eligible outcome available at each eligible date under the frozen ceiling definition or zero, then apply the common projected count floor(180 × slower executable-date-per-weekday frequency). Do not report actual candidate P&L, directional returns, or performance claims in this preflight.

## Current stop condition

Do not build bars or calculate preflight metrics until a valid bid and ask candle sample has been retrieved and validated. The first single-file M1 bid probe returned HTTP 429 after a 30-second backoff. Resume acquisition conservatively, honoring provider rate limits and recording each response. No sealed period may be queried.
