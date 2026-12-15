# PREREG: B23 historical candidate recovery audit (Search A, TB-EXEC-005), 2026-12-15
Object (FROZEN, no parameter changes): Search B fx23.py variant R|FX18|k1.5|news_follow|H10|s2.5. On a US NFP/CPI/FOMC calendar date,
any USD pair whose 21:00-21:00 UTC daily move >= 1.5 x ATR14 (prior bar) -> trade in the move's direction; enter 01:00 UTC on the next
daily bar, exit 01:00 UTC ten daily bars later, stop 2.5 x ATR14; 0.01-lot sizing at $37.50; costs = fx_costs base (v2 = v3 base for
USD-quote and USD-base pairs). Selected by B as the best of 72 batch-23 variants on 2010-24: every number here is on SEEN data.
Data: 2010-2024 MT5 M15 bid bars + US_EVENT_CALENDAR_2010_2024.csv. 2025-26 stays sealed. Role: long-term candidate only; NOT tuned
toward 14-day payout; no variant below may replace the frozen rule.

Checks (each reported, none used to change the rule):
A0 Reproduction: ChatGPT figures 2010-17 83 trades +6.955 R PF 1.458; 2018-24 98 trades +18.117 R PF 2.067.
A1 Event clustering: trades grouped by signal date (same US release). Event-level sum-R t-stat and cluster-robust t; share of net R
   from the top 5 events and from 2022-23; leave-one-year-out mean; number of distinct events.
A2 Point-in-time news: every traded event checked for (a) publication on the official schedule before the event (scheduled vs
   unscheduled/emergency), (b) release time before the 21:00 UTC bar close that triggers the signal, incl. US/EU DST gaps,
   (c) calendar date = MT5 daily bar label. Trades failing (a) or (b) are removed and the result recomputed.
A3 Signed swap: replace B's fixed swap points (USDJPY/USDCAD/USDCHF charged -5 points both sides) with fx_costs v3 signed rate-based
   swap (FRED rates, 2-month lag, Wednesday triple; base markup 1%, stress 2%).
A4 Delayed execution: entry at 01:00 (frozen), 03:00, 07:00, 13:00 UTC and next day 01:00; exit time unchanged.
A5 Portfolio overlap: concurrent open positions; (i) max-open caps 1/2/3 (first come, ties alphabetical); (ii) one risk unit per
   event (event legs share $37.50 equally).
A6 Raw-price rebuild: independent re-implementation from raw M15 bid + bar spread (Search A code, not B's engine); match rate and R
   correlation vs B's ledger.
A7 Multiple-testing context: report the 72-variant neighbourhood (k, H, stop) at the same costs; selection haircut.

Decision rule (fixed now): B23 KEEPS "long-term candidate" status only if ALL hold on 2018-24: event-level t >= 2.0; 2010-17 mean R > 0;
mean R > 0 after point-in-time removals, after signed swap (base) and with 07:00 delayed entry; raw rebuild matches >= 95% of trades
with R correlation >= 0.95. Otherwise it is downgraded to "shadow observation only". Either way the forward shadow continues.
