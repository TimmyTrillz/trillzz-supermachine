# NDX-TREND-VOL-V1 — data and preflight status

**Verdict: blocked before strategy preflight. No directional returns were calculated.** Both quote sides over two full development blocks are required for stop sizing, stressed costs, equity-limit simulation and frequency projection. Available files do not meet that requirement.

## Symbol, history start and requested range

- Instrument requested: Dukascopy CFD `USATECHIDXUSD` (display name `USATECH.IDX/USD`, “US 100 Tech Index” / “USA 100 Technical Index”). Successful direct files in 2015 verify the symbol/path.
- A published Dukascopy instrument-catalog mirror lists H1 history from **2011-09-18 UTC** (some mirrors label the first regular candle 2011-09-19 UTC). This is before 2015. The retrieved January 2015 files independently confirm history existed by the requested start. No block shift is needed.
- Requested study interval: **2015-01-01 through 2020-12-31**. The hourly retrieval actually reached only January–July 2015; it stopped on the July ASK failure. August 2015–December 2020 hourly data were not attempted. The daily fallback reached only 2015 and stopped on the BID failure. 2021 onward was never accessed.

## Exact provider errors

The earlier single-file M1 sample probe targeted `https://datafeed.dukascopy.com/datafeed/USATECHIDXUSD/2015/00/05/BID_candles_min_1.bi5`: first it timed out, the 30-second retry returned HTTP 429 with a 109-byte body, and the request after a further 60-second cooldown printed:

```text
curl: (35) Recv failure: Connection was reset
```

The subsequent hourly downloader used the correct monthly candle route and attempted **one UTC month and side per request**, with an initial request plus four retries. The first implementation added 0–5 seconds of jitter to the requested 30/60/120/240-second backoffs; after discovering that deviation, I removed jitter from the downloader for any future retry. July 2015 ASK exhausted all four retries. Exact recorded exceptions, in order:

```text
URLError: <urlopen error [WinError 10060] A connection attempt failed because the connected party did not properly respond after a period of time, or established connection failed because connected host has failed to respond>
URLError: <urlopen error [WinError 10060] A connection attempt failed because the connected party did not properly respond after a period of time, or established connection failed because connected host has failed to respond>
HTTPError: HTTP Error 503: Service Unavailable
HTTPError: HTTP Error 503: Service Unavailable
HTTPError: HTTP Error 503: Service Unavailable
```

The preflight-only daily fallback then tried the 2015 annual BID file with the same retry schedule and failed. Exact recorded exceptions:

```text
HTTPError: HTTP Error 503: Service Unavailable
HTTPError: HTTP Error 503: Service Unavailable
HTTPError: HTTP Error 503: Service Unavailable
URLError: <urlopen error [WinError 10060] A connection attempt failed because the connected party did not properly respond after a period of time, or established connection failed because connected host has failed to respond>
URLError: <urlopen error [WinError 10054] An existing connection was forcibly closed by the remote host>
```

Hourly retries recovered most of January–June, but not the July ASK side. Daily ASK downloaded; daily BID did not. I stopped after those bounded failures and did not keep hammering the endpoint.

## Coverage month by month

`DATA-COVERAGE.csv` is the full 72-month ledger. Hourly counts are actual decoded records; a normal full month has every UTC hour (672, 720 or 744 according to calendar length). Daily fallback counts below show ASK records only; all six years beyond 2015 were unattempted. A month with only one side is not usable for the required bid/ask preflight.

| Month(s) | Hourly BID | Hourly ASK | Hourly status | Daily fallback |
|---|---:|---:|---|---|
| 2015-01 | 744 | 744 | Both sides | ASK 31; BID failed |
| 2015-02 | 672 | 672 | Both sides | ASK 28; BID failed |
| 2015-03 | 744 | 744 | Both sides | ASK 31; BID failed |
| 2015-04 | 720 | 720 | Both sides | ASK 30; BID failed |
| 2015-05 | 744 | 744 | Both sides | ASK 31; BID failed |
| 2015-06 | 720 | 720 | Both sides | ASK 30; BID failed |
| 2015-07 | 744 | 0 | Incomplete: ASK exhausted retries | ASK 31; BID failed |
| 2015-08–2020-12 | 0 | 0 | Not attempted after access failure | Not attempted |

The hourly archive manifest is `data/hourly/coverage.jsonl`; the daily manifest is `data/daily_approximation/coverage.jsonl`. File SHA256 values are recorded per file in those manifests. The daily 2015 ASK file has SHA256 `26af1475525f3f62ae772cb6b5c8a067184b4487b206ef09284d7c26c1d4bbba`, 365 daily records from 2015-01-01 through 2015-12-31. It is not enough to estimate the bid/ask spread or liquidating-side stop cost.

## Preflight under current owner limits

Current limits from `SHARED-STRATEGY-REGISTER.md` govern any new calculation: $4,700 floating-equity floor ($300 drawdown from $5,000), $100 daily loss including floating losses, $25 per-trade risk including stressed stop costs, $50 aggregate open risk, $10,000 gross notional, $1,250 margin, and assumed account minimum/step 0.01/0.01 until verified. Lot case 0.10/0.10 remains only a sensitivity. Financing remains an assumption of 8% / 16% annually, charged nightly with Friday triple swap.

| Requested output | Result |
|---|---|
| `size_infeasible` share at $25 risk | Not measurable: no complete two-sided history for both blocks |
| Executable fills per 180 weekdays | Not measurable: no complete signal and entry series |
| Required net $/trade | Not computable: must be $400 ÷ projected fills after applying all owner limits; projected fills unavailable |
| Swap cost per median hold at 8% / 16% | Not measurable: no executable positions or median hold |
| Best-case net per trade | Not computed: the data gate failed; no trade outcome/return scoring |
| Best-case $400 pace within $300 drawdown | Not evaluable without sizing, fills and equity path |

**Data-quality blocker:** exact 16:00 New York bars require hourly or finer quotes with complete bid/ask coverage. The daily ASK fallback is explicitly `preflight approximation: daily candles, not 16:00 New York bars`, but no daily BID was obtained. It cannot support even approximate stop sizing or spread-cost calculations. A scored test still requires proper 16:00 New York bars even if this approximation later becomes available.

## Frozen candidate and next gate

Keep NDX-TREND-VOL-V1's rules archived as defined in the shared register. This access audit does not pass or reject its economics. Resume only after obtaining complete bid and ask data for the frozen 2015–2020 blocks, recording hashes and missing hours. Then compute the preflight under current owner limits, recalculate `$400 ÷ projected executable fills`, and report ceiling feasibility without candidate directional returns. Never access 2021 onward.
