# Search B batch 28: intraday drift after non-US central-bank statement + press-conference windows (TB-EXEC-005)
Pre-registered 2026-12-15 before any intraday CB-window price is examined. Small fixed grid (8 variants), no later tuning.
## Why distinct
Rejected short-duration work: US NFP/CPI/FOMC reactions 15-60 min (HR batch 2 H2), US-news straddle (B22) and conditional reversal
(B23), C7 numeric-surprise drift 30 min after release (CB decisions have ~zero numeric surprise, so they rarely traded), S17A/B,
S18 NY 10:00 liquidity reversal, X15 Tokyo fix (Search C, C24). Not tested: the price path after the soft-information window
(statement + press conference) of non-US banks at SCHEDULED meetings, where tone, not a rate surprise, moves the currency and may be
absorbed slowly (information-processing argument).
## Events (point-in-time: dates come from the banks' published schedules, times are fixed local announcement times)
cb_meeting_dates.csv (sha 38f4c6d3), types scheduled_or_listed / quarterly_assessment, 2010-2024:
- ECB: decision 13:45 Frankfurt time to 2022-06-09, 14:15 from 2022-07-21; window = decision to decision + 105 min (presser end).
- BoE: 12:00 London; window 12:00-13:30 London.
- SNB: 09:30 Zurich; window 09:30-11:00 Zurich.
- RBA: 14:30 Sydney; window 14:30-16:00 Sydney.
Pair: EURUSD, GBPUSD, USDCHF, AUDUSD (currency vs USD). If a window end is not an exact M15 bar, or the event falls on a
day with an FOMC/NFP/CPI release within the hold, the event is still kept (no conditioning on the outcome).
## Rule
m = (open of the first M15 bar at or after window end) - (open of the bar at the decision time), in the pair; a = daily ATR14
known before the decision day. Trade only if |m| >= q x a. Direction: (F) follow sign(m) for the currency; (R) fade.
Entry = open of the first M15 bar at or after window end (market order, B engine). Exit = open of the bar H hours later
(H 2, 6), capped at 19:45 UTC; stop 0.5 x a. One position per pair.
Grid: dir 2 x q (0.15, 0.30) x H 2 = 8 variants, pooled across the 4 banks.
## Costs, periods, gates
Costs: shared fx_costs v3 tiers via rp.py (base for selection; stress must stay > 0 in V). Spread = max(bar minimum spread,
tier table); no extra news slippage because entry is >= 90 min after the announcement. $37.50 sizing.
D 2010-2017, V 2018-2024; 2025-26 sealed. Gates (batch-8 rules): D n >= 40, mean > 0, t >= 2; V mean > 0 base and stress,
Benjamini-Hochberg q 0.10 over the 8, >= 4/7 V years positive, >= 60% grid neighbours positive. Report the mirror direction
too (F vs R are each other's gross mirror, so at most one direction can pass). Survivors -> challenge_sim v4 + forward shadow.
