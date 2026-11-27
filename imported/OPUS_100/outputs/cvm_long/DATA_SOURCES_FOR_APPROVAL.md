# CVM long-history data: download list for OWNER APPROVAL (nothing downloaded yet), 2026-11-26

All series below were checked on their public FRED pages (read-only) on 2026-11-26. **Nothing has been downloaded.**

**Proposed method:** one CSV per series from `https://fred.stlouisfed.org/graph/fredgraph.csv?id=<ID>&coed=2024-12-31`. The `coed` parameter **cuts the file at 2024-12-31, so no 2025–2026 value is ever downloaded**; the loader also asserts this.

**Expected sizes** (estimated; FRED pages don't show them):
- daily series 1971–2024: about 0.3 MB each;
- monthly: about 15 KB each;
- quarterly: about 5 KB each.

**Total:** about 2.5 MB over 23 files.

**Start dates are not shown on FRED's series pages.** They will be read from the files, recorded, and handled by the sealed missing-data rule.

## Files
| # | Series ID | What | Source | Licence on FRED page | Frequency | Ends | Used for |
|---|---|---|---|---|---|---|---|
| 1 | DEXUSAL | USD per AUD | Federal Reserve H.10 | Public domain, citation requested | Daily | 2026-11-20 | month-end prices, momentum, value, stop checks |
| 2 | DEXUSNZ | USD per NZD | Federal Reserve H.10 | Public domain | Daily | 2026-11-20 | same |
| 3 | DEXUSUK | USD per GBP | Federal Reserve H.10 | Public domain | Daily | 2026-11-20 | same |
| 4 | DEXJPUS | JPY per USD | Federal Reserve H.10 | Public domain | Daily | 2026-11-20 | same |
| 5 | DEXSZUS | CHF per USD | Federal Reserve H.10 | Public domain | Daily | 2026-11-20 | same |
| 6 | DEXCAUS | CAD per USD | Federal Reserve H.10 | Public domain | Daily | 2026-11-20 | same |
| 7 | DEXUSEU | USD per EUR (from 1999) | Federal Reserve H.10 | Public domain | Daily | 2026-11-20 | same |
| 8–15 | IR3TIB01USM156N, …AUM…, …NZM…, …GBM…, …JPM…, …CHM…, …CAM…, …EZM… | 3-month interbank rate, monthly average | OECD Main Economic Indicators | Copyrighted, citation required | Monthly | GB/EZ Jan 2026, JP Sep 2026, others Oct 2026 | carry signal and carry accrual |
| 16 | CPIAUCNS | US CPI, all items | US Bureau of Labor Statistics | Public domain | Monthly | Oct 2026 | value (US price level) |
| 17–18 | AUSCPIALLQINMEI, NZLCPIALLQINMEI | CPI, Australia / New Zealand | OECD MEI | Copyrighted, citation required | **Quarterly** | Q1 2025 | value |
| 19–22 | GBRCPIALLMINMEI, CHECPIALLMINMEI, CANCPIALLMINMEI, JPNCPIALLMINMEI | CPI, UK / Switzerland / Canada / Japan | OECD MEI | Copyrighted, citation required | Monthly | 2025, **but Japan ends Jun 2021** | value |
| 23 | CP0000EZ19M086NEST | Euro-area HICP (from 1996) | Eurostat via FRED | **not yet checked; verify the page before download** | Monthly | ? | value (EUR, from 1999) |

## Known gaps (handled by the sealed rules, not by improvising)
- **German mark before 1999.** FRED's DEM series is a monthly *average* (EXGEUS, discontinued 2001); there is no daily DEM on FRED (DEXGEUS gives 404); and no free daily Bundesbank USD/DEM series was found. **Europe therefore enters only in 1999, as EUR**: 6 currencies in 1976–1998, 7 from 1999. A monthly average would bias momentum, so it is not used.
- **"Monthly" H.10 exchange rates on FRED are monthly averages.** They are **not used**. Month-end prices come from the daily series.
- **Japan's CPI ends in June 2021.** JPY's value signal is missing from then on, and the missing-signal rule applies: average the signals that are available.
- **Interest-rate start dates are unknown until download.** Some OECD series may start after 1976, possibly Japan. A currency's carry signal is missing until its rate starts.
- **No real historical swap rates exist.** Carry accrual uses the interbank rate gap, minus **today's** MT5-demo swap markup (disclosed limitation).

## Licence notes (FRED legal page, read 2026-11-26)
- **Scope:** FRED content is licensed for **personal, non-commercial use**. Third-party series (OECD, Eurostat) are tagged "Copyrighted: citation required".
- **Restrictions:** the terms restrict putting FRED content into a database or compilation for others, and caching it.
- **Our use:** the files stay local, are used only for your own research, are never redistributed, and every source is cited.
- **Your decision:** if you plan any commercial use, check the terms with each data owner first.

## What I need from you
Reply **"approve the download list"** to approve all 23 files as listed, or name any to drop. Downloading them is a separate action that I will only take after your approval.
