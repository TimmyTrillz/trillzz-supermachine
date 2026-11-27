# Historical bid/ask data source audit

> **v12 revision note:** §3's conclusion (New York local time) is **superseded** for 2019-2024 files. A day-by-day audit (HISTDATA_TIMEZONE_AUDIT.md) shows the stamps follow **EU daylight-saving dates**: NY_LOCAL is wrong by one hour in the March and late-Oct/early-Nov mismatch weeks. 2018 files behave as NY local. Four EURUSD audit months (2023-03, 2023-10, 2024-03, 2024-10) were added under the same guard. The December 2024 refusal still holds. Original: archive_pre_v12/.

Date: 2026-11-20. Model: claude-opus-5-5.

**Scope:** free historical tick data for AUDUSD, EURUSD, GBPUSD and NZDUSD, 2018-2024 only. **No 2025-2026 FX prices
were retrieved, inspected, aggregated or used.**

## 1. Provider terms (read on the providers' own pages before any download)
| Provider | Terms found | Decision |
|---|---|---|
| **Dukascopy Bank SA** | Terms of use (https://www.dukascopy.com/swiss/english/legal-pages/terms-of-use/):<br>• downloads licensed "ONLY for your own personal, non-commercial use";<br>• "You shall not use … any 'scraper,' 'robot,' 'bot' … without the prior express written consent";<br>• the website "may not be used to construct a database";<br>• no redistribution;<br>• destroy materials on termination.<br>The export page offers free CSV via its own tool; no time zone is stated | **Not downloaded.** Scripted datafeed access would be automated access without written consent. The owner may use Dukascopy's own export tool manually, for personal non-commercial use, if desired |
| **HistData.com** | "Use the data at your own will and risk"; "shared for free"; "we're not selling the data". **No licence or redistribution terms** found. robots.txt disallows only `/wp-admin/`. Each monthly file is served through the site's normal download form (`/get.php`, hidden token). Spec: tick = `YYYYMMDD HHMMSSNNN,bid,ask,volume`, "EST … WITHOUT Day Light Savings" | **Downloaded a small fixed sample** (below), one file at a time with a 3-second pause. The raw files are kept **locally only** and are **not redistributed** in the handoff, because no redistribution licence is stated. The handoff carries the manifest, hashes, derived statistics and code |

**Copyright and provenance:** all derived statistics are labelled "HistData quotes (third-party; NOT FundedNext)".
These are an alternative provider's quotes. They are **not FundedNext prices or fills**.

## 2. What was downloaded (fixed sample, chosen before any file was read)
- **Pilot:** EURUSD 2024-02, one file (10.0 MB, 1,702,058 ticks).
- **Sample, all four pairs (52 files, 621.9 MB, 100.9 million ticks):**
  - 2023-02, 2023-05, 2023-08, 2023-11, 2024-02, 2024-05, 2024-08, 2024-11. These overlap the project's M15
    development candles, for reconciliation.
  - 2018-03, 2019-03, 2020-03, 2021-03, 2022-03, for the longer spread history. March 2020 contains the Covid stress.
- **Embargo guard** (`src/histdata_download.py`, tested): it refuses every month after 2024-11, including **December
  2024**. HistData stamps are New York local time (see §3), so the December file would contain ticks up to
  2025-01-01 05:00 UTC. It also refuses pairs outside the universe and months before 2018. The QC pipeline separately
  counts any tick at or after 2025-01-01 UTC: **0 found**.
- **Provenance:** `external_data/raw_ticks/HISTDATA_MANIFEST.jsonl` records, per file, the source page, POST endpoint,
  retrieval time (UTC), byte size, **SHA-256**, local path and time-zone note. Hashes are re-verified before
  processing.

## 3. Time-stamp convention: a documented correction to the provider's specification
- **Specification:** EST with **no** daylight saving (fixed UTC−5).
- **First pass** (EST_FIXED reading; preserved in `outputs/v11/first_pass_EST_FIXED/`):
  - Every **US-summer** month (May, August) matched the project's broker candles best only after a **one-hour shift**.
    February and November matched at shift 0.
  - Friday closes converted to 21:59 UTC instead of the 20:59 UTC expected in summer.
- **Conclusion:** the stamps behave as **New York local time (EST/EDT)**, contrary to the stated specification. The
  pipeline now uses NY_LOCAL as its primary convention (`fxlab/ticks.py`), and a test documents both readings.
- **Independent check:** the project's broker clock (UTC+2 winter, UTC+3 EU summer) is supported separately by
  FOMC/NFP timing. The second-pass reconciliation tests whether every month now matches at shift 0
  (BID_ASK_DATA_QUALITY.md).
- **Weekends and daylight saving:**
  - Weekend gaps (Friday from 20:00 UTC through Sunday 23:00 UTC) are excluded from gap counts.
  - The 2-3 week periods each spring and autumn when the US and EU daylight-saving dates differ are handled by
    separate rules: the US rule converts HistData to UTC, and the EU rule converts UTC to broker time.

## 4. Not done
- No Dukascopy data.
- No redistribution of HistData raw files.
- No 2025-2026 data.
- No paid HistData services (FTP $27, auto-updates $7/month).
