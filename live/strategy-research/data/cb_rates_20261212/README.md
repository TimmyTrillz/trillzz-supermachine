# Central-bank policy rates, 2009-01-01 to 2024-12-31
Official bank sources only, downloaded 2026-12-12. Rebuild: `build_cb_rates.py DOWNLOAD_DIR OUT_DIR`.

- `cb_rate_changes.csv`: `decision_date` is the announcement date where known; `effective_date` and `date_basis` say how it was obtained. `instrument` separates rates of the same bank, so filter on it before use.
- `cb_meeting_dates.csv`: dates from the banks' own lists, no-change meetings included. `type` marks SNB unscheduled moves and other releases.
- `raw/`: downloaded files. Files that contained 2025+ data were trimmed or extracted (sealed holdout); original hashes are in `raw/ORIGINALS_SHA256.csv`.

## Gaps and cautions
- **RBNZ: nothing saved.** Its site refused automated downloads (HTTP 403). Not worked around.
- **BoC meeting dates: missing.** The website returned 403; only the Valet data API worked.
- **BoC decision dates are inferred.** 2009-01-20 and 2009-03-03 are UNVERIFIED (the source gives only the month). From March 2022, and for 2020-03-13, the date is the business day before the effective date. Other rows use the effective date.
- **SNB:** 3-month Libor target range (lower and upper rows) until 2019-06-13, then the SNB policy rate, introduced at -0.75 (no change, so no row).
- **BoJ:** the target changed type. Call rate target about 0.1, then 0-0.1 (2010-10-05); monetary base target from 2013-04-04; -0.1 on policy-rate balances (2016-01-29); call rate 0-0.1 (2024-03-19); about 0.25 (2024-07-31). Blank `old_rate` means no like-for-like previous rate.
- **ECB 2024-09-12:** the main refinancing rate fell 0.60 against 0.25 for the deposit rate, because the spread between them was narrowed. Use the deposit rate for the policy stance.
