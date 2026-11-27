# S004 equity-index data provenance and feasibility

Date: 2026-11-20. Model: claude-opus-5-5.

**Script:** `src/s004_equity_sources.py`. Each URL must carry a server-side end date ≤ 2024-12-31; relative-observation
queries are refused (tested). **Manifest:** `external_data/raw/equity/EQUITY_MANIFEST.jsonl` (sha256, URL, retrieval
time).

**Incident:** during source discovery, one ECB metadata probe without an end date returned 2026-10 monthly-average
equity values. They were not used. See `outputs/s004/DATA_ACCESS_INCIDENT_LOG.md`.

## Requirement
The draft's signal needs, for **every** block (USD, EUR, GBP, AUD, NZD):
- a **daily** close on the second-last business day of each month;
- the close at the start of that month.

Monthly averages or month-end-only values cannot reproduce it.

## Sources checked
| Block | Provider / index | Coverage | Currency; price vs total return | Timestamp | Licence and terms | Sample downloaded | Usable for S004? |
|---|---|---|---|---|---|---|---|
| USD | FRED (St. Louis Fed): **SP500** (S&P 500) | About the last 10 years only (FRED rule); covers 2023-24 | USD; **price** index | US close (16:00 New York) | FRED terms; series notice: S&P Dow Jones Indices copyright, reproduction needs permission. **Kept locally, not redistributed** | 2024-10-01..2024-12-31, 66 rows, sha256 `02c6a9bd…` | **Yes** (daily) |
| USD | FRED: **NASDAQCOM** (Nasdaq Composite) | 1971 → | USD; **price** | US close | Nasdaq copyright notice; kept locally | 2024-10..12, 66 rows, sha256 `52cbeba3…` | Yes (alternative; not the paper's total-market index) |
| EUR | ECB Data Portal FM: **Euro Stoxx 50** (`FM.M.U2.EUR.DS.EI.DJES50I.HSTA`) | Long history | EUR; price; **monthly average of closes** | n/a | ECB reuse policy (Refinitiv-sourced) | 2024-10..12, 3 rows, sha256 `a594f86b…` | **No:** monthly averages only. The daily key returns 404 |
| GBP | Official free daily FTSE index | none found | - | - | FTSE Russell data is proprietary; the Bank of England does not publish it | - | **No** |
| AUD | RBA statistical table F18 (S&P/ASX 200) | Month-end values only | AUD; price | end of month | RBA copyright (free reuse with attribution) | not downloaded (unsuitable frequency) | **No:** no second-last-day close |
| NZD | Official free daily NZX index | none found | - | - | NZX data is proprietary | - | **No** |

**Not used (terms not verified as permitting this use):**
- third-party aggregators, such as Yahoo Finance, Investing.com and Stooq;
- index-provider websites (STOXX, FTSE Russell, S&P/ASX, NZX).

No scraping was attempted.

**Not exhaustive:** other national statistics sites (for example, the Bundesbank time-series database) were not checked.
A complete official-source survey would be needed before declaring the data permanently unavailable.

## Other data used
**UK bank-holiday calendar:**
- source: `https://www.gov.uk/bank-holidays.json` (Open Government Licence);
- sha256 `538b3482…`, in `external_data/raw/calendar/`;
- only the 2023-24 England-and-Wales dates are used. It is a calendar, not price data.

## Conclusion
- **Only the USD block** has free, licence-compatible daily data.
- **EUR, GBP, AUD and NZD fail.** The paper's cross-sectionally relative signal therefore cannot be built from
  free, legally usable sources found in this round.
- Gate Q3 fails (S004_POWER_GATE.md).
- A USD-only signal would be a **different hypothesis**, created because of data availability. It is not adopted.
