# HistData timestamp conventions: what each project study established

HistData publishes one convention: "EST without daylight saving" (fixed UTC−5). **No studied period follows it.**

| Data | Period | Verified convention | Evidence | Study |
|---|---|---|---|---|
| AUDUSD, NZDUSD ticks | **2010–2017** | **New York local (US DST)**, all 16 pair-years | The US 08:30 data-release surge sits at stamp 08:30, not 07:30: US summer 1.40–2.72×, US-summer/EU-winter mismatch weeks 1.52–2.47×. Floating years also show the rollover-spread spike at NY 17:00 (95–99% of informative days). 0 ticks fall on DST-ambiguous or non-existent times | V18 `outputs/clock_pooled_verdict.json`, `clock_pooled_activity.csv`, `clock_by_year.json` |
| USDJPY ticks | 2012-01/07, 2016-01/07 | New York local (US DST) | The Tokyo 09:55 JST fixing surge sits at the NY-local minute: 20/21 and 18/20 summer days | X1 `trillzz_x1_stage0/outputs/clock_audit.json` |
| EUR/GBP/AUD/NZD ticks | 2018 | New York local | Opus day-by-day audit | Opus v12 `HISTDATA_TIMEZONE_AUDIT.md` |
| EUR/GBP/AUD/NZD ticks | **2019–2024** | **EU-DST dates** (stamps follow European DST transitions) | Opus v12: EU_DST fits 935/935 pair-days; NY_LOCAL fails all 54 mismatch days | Opus v12 `HISTDATA_TIMEZONE_AUDIT.md`, `fxlab/ticks.py` (HISTDATA_V12) |
| Project MT5 M15 development bars | 2022-10..2024-12 | EU-DST broker clock (UTC+2/+3), inferred | FOMC and payroll timing (Opus) | Opus `DATA_QUALITY.md` |

## Consequences
- **The provider's convention changed between 2018 and 2019.** Never apply one convention across all HistData years. Verify per file or per year with a mismatch-week test.
- **Limits of the V18 parity test.** The 2023–24 check (HistData converted as NY-local vs MT5 bars: best lag 0 in all 16 months) shows there is no whole-hour offset over most of each month. It **cannot** separate NY-local from EU-DST, because they differ only in about 4 mismatch weeks a year.
  - It does **not** overturn the Opus v12 EU-DST finding for 2019–24. It validates the bar-building interface, not the 2019–24 convention.
  - The X3 conversion (2010–2017) rests on the pooled mismatch-week test, which does discriminate.
- **X3 conversion:** New York local → UTC → Europe/Athens (the project's EU-DST broker clock). Broker 01:00 maps to Sydney 08:00–10:00 and broker 09:00 to Sydney 16:00–18:00 in every DST regime (`outputs/session_assignment_proof.csv`).
