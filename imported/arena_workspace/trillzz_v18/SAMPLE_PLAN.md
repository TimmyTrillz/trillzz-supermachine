# V18 pre-declared validation sample (written before any 2010–2017 AUD/NZD file was downloaded)

The months below were chosen by calendar position only, so that the clock test can separate the three candidate stamp conventions:

| Month | Why |
|---|---|
| AUDUSD 2010-07 | Full US + EU summer: fixed UTC−5 vs DST-following |
| AUDUSD 2013-03 | US DST starts 10 Mar, EU 31 Mar: a 3-week mismatch (NY-local vs EU-DST) |
| NZDUSD 2015-10 | EU DST ends 25 Oct, US 1 Nov: a 1-week mismatch |
| NZDUSD 2016-01 | Winter control |

**Clock marker:** the daily rollover spread spike at 17:00 New York (21:00 UTC in US summer, 22:00 UTC in US winter). This is an unsigned spread statistic; no returns are used.

**Expected stamp hour of the spike under each convention:**
- FIXED_EST (UTC−5): 17 in winter, 16 in US summer.
- NY_LOCAL: 17 all year.
- EU_DST_SHIFT (UTC−4 during EU summer): 17, except 16 in the US-summer / EU-winter mismatch weeks.

Only after this sample verifies will the remaining 2010–2017 months be downloaded.
