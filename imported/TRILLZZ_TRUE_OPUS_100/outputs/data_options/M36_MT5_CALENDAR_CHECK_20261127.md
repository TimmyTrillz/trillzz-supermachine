# M36 data check: MT5 calendar export (counting only; NOT sealed, NOT a test)

Date 2026-11-27 · model claude-opus-5-5 · files in `external_data/mt5_demo/calendar/` (MANIFEST: csv sha 01b93806...,
log sha 82e3ae5f...) · exported by the owner with TRILLZZ_CalendarExport.ex5 (a86d218a), read-only.

## Data quality
- **Size:** 6,260 high-importance rows, 2015-01-07 to 2024-12-27, **0 rows after 2024**.
- **Calendar calls that failed (returned -1):**
  - USD 2015, 2016, 2017 and 2024;
  - EUR 2017 and 2024;
  - GBP 2024.
  - Likely too many values per call. Monthly chunks would probably recover them.
- **Forecast coverage (actual and forecast both present): 3,556 rows.**
  - **USD:** about 450 a year, 2018-2023, on about 180 distinct days a year.
  - **EUR, GBP, JPY:** about 30-45 a year, from 2017-18.
  - **AUD, NZD, CAD, CHF:** **almost none** (0-4 a year).
  - **2015-2016:** no forecasts in any currency.
- **USD mix:** weekly items dominate (jobless claims 313, EIA crude stocks 311), then PMIs, NFP, CPI and so on.

## Counting against the draft plan
- **Usable window:** 2018-2023, which is 6 years. With 2024 recovered it would be 7.
- **N_eff (estimate):** USD 1,093 release-days x 1.75 + foreign 699 release-days = **about 2,600**. With 2024 USD
  recovered, about 2,900.
- **Needed:** about **3,500** (1-day hold, cost/RMS about 0.085 including the planned 1-pip news slippage).
- **Verdict: the count does NOT support the M36 plan.** Nothing was sealed, no gate test number was used, and no price
  or return was touched.
- The window is also only 6-7 years, which leaves about 3 years each for training and validation.

## What could still work
- A source with **consensus for all 8 currencies over 10+ years** would give an estimated 5,000-6,000 N_eff and pass
  counting:
  - Financial Modeling Prep, from about $100/month; its history depth and non-US consensus are unconfirmed.
  - Trading Economics, about $149-299/month.
- That needs the owner's purchase decision.
- The odds that the edge exists stay low to medium. The published reaction happens in minutes.
