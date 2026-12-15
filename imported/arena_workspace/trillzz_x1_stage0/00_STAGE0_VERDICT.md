# X1 Stage 0 verdict: USDJPY Tokyo fixing / gotobi: **FAIL (cost). X1 is closed.**

20–21 November 2026, claude-opus-5-5. This was a preflight only: no signed returns were computed, nothing was optimised, there was no backtest, and no trading.
- The reserved 2018–2022 data and the protected 2025+ data were **not downloaded or opened**. The downloader refuses anything outside 2010-01..2017-12; this was tested with 2018-01.
- Nothing was purchased, and the risk limits are unchanged.

## Decision
| Pre-stated check (v14) | Result | Status |
|---|---|---|
| Special-day MDE ≤ 1.5 pips (t = 3.0, 80% power) | **1.23 pips** (608 gotobi + month-end days, 2010–2017) | PASS |
| Realistic round-trip cost ≤ 0.5 × the paper's gross move | **2.32×** in the best (2016) era; 4.69× in 2012 | **FAIL** |

**Recommendation: FAIL. Close X1 without optimisation, acquire no further data, and freeze no Stage 1 spec.**

The cost failure is robust:
- Even with **zero commission and zero slippage**, the 2016 spread alone is 0.52× the gross move, which fails the 0.5× rule.
- To break even after costs, gotobi days would need about **2.3×** the paper's all-day average move. Passing the gate would need about **4.7×**.
- The paper shows that gotobi days are "particularly high" only in a figure, with no number. That is too weak to justify reopening.

## 1. Literature (verified by reading the NBER WP 22820 text; JIE 109 (2017) 214–234)
- **Data:** ICAP-EBS USD/JPY interbank trades, 1999–2013 (Level 5 data from 2006).
- **The fix:** each bank sets its own rate from its transactions at **9:55:00 JST (00:55 GMT)** and announces it at 10:00 JST.
- **The pattern:** customer orders are persistently dollar-buying, coming from importers.
- **The only tradable-looking magnitude** (§5.2, Fig. 6): long USD/JPY 5 minutes before 00:55 GMT and short 5 minutes after earns **1.8 bp on average** over 4,111 days, from transaction prices with no costs. The authors call it "slightly above the transaction cost from the bid-ask spread".
- **Gotobi days:** the effect is higher on "5th and 10th days" (5/10/15/20/25/30) and at month-end. This is shown only graphically.
- **No reversal correlation** at the Tokyo fix (Table 4). **No strategy is tested with retail costs.** The paper does **not** establish an executable edge.

## 2. Data acquired (the pre-declared sample in `SAMPLE_PLAN.md`; hashes in `PROVENANCE.csv`)
- **Files:** HistData free ASCII tick data, USDJPY **2012-01, 2012-07, 2016-01, 2016-07**.
  - All four hashes match the manifest.
  - Raw files are local only, because HistData states no redistribution licence.
  - Terms were re-checked: "use the data at your own will and risk"; robots.txt disallows only /wp-admin/.
- **Format verified:** `YYYYMMDD HHMMSSmmm,bid,ask,volume`, 3-decimal JPY.
  - 0 non-monotonic stamps and 0 ask ≤ bid.
  - 553 duplicate stamps in 2016-01.
  - Volume is always 0.
  - 78 of 79 sample fixing days have complete quotes (≤ 60 s stale) at −5, 0 and +5 minutes.
- **Calendar:** the official Cabinet Office holiday CSV, plus bank holidays Dec 31 and Jan 2–3.

## 3. Event counts (corrected)
| Period | Fixing days | Gotobi | Month-end | Gotobi + month-end |
|---|---:|---:|---:|---:|
| Development 2010–2017 | **1,963** | **512** | **96** | **608** |
| Reserved 2018–2022 (calendar only, no prices) | 1,218 | 318 | 60 | 378 |

- **Rolling rule:** a gotobi date that falls on a holiday rolls to the previous fixing day. Rolling to the next day instead changes the count by 5.
- v14's "≈3,600 events" counted trading days, not gotobi events. It is withdrawn.

## 4. Clock: HistData's stated convention is WRONG for these USDJPY files
- **What HistData states:** fixed EST without DST (UTC−5). On that basis the 09:55 JST fix would sit at 19:55 on the previous date, all year. The unit tests for that conversion pass (`tests/test_x1lib.py`, including Monday→Sunday, leap-day, year-end and DST-change transitions).
- **What the data shows:** the tick-activity audit (`tools/clock_audit.py`, activity only) puts the fix surge at the **New-York-local** minute (20:55 in US summer).
  - 2012-07: 20 of 21 days.
  - 2016-07: 18 of 20 days.
  - The median activity ratio is 4.36 vs 1.18, and 2.87 vs 0.86.
- **Consequence:** these files use **US daylight saving**. This matches the Opus finding for 2018.
  - A first metrics run that used the documented clock was one hour off in summer months. It is kept as `outputs/stage0_results_FIXED_EST_superseded.json`.
  - All final numbers use the verified NY-local convention.
- **Any future HistData use must verify the clock per file and month.**

## 5. Costs and executable feasibility (0.01 lot)
| Era | Mid | Median spread at fix | Cycle cost (½s₋₅ + s₀ + ½s₊₅, $0.28 commission, 0.4 slippage) | Paper gross (1.8 bp) | Cost / gross |
|---|---:|---:|---:|---:|---:|
| 2012 | 78.1 | 2.0 pips (**fixed synthetic spread**: every quote is 2.0, so this is not a real cost reading) | 6.59 pips | 1.41 | 4.69 |
| 2016 | 112.2 | **0.5 pips** (p90 0.83) | **4.69 pips**: 1.05 spread + 3.14 commission + 0.4 slippage | 2.02 | **2.32** |

Account feasibility under the APPROVED limits (unchanged):
- **Notional:** 0.01 USDJPY = USD 1,000, exactly at the $1,000 gross cap. It fits only when held **alone**, with no other position open.
- **Pip value and stop:** $0.083–0.131 per pip, so the $12.50 stop cap allows 95–150 pips. That is not binding.
- **Margin:** $10 at 1:100 (or $33 at 1:30).
- **Commission:** $7 per side per standard lot is the official amount, but its lot basis is still provisional.
- **Not verified:** USDJPY minimum lot and step, FundedNext's actual USDJPY spread, swap, and server timezone. These need the account's MT5 symbol specification. HistData quotes are a third-party feed, not FundedNext prices.

## 6. Why X1 is not rescued
- The pre-stated gate failed on cost. Changing windows, sides or day subsets after seeing this would be optimisation, which is forbidden.
- **A commission-free account would not rescue it either**: spread plus slippage alone is 0.72×.
- X1 stays in the registry as **GATE_FAILED_COST**, family F24. No returns were inspected, so it is not an executed test.

## Reproduce
```powershell
$py = "C:\Users\joshp\ClipForgeAI\.venv\Scripts\python.exe"; cd C:\Users\joshp\Downloads\workspace-01a1fae7-9df0-745d-99b4-d6786a0e1f6a\trillzz_x1_stage0; & $py -I tests\test_x1lib.py; & $py -I tools\clock_audit.py; & $py -I tools\stage0_metrics.py
```
