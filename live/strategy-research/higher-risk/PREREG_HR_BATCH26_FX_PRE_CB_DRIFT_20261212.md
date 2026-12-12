# Search B batch 26: currency drift in the days before non-US central-bank meetings (pre-registered 2026-12-12, before running)
Why: equities drift up before FOMC (Lucca & Moench 2015); batch 13 saw a small pre-FOMC lead. Whether a currency drifts before
its own central bank's meeting has never been tested here. Meeting days = cb_meeting_dates.csv (ECB, BoE, BoJ, RBA, SNB;
types scheduled_or_listed / quarterly_assessment only, so unscheduled moves are excluded; BoC and RBNZ have no list).
Rule: enter 01:00 UTC X trading days before the meeting day (X 1, 2, 3, 5), exit 01:00 UTC on the meeting day itself (before
every one of these banks announces: RBA/BoJ ~03:00-05:00 UTC, SNB 08:30, BoE 11:00-12:00, ECB 11:45-12:45 UTC).
Direction of the meeting currency: (L) long; (S) short; (Y) cycle = sign of that bank's last rate change before the
entry day (no position if none since 2009). Pairs: (U) the currency vs USD only; (A) every FX18 pair containing it.
Stop 2.0 x ATR14 (from the bar before entry). One position per pair. Grid X 4 x dir 3 x pairs 2 = 24 variants.
Periods: D to 2017 (majors 2010+, crosses 2015+), V 2018-24, 2025-26 sealed. Costs: fx_costs v2 tiers via rp.py (base
counts for selection, stress must stay > 0 in V, low reported) and B's own engine; $37.50 sizing; one-day-late check
not applicable (exit is fixed to the meeting) so robustness = entry at 07:00 UTC instead of 01:00.
Pass: batch-8 selection rules (D n >= 40, mean > 0, t >= 2; V mean > 0 base and stress, BH q 0.10 over the 24, years rule,
>= 60% grid neighbours positive). Survivors go through challenge_sim v4 before they count.
