# M30-LONG amendment RA1 (2026-11-27), written BEFORE any gate number was computed

- **Problem:** the preregistration (sealed 3709a3ce) says EURUSD before 1999 = 1/DEXGEUS (USD per DEM). FRED now
  returns HTTP 404 for DEXGEUS, so the series cannot be downloaded. No other source was fetched.
- **Amendment:** EUR is **not eligible before 1999-01-05**. Before that date, the EUR/DEM positioning z-score is still
  computed (for continuity of the 156-report window), but EUR cannot be selected. The other six currencies fill the top
  3 as usual.
- **Effect:** fewer EUR trades in 1986-1998. No threshold, signal or win criterion changes.
- **Why disclosed:** this is a forced data change, not a choice made after seeing results.
