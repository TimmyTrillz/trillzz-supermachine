# X1 Stage 0: pre-declared HistData sample (written before any USDJPY file was downloaded or read)

Authorisation: the owner approved free, public, historical USDJPY data for the Stage 0 preflight on 2026-11-20. This is data-research authorisation only.

## Step 1: verification file (one month)
- **2012-01** USDJPY tick. It is a US-winter month, so the convention test can distinguish fixed UTC-5 from US-DST local time when it is combined with step 2.

## Step 2: small stratified sample (only if step 1 verifies)
| Month | Why |
|---|---|
| **2012-07** | US summer, same year as 2012-01: the clock test (fixed UTC-5 puts the 00:55 UTC fix at 19:55 in both months; NY-local would put it at 20:55 in July) |
| **2016-01** | US winter, a later era with a different spread regime |
| **2016-07** | US summer, later era; a second clock test |

All months are fixed here, chosen by calendar position only. No price outcome was seen.

## Reserved and protected (refused in code)
- **2018-01..2022-12:** reserved validation. NOT downloaded.
- **2023-2024:** the project's development window for other pairs. Not needed for Stage 0, so not downloaded.
- **2025+:** protected holdout. Refused.
- The downloader accepts only 2010-01..2017-12.

## Expansion rule
Larger 2010-2017 acquisition happens ONLY if Stage 0 cannot be decided on the cost side from steps 1-2 plus the literature. If the cost gate already fails, no further data is acquired and X1 is closed.

## Terms
- HistData's site states the data is free to use "at your own will and risk". Terms were checked by the Opus session (HISTORICAL_DATA_SOURCE_AUDIT.md) and re-checked on the download page before step 1.
- No redistribution licence is stated, so raw files stay local; only hashes and derived statistics are shared.
- No paid services, no FTP plan, no access-control bypass.
- Polite pacing: one file at a time, with a 3-second pause.
