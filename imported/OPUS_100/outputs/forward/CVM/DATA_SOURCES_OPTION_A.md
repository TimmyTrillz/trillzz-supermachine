# Option A: current official replacements for the stale CVM inputs (research only; nothing downloaded), 2026-11-27

- **Owner decision:** "Yes, option A".
- **Method:** public pages were read on 2026-11-27, read-only. No files were downloaded.
- **Overlap comparison:** "how close to the old series" can only be measured on the data itself. That runs automatically after an approved download (rule below), so no value is guessed here.

| # | Replaces (stale) | Proposed source | Series / table | Frequency, base | Latest seen | Licence | Fit to the sealed definition |
|---|---|---|---|---|---|---|---|
| 1 | UK CPI (OECD, ends Mar 2025) | **ONS** | **D7BT** "CPI INDEX 00: ALL ITEMS 2015=100" (dataset MM23) | monthly, 2015=100 | Oct 2026 (released 18 Nov 2026) | Open Government Licence v3.0 | same statistic (UK CPI all items); OECD's series was built from it |
| 2 | Canada CPI (OECD, ends Mar 2025) | **Statistics Canada** | table **18-10-0004-01**, all-items Canada (vector v41690973, unconfirmed on the page) | monthly, NSA, base 2002=100 (to be confirmed) | Oct 2026 (16 Nov 2026) | Statistics Canada Open Licence (free; source notice required) | same statistic; different base, so it is spliced (see below) |
| 3 | Swiss CPI (OECD, ends Apr 2025) | **Swiss FSO** (statistik.admin.ch) | LIK total index, **LIK25B25** (Dec 2025=100), detail since 1982 | monthly | Oct 2026 = 101.7 (from a summary, not verbatim) | FSO terms of use, **not yet read** | same statistic; new base, so it is spliced |
| 4 | Japan CPI (OECD, ends Jun 2021) | **Statistics Bureau of Japan / e-Stat** | CPI all items, 2020-base time series (tstat 000001150147); headline moved to the 2025 base in Aug 2026 | monthly | not confirmed | Public Data License v1.0 (CC BY 4.0-compatible; commercial use allowed) | same statistic; spliced. **Adds JPY value back from mid-2021**, which the backtest did not have |
| 5 | Australia CPI (OECD quarterly, ends Q1 2025) | **ABS** 6401.0 | quarterly all-groups (now in tables 17/18 of the monthly release); series A2325846C (not visible on the page) | quarterly (a monthly CPI also exists from Oct 2025; **not used**, to keep the sealed quarterly rule) | Sep quarter 2025 is the last quarterly-only release; quarterly tables continue | ABS "Creative Commons" link (CC BY 4.0 expected, **not confirmed**) | same statistic; spliced |
| 6 | NZ CPI (OECD quarterly, ends Q1 2025) | **Stats NZ** | CPI all groups (CPIQ.SE9A expected) | quarterly | Sep 2026 quarter released | CC BY 4.0 expected, **not confirmed** | **NOT CONFIRMED**: the pages render by JavaScript and no values were readable |
| 7 | UK 3-month interbank rate (OECD, ends Jan 2026) | **Bank of England** | **IUMASOIA**, monthly-average SONIA | monthly | 31 Oct 2026 = 3.7333% (31 Jan 26: 3.725; 30 Sep 26: 3.7305) | Open Government Licence v3.0, plus the SONIA attribution statement | **close, not identical:** SONIA is an overnight rate, while the old series was a 3-month rate (gap usually under about 0.3 pp). No 3-month BoE series was verified |
| 8 | Euro-area 3-month rate (OECD, ends Jan 2026) | **ECB Data Portal** | 3-month Euribor monthly average, key FM.M.U2.EUR.RT.MM.EURIBOR3MD_.HSTA | monthly | **NOT CONFIRMED**: the ECB site returned 503/404 twice | ECB reuse policy (expected free with attribution; not read) | same concept as the old series |
| 9 | US CPI October 2025 (missing) | none | BLS did **not publish** October 2025 CPI because of the 2025 government shutdown (FRED shows a blank; BLS Q&A notice dated 17 Dec 2025) | | | | **cannot be filled.** The sealed missing-data rule applies: value is missing for signal month 2025-12 only |

## Rules for using them (proposed; nothing applied yet)
- **Splicing new bases:** each new series is put on the old series' base using the ratio at the **last month both series have**. Values before the splice month stay exactly as in the sealed history file.
- **Overlap check (automatic, before any use):** on all overlapping months, month-on-month changes must agree with the old OECD series within **0.15 percentage points** in at least 90% of months. Any source that fails is not used, and that currency stays missing.
- **Rates:** live rows keep FA1, the latest published value carried forward at most 3 months. The UK switches to SONIA from Feb 2026, disclosed as amendment FA2.
- **Scope:** live inputs only. These files are never used to evaluate any strategy.
- **Licences:** before download, confirm each unconfirmed licence (FSO, ABS, Stats NZ, ECB) on its own terms page.

## EXACT download list for approval (re-checked 2026-11-27; nothing downloaded)
| # | Source | Exact URL | Size | Format | Licence (read) | Ready? |
|---|---|---|---|---|---|---|
| D1 | ONS D7BT, UK CPI | https://www.ons.gov.uk/generator?format=csv&uri=/economy/inflationandpriceindices/timeseries/d7bt/mm23 | not stated (estimate under 30 KB) | CSV | Open Government Licence v3.0 | **ready** |
| D2 | ABS Table 17, quarterly all-groups CPI | https://www.abs.gov.au/statistics/economy/price-indexes-and-inflation/consumer-price-index-australia/oct-2026/6401017.xlsx | **78.58 KB** (stated) | XLSX | **CC BY 4.0** (ABS copyright page) | **ready** |
| D3 | Statistics Canada 18-10-0004-01, whole table | https://www150.statcan.gc.ca/n1/tbl/csv/18100004-eng.zip | **not stated** (likely several MB: every CPI component since 1914) | ZIP of CSV | Statistics Canada Open Licence | ready; only the all-items Canada row is kept |
| D4 | Bank of England IUMASOIA, monthly-average SONIA | BoE database viewer, the same URL already read (`fromshowcolumns.asp?...SeriesCodes=IUMASOIA...&CSVF=TT`); its values are shown as an HTML table. A CSV export link was **not verified** | under 10 KB | HTML table | Open Government Licence v3.0 + SONIA attribution | ready (HTML) |
| — | Swiss FSO LIK25B25 | **no direct file URL found** (asset IDs only) | — | — | **non-commercial reuse with attribution; commercial use needs BFS written permission** | **not ready.** The licence may not fit if this ever trades for money |
| — | Japan e-Stat CPI (2020 / 2025 base) | listing pages only (tstat 000001150147 / 000001243876); exact file not identified | — | — | Public Data License v1.0 | not ready |
| — | ECB 3-month Euribor | the site returned 503 on all three passes | — | — | not read | not ready |
| — | Stats NZ CPI | the pages render by JavaScript; nothing readable | — | — | not read | not ready |

**If only D1–D4 are approved:**
- **GBP:** gets value and carry back, so it is tradable again.
- **CAD and AUD:** their value signal becomes current.
- **Still missing:** CHF and JPY value (stale/missing), NZD value (stale) and EUR carry (missing). The bot is closer to the tested strategy, but not fully there.
- **The remaining four** are retried in a later step.

## Original download plan (superseded by the exact list above)
About 6–8 small files, each under 1 MB:
- ONS D7BT;
- StatCan 18-10-0004-01 (the all-items Canada vector only, if the download allows it);
- FSO LIK25B25 total index;
- e-Stat 2020-base and 2025-base all-items CPI;
- ABS quarterly all-groups table;
- Stats NZ quarterly CPI CSV;
- BoE IUMASOIA;
- ECB 3-month Euribor.

**Exact file URLs and sizes will be listed before downloading. The ECB and Stats NZ entries need a successful page read first.**
