# Daily 2-year government bond yields, 2009-01-01 to 2024-12-31

Downloaded 2026-12-12 15:57 UTC from official sources (exact time, URL, size and hash per file: `raw/ORIGINALS_SHA256.csv`).
Research data only. **2025+ is a sealed holdout:** no row after 2024-12-31 is saved here.

`yields2y_daily_2009_2024.csv`: `date,US,DE,GB,JP,CA,AU,CH`, percent, blank = no official value. Nothing filled or interpolated.

| Col | Source and series | Rows | First | Last |
|---|---|---|---|---|
| US | US Treasury, daily par yield curve, `2 Yr` | 4002 | 2009-01-02 | 2024-12-31 |
| DE | Bundesbank `BBSIS.D.I.ZST.ZI.EUR.S1311.B.A604.R02XX.R.A.A._Z._Z.A` (fitted Svensson curve, 2.0y residual maturity) | 4063 | 2009-01-02 | 2024-12-30 |
| GB | **none, source refused** | 0 | - | - |
| JP | Ministry of Finance `jgbcme_all.csv`, `2Y` | 3915 | 2009-01-05 | 2024-12-30 |
| CA | Bank of Canada Valet `BD.CDN.2YR.DQ.YLD` (benchmark bond) | 3994 | 2009-01-02 | 2024-12-31 |
| AU | RBA table F2 `FCMYGBAG2D`: `f02dhist.xls` to 2013-05-17, then `f2-data.csv` from 2013-09-02 | 3946 | 2009-01-02 | 2024-12-31 |
| CH | SNB cube `rendoblid`, item `2J` (Confederation spot rate) | 4022 | 2009-01-05 | 2024-12-30 |

## Refused / failed
- **GB:** Bank of England returned HTTP 403 for the yield-curve page, the nominal-curve archive zip and the statistics database. Not worked around.
- **DE:** Python's certificate list rejected the Bundesbank site (incomplete chain), so Windows curl was used with normal certificate checks on.

## Gaps
- **AU has no 2-year value from 2013-05-20 to 2013-08-30** in either RBA file.
- Other gaps longer than 5 days are holiday periods: DE 3, JP 17, CH 6, AU 1 (Easter 2011).
- Each country follows its own holidays, so many dates have some blanks.

## Cautions for research use
- These are the values published today, not point-in-time vintages. Fitted curves (DE, CH) may have been revised.
- Values are end-of-day in different time zones and published later. Lag them before using them as signals.
- Definitions differ (par, fitted spot, benchmark bond, interpolated), so compare levels across countries with care; a benchmark bond change can cause small jumps in CA.

## Trimming
Originals were hashed in memory and never saved untrimmed. Only the JP and current AU files contained post-2024 rows; other requests stopped at 2024-12-31 (the old AU file ends in 2013). Trimmed files keep the remaining lines byte-exact and may include pre-2009 rows.

`build_yields2y.py` (with `xls_min.py`, a small .xls reader) rebuilds everything. `SHA256.txt` covers every other file in the folder.
