# M84 (recovered S011: FOMC-day short USD, GBPUSD only): ALL 4 WIN RULES PASS on never-used 2010-2022

Date 2026-12-15 · model claude-opus-5-5 · seals 2751cf82 + RA1 e0d195f5 · run once · `src/m84_run.py` →
`result.json`, `trades.csv`; events in `fomc_scheduled_2010_2022.csv` (federalreserve.gov).

**Rule:** on each scheduled FOMC statement day, BUY GBPUSD at 02:15 server time and exit at 11:45 New York time
(before every statement), with stop 1 x ATR14 and target 2 x ATR14.

| 2010-2022, 103 events, 0.01 lot | Value |
|---|---|
| Gross | +$101.29 |
| **Net (FundedNext costs)** | **+$79.14** (C14: +$66.27) |
| Win rate | 55.3% |
| Twin z / Monte Carlo p | **1.72 / 0.042** (W2 pass, narrowly) |
| Years positive | **8 / 13** (W3 pass, exactly at the bar) |
| Net without the 5 best days | **+$21.36** (W4 pass) |
| Annual Sharpe (net) | 0.38 |
| Exits | 99 time exits, 4 stops, 0 targets |

**By year:**

| 2010 | 2011 | 2012 | 2013 | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| -3 | -40 | +7 | +25 | -2 | +13 | -4 | +22 | +6 | +13 | +34 | -3 | +10 |

## Auditor's caveats
- **The evidence is real but weak.**
  - p = 0.042 on the first test of a published mechanism, with a positive prior from the paper (1994-2010) and S011
    (2023-24).
  - But both chats have now run about 40+ sealed tests. Under a project-wide multiple-testing bar this would **not**
    pass. Treat it as **a candidate, not a validated strategy.**
- **The money is small.**
  - Mean net about $0.77 per event per 0.01 lot.
  - At 1% risk on $5k (about 0.05 lot with a 1 x ATR stop of about 100 pips), that is about **$3.8 per event, about
    $30 a year**.
- **It is useless for passing a challenge alone:** 8 trades a year means about 0% pass in 6 months, the same as luck at
  that frequency.
- **Where it fits:**
  - **capital preservation and long-term diversification:** 1 trade per ~6 weeks, small stops, flat before the
    statement;
  - a second, independent edge to combine with CVM; OPUS 1 owns the portfolio layer.
- **Clock:** 2010-2014 uses the unverified server-clock convention. It can blur the effect, not create it.
- **Next real proof:** a paper/demo forward test on upcoming FOMC days, or the one-time 2025+ exam (needs a new owner
  yes; the earlier yes was only for M82's gate).

## DOWNGRADE (self-audit after the result, `src/m84_audit.py`, `audit.json`)
The sealed verdict (W1-W4 pass) stands as written, but M84 is now **RESEARCH ONLY: not a candidate, not for the EA, the
portfolio or the 2025+ exam.** The sealed rules had no placebo test; that was a design mistake.

| Same GBPUSD trade, gross | Days | Total | Mean per trade | t |
|---|---|---|---|---|
| FOMC days 2010-2022 | 103 | +$101 | $0.98 | 1.73 |
| **Same weekday one week BEFORE** | 102 | **+$197** | **$1.94** | **2.82** |
| All other Tue-Thu | 1,905 | +$124 | $0.07 | 0.41 |
| FOMC days 2010-2016 only | 56 | +$8 (net -$4) | $0.14 | 0.16 |
| FOMC days 2017-2022 only | 47 | +$93 | $1.98 | 3.33 |

- Days with no Fed meeting did better, so the result is not evidence of a Fed-day premium.
- 103 random non-FOMC days match or beat the FOMC total 8.5% of the time, so it is not significant against ordinary days.
- All the profit is in the second half.
- The week-before figure is itself a post-hoc finding. It must not be turned into a strategy on this data.
