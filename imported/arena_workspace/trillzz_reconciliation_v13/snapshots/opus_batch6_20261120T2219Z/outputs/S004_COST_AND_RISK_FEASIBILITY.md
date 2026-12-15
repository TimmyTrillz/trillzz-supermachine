# S004 cost and risk feasibility (research only; no strategy exists)

Date: 2026-11-20. Model: claude-opus-5-5.

**Sources:**
- `outputs/s004/s004_power_gate.json`;
- `outputs/s004/FIX_HOUR_SPREADS.csv`: HistData third-party quotes under the verified `HISTDATA_V12` convention.

These are **not** FundedNext prices or fills.

## Execution facts for a 15:00-16:00 London month-end trade
| Item | Finding |
|---|---|
| Window | Broker 17:00 → 18:00 in every season. London and the broker both follow EU daylight-saving dates. US-DST mismatch weeks do not move the London fix |
| Holidays | Last weekday that is not an England-and-Wales bank holiday. 2023-24 has one shifted event: **28 Mar 2024**, because 29 Mar was Good Friday |
| Spread (median entry / exit, sampled month-ends) | EURUSD 0.2/0.2; GBPUSD 1.0/0.85; AUDUSD 1.0/1.1; NZDUSD 1.1/1.0 pips. p90 ≤ 1.75 |
| Commission | Official $7 per side, lot basis unconfirmed. BASE reading $0.14 per 0.01-lot round trip = 1.4 pips |
| Slippage | 0.3 pip per side assumed |
| Round-trip cost | 2.2 (EUR), 2.9 (GBP), 3.05 (AUD, NZD) pips. Sensitivity ($0.07, zero slippage): 0.9-1.75 |
| Fix price | **A retail account cannot trade at the WM/R fix.** Exit would be at market around 16:00, when liquidity is concentrated and prices can spike within the minute |
| News | Month-end days often carry scheduled US releases close to the window (e.g. 09:45/10:00 New York = 14:45-15:00 London in most weeks). FundedNext's funded-stage news rule (±5 min around high-impact news) could reduce credited profit |
| Gaps | The hold is intraday (1 h), so there is no weekend gap. Intra-minute fix spikes can still slip through a stop: **stops do not guarantee the loss limits** |

## Account-risk fit (if a strategy ever existed)
| Policy | Fit |
|---|---|
| $12.50 per trade (cost-inclusive stop risk) | A stop of 2 × RMS plus cost: EUR 40 pips ($4.00), GBP 43 ($4.29), AUD 31 ($3.06), NZD 28 ($2.83) at 0.01 lot. **Fits** |
| $25 aggregate planned stop risk | All four legs: $14.2. **Fits** |
| P0 $1,000 notional | 0.01 lot = 1,000 base units: EUR ≈ $1,082 and GBP ≈ $1,261 **exceed** $1,000; AUD ≈ $662 and NZD ≈ $610 fit. **P0 allows a single AUD or NZD leg only.** The draft finds no equity-flow response for NZ |
| P1 $5,000 (research only) | All four legs ≈ $3,615 fit |
| $50 daily / $150 overall | One-hour exposure of at most $14 planned. Slippage through stops at the fix could exceed the plan |

## Conclusion
- **Execution and risk are not the blockers.** Costs are moderate relative to the paper's magnitudes, and the risk budget
  fits.
- **P0 is binding.** It restricts any test to a single commodity-currency leg, where the mechanism is weakest.
- **The blockers are data (Q3) and the number of independent events (Q1).** See S004_POWER_GATE.md.
