# FRED download 2026-11-26 (owner approved: "Approve downloads")

- **What:** 23 CSV files from `fred.stlouisfed.org/graph/fredgraph.csv?id=<ID>&coed=2024-12-31`, about 1.9 MB in total.
- **Checks:** every file was asserted to end on or before 2024-12-31. The files are read-only; hashes are in `SHA256.txt` and `MANIFEST.csv`.
- **Missing values** ("." in the daily FX files, about 4%) are market holidays. US 3-month rate: 1 missing month.
- **Citation:**
  - Board of Governors of the Federal Reserve System, H.10 (public domain).
  - OECD Main Economic Indicators (copyrighted; citation required).
  - US Bureau of Labor Statistics (public domain).
  - Eurostat HICP (© European Union; citation required).
- **Licence:** personal, non-commercial research only. Do not redistribute.

## Coverage that matters for the sealed CVM test (handled by its sealed rules; nothing changed)

| Signal | Coverage |
|---|---|
| Carry (needs the 3-month rate) | AUD from 1968, NZD from 1973-12, GBP from 1957, CAD from 1956, USD from 1964. **CHF only from 1999-07, JPY only from 2002-04**, EUR from 1994 (traded from 1999). So **in 1976–1998, carry exists for only AUD, NZD, GBP and CAD**. CHF and JPY are eligible there only through momentum and value (the 2-of-3 rule) |
| Momentum | every currency from 1972 (EUR from 2000-01) |
| Value | all six from 1976 (EUR from 2004-01, after 60 months). JPY value stops after 2021-08, because Japan's OECD CPI ends 2021-06 and has a 2-month lag |
