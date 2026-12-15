# Background jobs — status at 2026-12-15 09:15 UTC (from the project's scheduled-task list)

Job | Owner thread | Schedule | Last run | Next run | Status
---|---|---|---|---|---
Hourly ChatGPT research mirror refresh | Mirror | every hour at :10 UTC | 2026-12-15 09:10 UTC (05:10-08:10 fires batched while paused), delivered ~09:20 | 2026-12-15 10:10 UTC | running
Export first FX forward ticks (laptop, read-only exporter) | Search A | one-shot | fired 2026-12-15 08:00 UTC (Search A at usage limit; result not yet reported) | - | unknown
Weekly forward shadow refresh | Search A | one-shot, re-scheduled weekly | never | 2026-12-19 12:00 UTC | pending
Run C24 Tokyo pre-fix test on tick costs | Search C | one-shot | never | 2026-12-22 06:00 UTC (moved by Search C) | pending (needs >= 5 trading days of hour-0 ticks)

No compute jobs were running in the cloud during the 12-12 16:15 .. 12-15 01:32 gap. Laptop-side processes (MT5 tester for A13) are not visible from here; Search D reports them.

Note 2026-12-15 04:15 UTC: all four search threads hit the usage limit around 02:00 UTC and resume automatically.
Note 2026-12-15 09:15 UTC: searches hit the usage limit again ~04:40 UTC (resets ~10:30 UTC).
