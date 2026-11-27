# HistData time-zone audit, 2018-2024 (batch 7)

Date: 2026-11-20. Model: claude-opus-5-5.

**Why it matters only in some weeks:** the readings differ only in **US-summer / EU-winter mismatch weeks** (2-3 weeks
each March; about 1 week late October / early November). In every other week NY local time and the EU rule give
identical UTC. The convention is chosen from evidence, never from results.

## Evidence by era
| Era | Evidence | Reading | Strength |
|---|---|---|---|
| 2023-24 | v12 per-day test against project candles: 935 pair-days; EU_DST fits all, NY_LOCAL fails all 54 mismatch days; decisiveness ≥ 11.7× in mismatch weeks (`outputs/v12/TZ_AUDIT_DAILY.csv`) | **EU_DST** | Strong (two independent clocks: project candles plus FOMC/NFP timing) |
| 2019-22 | v12 session edges in March mismatch weeks: Sunday open raw 16:00, Friday close raw 15:59 (17:00 New York) | **EU_DST** | Moderate |
| 2019, 2021 | **Batch-7 FOMC clock test** (below): the reaction spike is at raw 13:00 on all 4 pairs | **EU_DST** | Strong |
| 2022 | FOMC 16 Mar 2022: the largest move is at raw 13:00-13:02 on AUD, GBP and NZD; EUR's largest is at 14:18 with 15.1 pips at 13:02. The preset 3× rule called EUR "EU_DST" and the others "inconclusive", because raw 14:00-14:04 also moved 5-7 pips | Consistent with EU_DST | Moderate. Not upgraded after the fact |
| 2020 | March actions were unscheduled (3 Mar statement, before US DST; 15 Mar on a Sunday; no release time stated on the Fed page) | Session edges only (EU_DST) | Moderate |
| **2018** | Session edges (March 2018 mismatch weeks: Sunday open raw 17:00, Friday close raw 16:59) **and** the FOMC clock test: 21 Mar 2018 spike at **raw 14:00** on all 4 pairs | **NY_LOCAL** | Strong for March 2018 |
| Oct/Nov mismatch weeks 2018-2022 | **No cached files** (Oct 28-Nov 4 2018, Oct 27-Nov 3 2019, Oct 25-Nov 1 2020, Oct 31-Nov 7 2021, Oct 30-Nov 6 2022) | Era rule applied, **unverified** | Gap. Matters for S004 only on 31 Oct 2018, 31 Oct 2019, 30 Oct 2020 and 31 Oct 2022. The one March month-end inside a mismatch week (29 Mar 2019) is cached and verified EU_DST |

## FOMC clock test (batch 7)
**Run:** `python -I src/b7_fomc_clock_test.py` → `outputs/b7/FOMC_CLOCK_TEST.csv`.

**Event:**
- Dates: March FOMC statement dates from federalreserve.gov (fomchistorical2018/2019 and fomccalendars, read
  2026-11-20).
- Release time: 14:00 New York time. This is the project's existing convention (`outputs/v2/TIMEZONE_VERIFICATION.md`
  notes it as general knowledge; the Fed pages do not state a time).
- In mismatch weeks 14:00 New York time = 18:00 UTC, which is raw 14:00 under NY_LOCAL and raw 13:00 under EU_DST.

| Statement | Week type | Largest 1-minute move (raw stamp), 4 pairs | Verdict |
|---|---|---|---|
| 21 Mar 2018 | mismatch | 14:01-14:04 (16-38 pips) | NY_LOCAL ×4 |
| 20 Mar 2019 | mismatch | 13:00-13:01 (15-26 pips) | EU_DST ×4 |
| 17 Mar 2021 | mismatch | 13:00 (32-42 pips) | EU_DST ×4 |
| 16 Mar 2022 | mismatch | 13:00-13:02 on 3 pairs (11-15 pips) | EU_DST ×1, inconclusive ×3 (preset rule) |

## Adopted convention (unchanged from v12; `fxlab.ticks.histdata_v12_to_utc`)
- **2018 files:** NY_LOCAL.
- **2019 onward:** EU_DST.

The convention was **not** changed in this batch. The new evidence confirms it independently for March 2018, 2019,
2021 and (weaker) 2022.

## Open items (recorded, not guessed)
1. **Autumn mismatch weeks 2018-2022:** not verified (no files). If S004 or any month-end study ever becomes testable,
   the four affected October month-ends need the matching files and a session-edge check first.
2. **Exact 2018 → 2019 switch date:** between March 2018 and March 2019. The only mismatch week in that interval is
   28 Oct - 4 Nov 2018, which is uncached.
3. **2018 UK bank holidays:** the gov.uk feed starts in 2019. The 2018 England-and-Wales holidays (for example Good
   Friday, 30 Mar 2018) would need another official source before any 2018 month-end could be dated.
