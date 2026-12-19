# Background jobs — status at 2026-12-19 13:15 UTC (from the project's scheduled-task list)

Job | Owner thread | Schedule | Last run | Next run | Status
---|---|---|---|---|---
Hourly ChatGPT research mirror refresh | Mirror | every hour at :10 UTC | 2026-12-19 13:10 UTC, delivered | 2026-12-19 14:10 UTC | running
Export first FX forward ticks (laptop, read-only exporter) | Search A | one-shot | fired 2026-12-15 08:00 UTC; DROPPED 12-19: MT5_TESTER has no 2026 ticks, main MT5 = CVM only | none | blocked (no tick-cost source yet)
Weekly forward shadow refresh | Search A | one-shot, re-scheduled weekly | 2026-12-19 12:00 UTC, running (Dukascopy free FX/US500 feed replaces rejected Yahoo FX; 2024 parity check vs MT5 first; Dukascopy throttled the first pull (HTTP 503), retry with slower fetch + H1 warm-up at 14:30 UTC) | next weekly | running
Run C24 Tokyo pre-fix test on tick costs | Search C | one-shot | never | 2026-12-22 06:00 UTC (moved by Search C) | pending (needs >= 5 trading days of hour-0 ticks)

No compute jobs were running in the cloud during the 12-12 16:15 .. 12-15 01:32 gap. Laptop-side processes (MT5 tester for A13) are not visible from here; Search D reports them.

Note 2026-12-15 04:15 UTC: all four search threads hit the usage limit around 02:00 UTC and resume automatically.
Note 2026-12-15 09:15 UTC: searches hit the usage limit again ~04:40 UTC (resets ~10:30 UTC).
