# HistData time-zone audit (v12): a day-by-day test of three conventions

Date: 2026-11-20. Model: claude-opus-5-5.

**Run:** `python -I src/tz_audit_v12.py` → `outputs/v12/`:
- `TZ_AUDIT_DAILY.csv`
- `TZ_AUDIT_WEEKLY_EDGES.csv`
- `TZ_AUDIT_SUNDAY_TICKS.csv`
- `HISTDATA_MISSING_INTERVALS.csv`
- `tz_audit_summary.json`

These are **HistData quotes** (third-party). They are not FundedNext prices or fills.

## Why this audit was needed
The v11 round adopted **New York local time** (NY_LOCAL) because every *monthly median* aligned at shift 0. Monthly
medians cannot separate the candidate readings. They differ only in a few specific weeks:

| Reading | UTC = raw + … | Differs from the others in |
|---|---|---|
| EST_FIXED (HistData's written specification) | 5 h always | every US-summer week |
| NY_LOCAL (v11 choice) | 4 h in US summer, else 5 h | the mismatch weeks (2-3 weeks in March; about 1 week late Oct / early Nov), where the US is on summer time and the EU is not |
| EU_DST | 4 h in EU summer, else 5 h | the same mismatch weeks |

## Audit data
- **Existing sample:** 52 files, of which only 1-3 Nov 2023 and 1 Nov 2024 were mismatch days that also have project
  candles.
- **Four EURUSD months added for this audit only:** 2023-03, 2023-10, 2024-03, 2024-10.
  - Same embargo guard; hashes are in the manifest.
  - Added because no other overlap with mismatch weeks exists.
  - **This is not the coverage extension**, which the weekend gate controls.

## Method (per day, not per month)
- **Units:** for every pair-file and raw calendar day with at least 20 matched bars (2022-10-28 onward; project candles
  start 2022-10-27).
- **Offsets tried:** UTC = raw + k for k = 3, 4, 5, 6 h.
- **Comparison:** each HistData 15-minute bucket-close bid is mapped to broker time (UTC+2 / UTC+3, EU rule) and
  compared with the project's M15 close bid.
- **Best offset:** k with the smallest median absolute difference.
- **Decisiveness:** the runner-up's error divided by the best error.
- **Joint test:** the project's broker clock is itself a hypothesis. It is supported independently of HistData by US
  08:30 ET payroll and FOMC timing, including early November (fxlab/tz.py).

## Results (935 pair-days)
| Day type | Days | EST_FIXED agrees | NY_LOCAL agrees | **EU_DST agrees** |
|---|---|---|---|---|
| Both on winter time | 400 | 400 | 400 | **400** |
| Both on summer time | 481 | 0 | 481 | **481** |
| **Mismatch: US summer, EU winter** (Mar 2023, Mar 2024, late Oct 2023/24, early Nov 2023/24) | **54** | 54 | **0** | **54** |

- **Clear margins:** every day's best offset is at least 3.6× better than the runner-up; at least 11.7× in mismatch weeks.
  The best-fit median difference is 0.1-0.2 pips.
- **Conclusion for 2023-24:** HistData stamps follow **EU daylight-saving dates**. Equivalently, the raw stamp equals the
  broker's UTC+2/+3 clock minus 7 hours.
  - **The v11 NY_LOCAL reading was wrong in mismatch weeks** (off by one hour).
  - The written "EST without DST" specification is wrong in every summer week.

## Session edges (all 56 files, 2018-2024): an independent check
| Week type | Friday last tick (raw) | Sunday first tick (raw) |
|---|---|---|
| Both winter or both summer | 16:59 | 17:00 |
| Mismatch weeks, **2019-2024** | **15:59** | **16:00** |
| Mismatch weeks, **March 2018** | 16:59 | 17:00 |

- **2019-2024:** the market opens and closes at 17:00 New York time. In mismatch weeks that is 21:00 UTC, which equals
  raw 16:00 only under the EU-DST reading. This is consistent with the per-day test.
- **March 2018:** both edges sit at 17:00 / 16:59 raw, which fits **NY local** time. Under the EU reading the Friday
  close would fall at 17:59 New York time, after the market closes. HistData's convention therefore **changed between
  2018 and 2019**.
  - The 2018 reading rests on session edges only (no project candles exist for 2018). It is lower confidence.
- **Adopted convention `HISTDATA_V12`** (`fxlab/ticks.py`): EU_DST for files from 2019; NY_LOCAL for 2018.
  - The v11 default (NY_LOCAL) is kept in the code only so that the v11 outputs still reproduce.
- **Embargo:** under v12, a December 2024 stamp of 19:30 raw maps to 2025-01-01 00:30 UTC. The downloader therefore
  **still refuses 2024-12** (tested).

## The "unexplained Sunday quotes" (v11 open item): resolved
- **What they were:** v11 counted 30,830 ticks in the nominal weekend window, almost all Sunday 20:00-21:00 UTC in March
  files. They are the first hour of the normal Sunday session in mismatch weeks (raw 16:00-17:00).
- **Why they looked early:** the v11 NY_LOCAL reading put them one hour too early.
- **Under the v12 convention** they fall at 21:00-22:00 UTC, the normal 17:00 New York open.
- `TZ_AUDIT_SUNDAY_TICKS.csv` lists all 44 such Sundays with their source stamps.

## Late Sunday opens and missing data (kept explicitly marked)
- **Late opens:** 17 Sunday sessions begin late, at raw 18:00 or 19:00, instead of 17:00. **All are in the Feb 2023 and
  May 2023 files.** These are the same provider outages as the repeated intraweek gaps.
- **Register:** `outputs/v12/HISTDATA_MISSING_INTERVALS.csv` lists **every** intraweek gap over 10 minutes, with both
  source stamps and v12-converted UTC stamps. Status: `MISSING_IN_HISTDATA (provider gap; not filled, not interpolated)`.

## What this changes in earlier outputs
See `TICK_CONVENTION_ERRATA_v12.md`. The v11 derived files are preserved unchanged. A v12 re-derivation of the same
52 files is in `outputs/v12/ticks_v12/`.
