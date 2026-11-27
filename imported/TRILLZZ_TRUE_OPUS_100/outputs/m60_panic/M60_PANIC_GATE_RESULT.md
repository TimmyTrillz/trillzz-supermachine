# M60-PANIC gate result: FAIL (structural; it cannot pass under any VIX history)

Date 2026-11-27 · model claude-opus-5-5 · prereg sealed 379da6d4 (before any number) · script `src/m60_panic_gate.py`
· output `m60_panic_gate.json`.

## The VIX download did not happen
- The owner approved FRED VIXCLS (1990-2024).
- FRED reset every command-line connection: curl gave "Connection was reset" and PowerShell timed out.
- The built-in browser was refused for fred.stlouisfed.org.
- No other source was used. The owner approved FRED only, and the CBOE file contains 2025+ data.
- No VIX value was seen.

## What was computed (unconditional FX + costs only, as sealed)

| Cross (sell, 0.01 lot) | RMS of 10-day P&L | Cost per trade (two USD legs + swaps) | cost/RMS | P($50 stop hit) |
|---|---|---|---|---|
| AUDJPY | $21.59 (2.78%) | $2.84 | 0.131 | 2.4% |
| NZDJPY | $17.90 (2.73%) | $1.70 | 0.095 | 1.3% |
| CADJPY | $20.61 (2.48%) | $0.77 | 0.037 | 1.8% |

- **K** = 3.849 (38 tests).
- **Correlation:** mean |corr| between the crosses = 0.812, so each event is worth only **1.14** independent trades.
- **Cost:** the mean cost/RMS is 0.088, which leaves 0.062 of the 0.150 ceiling for detection.
- **P3 (stop rarely hit):** PASS, with a median of 1.8%.

## Why it FAILS whatever the VIX says
- **To pass P1,** the test needs N_eff >= (3.849 / 0.062)^2 = **3,830**. That is about 3,350 panic events, or **96 a
  year**.
- **With no-overlap 10-day holds, the most events physically possible in 1990-2024 is 798** (one every 11 business
  days, as if every possible day were a panic). That gives N_eff <= 912 and **S_req >= 0.215 > 0.150**.
- **So P1 fails for every possible VIX series.** The event count cannot change the verdict, and the VIX download is
  not needed for this decision.
- Real panics are a handful a year, which would put S_req around 0.4-0.6.

## Decision
- **FAIL. M60 is closed at this horizon,** as sealed. There will be no variants: no other threshold, hold, franc or
  USD legs.
- No return, P&L or signal-conditioned number was computed.

## What it means for the money goal
- A rare-event strategy cannot be proven with 35 years of data. Panics don't happen often enough to separate skill
  from luck.
- Even if it were real, a few trades a year cannot produce $400 a week.
- What the money goal needs is a strategy that trades often enough to be proven, at a horizon where costs stay small.
