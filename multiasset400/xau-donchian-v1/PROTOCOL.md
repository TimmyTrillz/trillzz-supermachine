# XAU-DONCHIAN-V1

Frozen 27 November 2026 from Claude-specified parameters before viewing candidate directional returns.

- Direction: symmetric long and short, tested standalone.
- Daily bar: constructed from bid and ask, New York 16:00 close. Signals use completed bars only.
- Entry: long if close exceeds the maximum close of the prior 20 completed days. Short if close is below the minimum close of the prior 20 completed days. Execute at first quote at or after 16:05 New York and apply the existing gold spread cap. Failed spread gate logs `spread_skip`. One position at a time.
- Stop: fixed at entry at 2.0 × Wilder ATR(20) measured on signal day, placed from actual entry price. Test stops against bid for longs and ask for shorts. A gap through a stop fills at first available quote. Stop never moves.
- Exit: stop, or at the first executable quote at or after 16:05 following a completed close below the lowest close of the prior 10 days for longs, or above the highest close for shorts. One position at a time.
- Size: maximum planned loss $20 including stressed costs. Round down to the instrument lot step. If minimum lot exceeds this risk, log `size_infeasible`. Separately report the smallest per-trade risk at which 90% of signals can size. This is diagnostic and cannot alter the rule.
- Carry: the user approved a fallback because no local XAUUSD specification exists. Assume 6% annualized of notional for both long and short, triple charge Wednesday, with 1× and 2× sensitivity. Label this an assumption, not FundedNext or demo-broker terms.
- Costs: actual bid/ask, existing stressed execution slippage and spread gate. Show both Stellar Lite's published 0.0018% per-side commission and the 0.0016% opening-notional alternate.
- Preflight only: report signals per 180 weekdays, spread skips, size infeasible share, average stop distance, held days and swap per average hold. Best-case net per trade follows the existing preflight-ceiling definition, excludes directional outcomes, and is compared with $8.89. Benchmark is always-long gold at the same size over the same days in market, plus always-long over the whole block. No directional return scoring.

- User approved fresh Dukascopy hourly bid/ask candles instead of ticks for 2015-01-01 through 2020-12-31. Hourly resolution approximates execution at the 17:00 NY candle open after the 16:05 threshold; exact 16:05 fills are unavailable. Keep zero-volume hours out of price bars and do not fill gaps. The data download, SHA256, coverage and preflight are recorded in `download-manifest.json`, `coverage-and-hashes.json`, `hourly-nontrading-or-missing.csv`, `daily-16ny.csv`, `signal-preflight.json`, and `RESULTS.md`.
- The candidate is preflighted with 0.01 minimum/step as an explicit assumption, contract size 100 oz/lot, observed bid/ask, stressed residual slippage and both fee formulas. No directional candidate returns are reported. The $20 cap is tested before any holding-path or challenge replay. The exact preflight finding is recorded in `RESULTS.md`.
