# Dukascopy S&P 500 CFD coverage preflight

**Verdict: blocked at data access.** The synchronized coverage gates are unverified. The EUR/USD outcome stage stayed closed and November 2026 onward stayed sealed.

## Source verification

Dukascopy Bank identifies **USA500.IDX/USD** as its US 500 Index CFD. Dukascopy’s historical export documents bid and ask prices. The legacy public tick URL uses the key `USA500IDXUSD`. Every tested cash-open file on the direct host returned HTTP 429 and directed requests to Dukascopy’s historical data instructions. The www host redirected to the same public feed and the freeserv probe also returned HTTP 429. Dukascopy’s linked instructions describe its current daily tick archive as AWS S3 Requester Pays. It requires authorized AWS credentials and can incur charges. Availability of the exact instrument prefix in that archive is still unverified. See [contract specification](https://www.dukascopy.com/swiss/english/cfd/markets/indexes/USA500.IDX-USD), [historical export](https://www.dukascopy.com/api/data/get/historical-data-export) and [archive instructions](https://wiki.dukascopy.com/en/development/data-export/).

## Coverage

The no-account export was checked separately on 27 November 2026. Dukascopy’s [public historical export widget](https://www.dukascopy.com/api/data/get/historical-data-export) displayed “Widget is temporary unavailable” in the browser. Its underlying public service responded to the instrument lookup and sample tick query with HTTP 202, an AWS WAF challenge header and an empty response. No AWS profile or credentials were configured locally. No new tick payload was obtained.

The audit enumerated all 961 scheduled opens from the pinned calendar and independently recomputed 09:30 New York in UTC. All 961 anchors agreed with the archived EUR/USD audit. The archive supplied EUR/USD quote endpoints on 955 dates. Coverage requires both instruments to have a valid bid/ask tick within 10 seconds after 09:30 and a valid tick in the 10 seconds strictly before 09:45. The audited opens were at 13:30 or 14:30 UTC according to New York daylight saving time.

| Development period | Scheduled opens | EUR/USD endpoints | Index files checked | Synchronized floor | Coverage gate |
|---|---:|---:|---:|---:|---|
| 2023 | 250 | 249 | 0 | 85% | Unverified |
| 2024 | 252 | 249 | 0 | 85% | Unverified |
| 2025 | 250 | 249 | 0 | 85% | Unverified |
| 2026 through October | 209 | 208 | 0 | 85% | Unverified |
| All dates | 961 | 955 | 0 | 90% | Unverified |

Zero synchronized windows were verified. The index payload was inaccessible, so the study cannot estimate actual source coverage or quote skew. The 2025 coverage result for the previous MetaQuotes-Demo US500 proxy does not apply to Dukascopy.

## Decision

Coverage did not clear preflight. The signal rules, costs and control matching were deferred under the requested sequence. Stressed eligible frequency, match coverage, gross and net returns, paired increment, excursions and clustered uncertainty were not measured. Earlier studies, the $12.50 planned risk and the Stellar Lite gates remain archived.

The local audit takes a folder with the documented daily tick paths and needs no network, broker terminal or access to EUR/USD forward quotes. It records each expected index filename, timestamps as offsets from the cash open, missing or invalid files, SHA-256 digests of available files and cross-feed timing skew. Quote validation uses raw bid/ask integers so the coverage test does not depend on a price divisor. Confirm the archive’s instrument mapping before using any supplied files.

```powershell
python sp500-source-study/audit.py --archive-root .mt5/dukascopy-daily
```

[Source probe log](artifacts/source-probes.json) · [Date-by-date coverage](artifacts/coverage.jsonl) · [Coverage summary](artifacts/coverage-summary.json) · [Next prompt](NEXT-PROMPT.md)
