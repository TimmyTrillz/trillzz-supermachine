# Search B batch 31: intraday reversion on scheduled-news-free days (TB-EXEC-006; pre-registered 2026-12-15, before running)
Mechanism (inventory / market-making): with no scheduled high-impact news for either currency, intraday extensions are
mostly order-flow imbalances that dealers absorb and later unwind, so they should revert; on news days moves carry
information and trend. Overlap: B10 K1 session-extreme fades and HR b2 H1 overreaction fades were unconditional (failed);
B23 conditioned 2-10 day holds on US news; C7/C20 use news for surprise/drift; S18 is a 10-min NY window. No test has
conditioned SAME-DAY reversion on the absence of scheduled news. LANES.md (trillzz-team) could not be reached (no access).
Data: ForexFactory calendar archive thread-c/data/ff_calendar (2010-01..2023-03, High impact, parsed as in C10),
B's MT5 M15 FX7 bars. Period 2010-01-04..2023-03-31; D 2010-2016, V 2017-2023Q1. 2025-26 sealed.
Quiet day for a pair = no High-impact event for either of its currencies between 00:00 and 20:00 UTC that day.
Rule (FX7 = EURUSD GBPUSD AUDUSD NZDUSD USDJPY USDCAD USDCHF): o7 = open of the 07:00 UTC bar; a = daily ATR14 known before
the day. Scan M15 bar CLOSES from 08:00 to 15:45 UTC; at the first close with |close - o7| >= k x a, fade it at the OPEN of the
next bar (no look-ahead). Target o7, stop 0.4 x a beyond entry, time exit 19:45 UTC. One trade per pair per day.
Counted variants: quiet days, k in {0.5, 0.8} (2). Reported controls, not counted: same rule on news days (2).
Costs: fx_costs v3 base (selection) and stress via rp.py; $37.50 sizing.
Gates: D n >= 40, mean > 0, t >= 2; V mean > 0 at base and stress, t >= 1.65 (one-sided 5%, Holm over 2), >= 4/7 V years
(2017-2023, 2023 partial) positive; quiet-day mean must exceed the news-day control in both periods. No parameter changes.
