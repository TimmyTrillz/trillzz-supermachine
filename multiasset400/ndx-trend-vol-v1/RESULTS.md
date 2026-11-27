# NDX-TREND-VOL-V1 data preflight — blocked

**Status:** STOPPED before price analysis. This is a source-access preflight only. No signal returns, trade outcomes, or directional performance were computed.

## Frozen candidate and scope

The strategy parameters are frozen in the parent shared register and the earlier conversation: long only; 16:00 New York daily bars from completed bid/ask bars; close above SMA(100) and 20-day realized volatility below its trailing 252-day median; enter at first ask at/after 09:35 New York next session; fixed stop at entry minus 2 × signal-day Wilder ATR(20), checked against bid; exit on stop, next session at/after 09:35 bid after a false filter at 16:00, or the 20-trading-day time stop. One position at a time. User-specified risk cap is $20 per trade including stressed stop costs. Preflight lot cases are 0.01/0.01 and 0.10/0.10 minimum/step, both labelled assumptions. Contract size 10 is the supplied verified value. Financing is an assumption: 8% and 16% annualized, charged nightly, with Friday triple swap. Neither a local broker symbol specification nor broker-specific financing was found in this preflight.

Requested development blocks are A: 2015-01-01–2017-12-31 and B: 2018-01-01–2020-12-31. 2021 onward was not accessed. The $4,900 equity floor ($100 drawdown allowance), $8.89 per-trade screen, and $400/180-weekday feasibility screen remain unchanged.

## Symbol and downloader

The Dukascopy instrument identifier found in an external Dukascopy instrument-catalog mirror is `USATECHIDXUSD`, displayed as `USATECH.IDX/USD` / “USA 100 Technical Index”. The mirror lists historical availability beginning before 2015. This is corroborating catalog evidence, not a direct response from Dukascopy's own instrument list; direct confirmation remains pending.

Copied `gold-ny-rejection/download_dukascopy.py` to this folder and changed only the symbol/archive directory. The copied code requests `{date}_ticks.bi5` daily tick files, not the requested M1/hourly bid and ask candles, so it was deliberately not run for this study. This mismatch is documented rather than silently treating ticks as candles.

## Access probe and gate

Attempted a single public M1 bid-candle file at:

`https://datafeed.dukascopy.com/datafeed/USATECHIDXUSD/2015/00/05/BID_candles_min_1.bi5`

The first attempt timed out. After a 30-second backoff, the request returned HTTP 429 with a 109-byte response. After a further 60-second cooldown, the connection was reset before a response. No candle payload was received; temporary sample and header files were removed. No data archive, dataset SHA256 manifest, hourly coverage report, 16:00 New York bars, signal count, or preflight metrics can therefore be produced. The exact blocker is the provider refusing or resetting even a single sample candle request from this environment.

## Results

| Required item | 0.01 min/step assumption | 0.10 min/step assumption |
|---|---:|---:|
| Signal days / size-infeasible share | Not measured | Not measured |
| Median stop distance | Not measured | Not measured |
| Executable trades per 180 weekdays | Not measured | Not measured |
| Median hold / financing cost at 8% and 16% | Not measured | Not measured |
| Preflight ceiling net/trade | Not measured | Not measured |
| $8.89/trade and $400-within-$100-floor screens | Not evaluated | Not evaluated |
| Smallest risk cap making 90% of signals sizeable | Not measured | Not measured |

**Verdict:** preflight blocked; no pass/fail verdict on strategy economics. Do not treat this as evidence for or against the candidate. Resume only when Dukascopy candle files can be retrieved with a documented retry/backoff policy, both bid and ask series, timestamped coverage, and reproducible hashes.

## Owner-limit update (2026-11-27)

The $20 risk, $4,900 floor, and $8.89/trade hurdle stated above preserve the original preflight request and are historical only. They do not qualify the candidate. Any resumed preflight must use the current owner-set $25 per-trade risk, $50 aggregate open risk, $10,000 gross notional cap, $1,250 margin cap, $100 daily loss and $4,700 floating-equity floor from `SHARED-STRATEGY-REGISTER.md`. Recompute the $400/180-weekday minimum $/trade from the executable fill projection under those limits. This update does not change the data-access blocker or create a test result.
