# V18 evidence package: AUDUSD/NZDUSD 2010–2017 expansion and the X3 replication

24 November 2026, claude-opus-5-5.
- Only the approved data was downloaded: AUDUSD and NZDUSD, 2010-01..2017-12.
- No 2018–2022 or 2025+ data was opened. The downloader refuses them; this was tested with 2018-01 and with EURUSD.
- No purchase, no trading, no policy change.

## Decision: **X3 = REJECT (no gross predictability).** No candidate goes to validation.
The frozen S009-AP rule (sell AUDUSD and NZDUSD at broker 01:00, i.e. 08:00–10:00 Sydney; time exit at broker 09:00) loses before costs over 4,090 trades in 2010–2017. The home currency did not weaken during home hours.

Per the frozen rules, no years were dropped, no sign was reversed, and no timing or stop was changed.

| Scenario | Trades | Win % | Profit factor | Total (0.01 lot, both pairs) | Expectancy per trade | Max closed DD | Daily NW t | 95% CI of daily mean |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| ZERO (gross) | 4,090 | 46.8 | 0.90 | −$486.83 | **−1.19 pips** | $675 | −2.04 | −$0.47 to −$0.001 |
| BASE C07 | 4,090 | 43.3 | 0.75 | −$1,388.58 | −2.70 pips | $1,439 | −5.83 | −$0.91 to −$0.44 |
| **BASE C14** | 4,090 | 42.3 | 0.70 | **−$1,674.88** | −2.70 pips (cost 2.9 pips) | $1,706 | −7.03 | −$1.05 to −$0.58 |
| STRESS C14 | 4,090 | 40.8 | 0.64 | −$2,143.49 | −3.84 pips | $2,156 | −9.05 | −$1.27 to −$0.81 |
| Observed spreads C14 (2015–17 only; third-party HistData spreads) | 1,552 | 41.6 | 0.62 | −$755.25 | −3.47 pips | $767 | −6.24 | −$1.28 to −$0.66 |

**BASE C14 by year:**

| 2010 | 2011 | 2012 | 2013 | 2014 | 2015 | 2016 | 2017 |
|---:|---:|---:|---:|---:|---:|---:|---:|
| −72 | −80 | −262 | −150 | −234 | −303 | −351 | −222 |

**0 of 8 years** are positive.

- **Synthetic-spread sensitivity:** gross is −$65 in 2010–14 (t −0.3) and −$422 in 2015–17 (t −3.5). Excluding the synthetic-spread years makes the result *worse*.
- **By pair (BASE C14):** AUD −$794, NZD −$881. Both are negative.
- **Approved P0 account** (AUD leg only; 97 of 2,047 trades refused by the $12.50 cap):
  - −$100 a year (C14), −$80 (C07), −$126 (STRESS);
  - **the $150 shutdown triggers on 2013-01-02 (C14)**, 2014-03-13 (C07) and 2012-06-29 (STRESS);
  - the $50 daily pause can never trigger, because one 0.01 trade per day risks at most $12.50.
- **Economic feasibility:** not applicable. Nothing survived.

## 1. Data inventory (`raw/HISTDATA_V18_MANIFEST.jsonl`, `outputs/inventory.csv`)
- **192 of 192 files** (2 pairs × 96 months): 840 MB; every source URL, retrieval time, size and SHA-256 is recorded. There are no duplicate files and no failed or retried downloads.
- Raw zips stay local, because HistData states no redistribution licence. Only hashes and derived statistics are shared.
- **Bars:** `data/bars/*_M15_BID_2010_2017.csv.gz`, about 198,900 M15 bars per pair, 2010-01-04 to 2017-12-29.

## 2. Data quality (`outputs/data_quality_by_year.csv`)
- **Clean on the basics:** no non-monotonic stamps, 1 ask ≤ bid tick (NZD 2011), and 260–261 weekdays present every year.
- **Duplicate stamps:** heavy in 2010–11 (AUD 948k in 2010; NZD 623k). These are multiple quotes within one millisecond; they are harmless for bars because order is kept.
- **Thin early NZD:** 2010–11 has a median of about 9–10k ticks a day and 171 / 106 gaps of more than 5 minutes in liquid hours. NZD 2010 also has 17 spreads above 20 pips.
- **Spread classes:**
  - **2011–2013 are fully SYNTHETIC/FIXED** (AUD 2.0–4.0, NZD 3.0–4.0 pips constant);
  - 2010 and 2014 are MIXED;
  - **2015–2017 are FLOATING** (median AUD 0.5, NZD 0.8 pips).
  - Synthetic spreads are never used as execution cost. Costs come from the cost models; observed spreads are used only for 2015–17, as a sensitivity.

## 3. Timezone (`outputs/clock_pooled_verdict.json`, `outputs/clock_pooled_activity.csv`, `outputs/session_assignment_proof.csv`)
- **HistData's stated "EST without DST" is wrong for every file.** All 16 pair-years are **New York local time** (US DST).
- **The test:** the US 08:30 data-release tick surge sits at stamp 08:30 rather than 07:30. In US summer the ratio is 1.40–2.72×; in the US-summer / EU-winter mismatch weeks it is 1.52–2.47×.
  - Fixed UTC−5 would put the surge at 07:30 in summer.
  - The EU-shift alternative would put it at 07:30 in the mismatch weeks.
  - In floating years the rollover-spread marker agrees (95–99% of informative days).
- **No ambiguous hours:** autumn rollback and spring-forward occur on Sunday at about 02:00 New York time, while FX is closed. **0 ticks** fall on ambiguous or non-existent times.
- **Broker conversion:** New York local → UTC → `Europe/Athens` (the project's EU-DST broker clock).
- **Session proof:** broker 01:00 maps to Sydney 08:00–10:00, and broker 09:00 to Sydney 16:00–18:00, in winter, both mismatch periods and summer.

## 4. X3 implementation parity (`x3/X3_parity.json`, `X3_IMPLEMENTATION_NOTE.md`)
- **Frozen before any 2010–17 return:**
  - the spec (`X3_FROZEN_SPEC.md`, sha c44cb16e…, 16:25Z);
  - the implementation note (sha 22c3e4eb…, 17:36Z), which records the parity-driven non-overlap acceptance step. Both are in `X3_lock.json`.
- **Signal parity:** the X3 code path on the original 2023–24 development bars reproduces **all 1,036** Opus S009 AUD/NZD signals exactly, after the original non-overlap acceptance step.
- **Engine parity:** entry prices and exit reasons match on all 1,036. 3 trades differ in P&L because of v4's documented clock-exit fix.
- **Data parity:** HistData → broker bars vs MT5 development bars on 16 overlapping months: best lag **0** in every month; median close difference 0.2 pips.
  - This validates the bar-building interface. It cannot separate NY-local from EU-DST stamps for 2019–24, which differ only in about 4 mismatch weeks a year.
  - The Opus v12 finding of EU-DST stamps for 2019–24 stands. The 2010–17 convention rests on the pooled mismatch-week test. See `closure/TIMEZONE_CONVENTIONS.md`.
- **Registered changes, and only these:** the evaluation window (2010-02-01 start) and the data interface.

## 5. Register (`REGISTER_ADDENDUM_V18.csv`)
- **X3:** REJECT, a replication of S009-AP (M10).
- **Not run, with reasons:**
  - weekend reopen (economics);
  - tick-direction "order flow" (not signed flow, and gross far below cost);
  - S011 AUD/NZD legs (P0 capacity);
  - RBA pre-announcement drift (evidence says the effect is Fed-specific);
  - the macro screens (missing 2010–17 inputs).
- No new mechanism passed the economic-plausibility check for these two pairs.

## What this means
- **The two approved P0-tradable pairs are exhausted for documented intraday mechanisms.**
- With 8 years and adequate power, the best-documented intraday AUD/NZD effect shows **no gross edge at all**, and retail costs (about 2.9 pips per round trip at C14) are larger than any plausible one.
- Further price-only discovery on AUDUSD/NZDUSD is unlikely to change the deployment decision. **Recommendation: do not purchase a challenge.**

```powershell
$py = "C:\Users\joshp\ClipForgeAI\.venv\Scripts\python.exe"; cd C:\Users\joshp\Downloads\workspace-01a1fae7-9df0-745d-99b4-d6786a0e1f6a\trillzz_v18; & $py -I tools\build_dataset.py --bars-only; & $py -I x3\parity_x3.py; & $py -I x3\run_x3.py
```
