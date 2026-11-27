# Evidence gaps and blocked ideas

Last updated: batch 1 (2026-11-20).

## Data gaps that block entire strategy families
| Family | Data needed | Status | Consequence |
|---|---|---|---|
| Carry / interest-rate differential | Point-in-time policy rates or forward points / swap rates per pair | **Not available** | Blocked. No proxy from FX prices allowed. |
| Macro release surprise | Release calendar with point-in-time consensus and actual values | **Not available** | Blocked. Clock-based "news hour" filters are allowed only as *risk filters*, not as surprise signals. |
| Order flow / microstructure | Bid+Ask tick history, signed volume, dealer order book | **Not available** (BID OHLC + tick_volume only) | Blocked. tick_volume is an activity count, not signed flow. |
| Equity-hedging rebalancing (S004) | Point-in-time equity index returns in USD | **Not available** | S004 recorded as BLOCKED_DATA. |
| Options-implied volatility / risk reversals | FX options data | **Not available** | Blocked. |
| Commitments of Traders positioning | CFTC COT history with release timing | Not in workspace | Blocked (would need external download; not done). |

## Verification gaps
- **Broker timezone**: inferred (EU-DST rules, UTC+2/UTC+3) from the US payroll spike moving from broker 15:30 to 14:30 in the early-November DST-mismatch week (2023-11-03, 2024-11-01). Not confirmed by the broker. All session/fix strategies (S002, S003, S005, S006, S009) depend on it.
- **Costs**: `spread_points` is 0 on 17-56% of rows; an assumed all-in cost is used (ENGINE_AUDIT.md). Real broker terms unknown.
- **Intrabar path**: M15 OHLC cannot tell whether stop or target was hit first inside a bar. Conservative rule (stop first) is applied.
- **Literature depth**: most journal full texts are paywalled; claims are taken from abstracts, publisher/RePEc records and working-paper versions (see `verification` column of RESEARCH_LOG.csv). Effect sizes in the papers were not re-derived.
- **Extrapolation**: several mechanisms were documented in other markets/eras (R007 Ruble, R008 US equities, R011 US equities). Their transfer to 2023-24 G10 spot FX is a hypothesis we test, not a finding.
- **Sample size**: 2 years of data. Daily-horizon strategies (S001, S008) produce only a few hundred mostly overlapping-in-information trades; weak power.
