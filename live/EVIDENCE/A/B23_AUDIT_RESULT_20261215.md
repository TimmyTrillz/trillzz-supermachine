# B23 historical candidate audit (TB-EXEC-005, Search A), 2026-12-15
Prereg: PREREG_B23_AUDIT_20261215.md (sha d3790d04). Frozen rule R|FX18|k1.5|news_follow|H10|s2.5, fx_costs base, $37.50, 0.01 lot.
Seen data 2010-2024 only; 2025-26 untouched. No parameter was changed or chosen from these results.

## Verdict
**Fails the pre-registered keep rule on one item: event-level t in 2018-24 is 1.90 (needed >= 2.0).** Every other item passes:
2010-17 mean +0.084 R; no point-in-time failures; signed swap +0.182 R; 07:00 delayed entry +0.155 R; raw rebuild 181/181 trades,
R correlation 0.998. Per the prereg, B23 is **downgraded to "shadow observation only"**. It stays in the forward tracker as a
long-term candidate (owner's instruction), not as a validated strategy. Not tuned toward the 14-day target.

## Why the headline t of 2.8 overstates it
- 98 later trades are only **55 distinct news days** (1.8 legs per event, max 6): legs of one USD release move together.
- **Top 5 events = 90% of 2018-24 net R**; 2022-23 = 75% (reproduces ChatGPT's 74.7%). Leave-one-year-out stays positive
  (+0.13 to +0.23 R), but dropping 2022 alone cuts the mean by 29%.
- **Risk per event:** if each news day gets one $37.50 risk unit split across its legs, 2018-24 is +0.055 R, t 1.26. With max 1/2/3
  open positions: t 1.06 / 1.55 / 1.78. The full-size version takes up to 8 correlated positions at once (mean 3.2 open at entry).
- **By event type (2018-24):** CPI +0.27 R (47 trades), NFP +0.19 R (36), FOMC -0.16 R (14).
- **Delay:** 03:00 entry same, 07:00 +0.155, 13:00 +0.128, next day 01:00 +0.089 R (t 1.3). The edge decays within a day.
- **Selection:** best of 72 batch-23 variants. Close neighbours at H2/H5 are +0.04..+0.14 R in 2018-24 with 2010-17 negative or ~0.
- All 61 winning 2018-24 trades were held >= 14 days (the 10-bar time exit), so the rule cannot pay out inside 14 days by design.

## Checks
| Check | Trial | D n | D mean R | V n | V sum R | V mean R | V t | V PF | V event-level t |
|---|---|---|---|---|---|---|---|---|---|
| A0 | reproduction (frozen) | 83 | 0.084 | 98 | 18.117 | 0.185 | 2.813 | 2.067 | 1.897 |
| A2 | drop events released after 21:00 UTC close | 83 | 0.084 | 98 | 18.117 | 0.185 | 2.813 | 2.067 | 1.897 |
| A3 | signed rate swap (base markup) | 83 | 0.085 | 98 | 17.808 | 0.182 | 2.771 | 2.063 | 1.872 |
| A3 | signed rate swap (stress markup) | 83 | 0.071 | 98 | 16.480 | 0.168 | 2.575 | 1.959 | 1.746 |
| A4 | entry 03:00 UTC | 83 | 0.099 | 98 | 18.305 | 0.187 | 2.855 | 2.109 | 1.929 |
| A4 | entry 07:00 UTC | 83 | 0.111 | 98 | 15.163 | 0.155 | 2.357 | 1.851 | 1.609 |
| A4 | entry 13:00 UTC | 83 | 0.059 | 98 | 12.522 | 0.128 | 1.958 | 1.676 | 1.331 |
| A4 | entry next day 01:00 | 76 | 0.034 | 87 | 7.781 | 0.089 | 1.294 | 1.430 | 0.846 |
| A5 | max 1 open (first come, alphabetical ties) | 36 | 0.057 | 46 | 4.794 | 0.104 | 1.063 | 1.504 | 1.063 |
| A5 | max 2 open (first come, alphabetical ties) | 55 | 0.056 | 68 | 8.685 | 0.128 | 1.552 | 1.646 | 1.384 |
| A5 | max 3 open (first come, alphabetical ties) | 65 | 0.082 | 80 | 10.703 | 0.134 | 1.776 | 1.667 | 1.407 |
| A5 | one risk unit per event (legs share $37.50) | 83 | 0.040 | 98 | 5.378 | 0.055 | 1.261 | 1.468 | 1.149 |
| A6 | independent raw-price rebuild (Search A code) | 83 | 0.085 | 98 | 17.816 | 0.182 | 2.770 |  |  |

## Point-in-time and data checks
- All 104 traded event dates were released (NFP/CPI 08:30 ET, FOMC 14:00 ET; 14:15 before 2013) before the 21:00 UTC daily close
  that triggers the signal, US DST included. The calendar lists scheduled FOMC meetings only (no emergency 2020 cuts).
- MT5 server-time conversion re-checked: the server follows EU DST (rollover spread peak moves to server 23:00 in the weeks when only
  the US is on summer time), so B's UTC conversion is right.
- Signed swap: B's fixed swap points are close to the rate-based model overall (-0.015 vs -0.016 R per trade); they understate GBP/EUR
  long costs and overstate USDJPY/USDCHF.

## Files
search/b23_audit/: b23_core.py, b23_audit.py, b23_rebuild.py, B23_AUDIT_TRIALS.csv, B23_AUDIT_DETAIL.txt, B23_REBUILD_LEDGER.csv.
