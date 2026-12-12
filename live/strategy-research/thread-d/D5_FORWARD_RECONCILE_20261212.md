# Search D: the 7 frozen forward candidates vs the EA v0.14 engine (TB-EXEC-004), 2026-12-12 ~16:10 UTC
Paper only. All 7 are shadow observations or near-misses, not validated strategies, and NOT combined into a portfolio.
Each candidate's historical trade list (seen data) was replayed through the engine's entry rules alone (per candidate, $37.50,
max 4 open, one per symbol, $150 open risk, net currency risk <= $75, daily guard $160, time-window queue up to 6 h).
Delayed trades keep their original R (not repriced). Code thread-d/code/d5_forward_reconcile.py; table results/D5_FORWARD_RECONCILE.csv.

| Candidate | Signals (years) | Taken | Delayed | Blocked: max open | Blocked: currency exposure | Blocked: daily guard | Mean R all | Mean R taken |
|---|---|---|---|---|---|---|---|---|
| FWD-C12 (big-range follow, FX7) | 256 (2011-24) | 213 | 0 | 2 | 41 | 0 | +0.157 | +0.122 |
| FWD-C20 (news-day follow, FX7) | 470 (2010-23) | 400 | 0 | 0 | 70 | 0 | +0.107 | +0.094 |
| FWD-C22 (6-leg risk-on/off, JPY/AUD/NZD) | 1,903 legs (2013-24) | 1,269 | 0 | 622 | 12 | 0 | +0.045 | +0.062 |
| FWD-B23 (US news follow, FX18) | 181 | 126 | 54 | 1 | 45 | 0 | +0.139 | +0.090 |
| FWD-B24 (CB rate change, all pairs of the currency) | 406 | 185 | 2 | 110 (+1 same symbol) | 110 | 0 | +0.079 | +0.087 |
| FWD-B22 (US CPI straddle, FX7) | 762 | 355 | 0 | 25 | 356 | 26 | +0.061 | **-0.100** |
| FWD-AFX1 (FX18 daily pullback) | no trade ledger saved | - | - | - | - | - | - | - |
B rows re-run 16:00 UTC after B added the symbol column (trades otherwise unchanged; ledgers reproduce).
**B22's bot-executable subset is negative (-0.10 R):** the currency cap keeps only the first USD leg of each CPI straddle, and those legs lose on average.

Structural mismatches between the forward tracker and what the bot can execute (to settle before any candidate goes live):
1. AFX1 enters at the next daily open (~21-22 UTC on Yahoo bars) = inside the rollover block. The bot queues it to 01:00 UTC.
   The tracker should score the 01:00 fill (or the bot needs an explicit exception). Its trade ledger needs saving for parity.
2. B22 is a two-sided stop-entry straddle at the CPI bar. The EA has market entries only; it needs a stop-entry/OCO module
   type. B22 trades the release minute, so on a funded account the +/-5 min news rule counts only 40% of its profit.
3. B24 (and C22) are multi-leg by design: one decision opens a leg in every pair of a currency. The engine's $75 per-currency
   and max-4 limits cut them (C22: 1/3 of legs dropped). Decision needed: size each leg at $37.50 / legs (one bet = $37.50)
   or accept partial fills. Recommendation: one bet = $37.50 total, split across legs.
4. C12/C20 lose 15-16% of signals to the currency cap (several USD pairs signal the same morning = one USD bet). That is the
   intended behaviour; the tracker should report the bot-executable subset next to the raw signals.
5. C20, B23, B24 need the live MT5 economic calendar inside the EA (CalendarValueHistory); the tracker uses an export.
   Event-name mapping must be checked on the first real export (as Appendix B says).
6. B23 entries at Monday 01:00 UTC fall in the week-open block and are delayed to 04:00 (68 of 181).
B agreed (15:57): B24 one-bet sizing is fine if recorded as a sizing change to a frozen candidate; B22 cannot count as a funded strategy unless the news rule is solved.
