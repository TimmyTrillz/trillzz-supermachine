# Two hundred intraday FX configurations

Freeze this specification before replay. Test twenty signal recipes with ten clock/holding combinations each. These are 200 executable configurations and related hypotheses. The primary pair is AUDUSD. Treat 2023 as development and 2024 as a chronological check. EURUSD July–December 2025 and February–October 2026 are a secondary transfer check. These periods were used elsewhere in the project. Keep 1 November 2026 onward sealed.

At 08:30, 10:00, 11:30, 13:00 and 14:30 Europe/London, each recipe reads the last eight completed and consecutive M15 midpoint candles. Test 60- and 180-minute scheduled exits for each clock. Each configuration has one clock, one exit horizon and at most one trade per day. Each candle requires at least five quotes, boundary quotes within two minutes, and no internal gap over five minutes. Label candles 0 to 7 from oldest to newest. Use the sign of the rule for direction. A zero, tie, or failed condition skips the signal. A range below 1 pip uses 1 pip in denominators.

| ID | Signal recipe |
|---|---|
| 01 | 15-minute reversal: opposite of the last close-to-close move. |
| 02 | 30-minute reversal: opposite of close 7 minus close 5. |
| 03 | Hour continuation: close 7 minus close 3. |
| 04 | Two-hour continuation: close 7 minus open 0. |
| 05 | Moving-average separation: mean of closes 4–7 minus mean of closes 0–3. |
| 06 | Typical-price snapback: opposite of close 7 minus the eight-bar average of (high + low + close) / 3. |
| 07 | Range-location fade: close 7 in the top quartile of the eight-bar channel signals short, bottom quartile signals long. |
| 08 | Semivariance continuation: difference between squared positive and negative close-to-close moves. |
| 09 | Wick-pressure fade: sum of lower wicks minus sum of upper wicks over the last four completed bars. |
| 10 | Efficient trend: take the eight-bar net displacement when its absolute size is at least 35% of gross successive movement including open 0 to close 0. |
| 11 | Large-body fade: opposite of the last candle body if its absolute size is at least the median absolute candle body of the preceding seven. |
| 12 | Breadth continuation: up-bar body count minus down-bar body count across eight candles. |
| 13 | Linear fitted trend: least-squares slope of the eight closes. |
| 14 | Acceleration: displacement from open 4 to close 7 minus displacement from open 0 to close 3. |
| 15 | Close-location pressure: sum over the eight bars of (2 × close − high − low) divided by max(range, 1 pip). |
| 16 | Volatility-conditioned drift: follow two-hour direction if median range of bars 4–7 exceeds median range of bars 0–3, otherwise fade it. |
| 17 | Close-return median continuation: median of seven close-to-close changes. |
| 18 | Prior channel release: trade above the high or below the low of the previous four bars when the final close clears that extreme. |
| 19 | Swing migration: trade when the high and low of the latest four bars both shift higher or both shift lower than the first four. |
| 20 | Directional flow reversal: take the opposite of the summed normalized bodies, where each body is divided by max(its range, 1 pip). |

Reuse the Phase 1 relative-move replay's quote and fill model. Observe bid/ask, latency of 250 ms / 1,000 ms and adverse market execution residual of 0.2 / 0.8 pip per side in base/stress. Charge $14 per standard FX lot round trip. Maximum entry spread 2 pips and entry wait 30 seconds. Attach a 24-pip stop and 48-pip target on fill. Model a delayed executable stop and limit target. Use $12.50 planned risk, including 2 pips gap reserve and stressed execution in the 0.01-lot sizing calculation (0.04 lots). Exclude a historical window if its path or scheduled exit lacks adequate coverage, or if it overlaps the historical EUR/USD news proxy ±15 minutes. AUD-specific news handling and actual FundedNext fills remain unverified. The scheduled-window quote-coverage filter is retrospective and a data limitation.

Qualification requires at least 100 primary trades pooled and at least 35 in each year in both cost models, positive net in each year and model, baseline pooled profit factor ≥1.20, pooled stress profit after removing the five largest winners, and a one-sided family-wise p-value ≤0.05 on 2024 daily stress net. Compute the family statistic by centering all 200 aligned daily P&L paths and circular resampling common ten-weekday blocks, 4,999 draws. No inference of untouched statistical confirmation from previously used years. EURUSD transfer is diagnostic.

Replay all 200 using 180-weekday primary windows, $5,000 starting allocations, +$400 then +$200 on fresh balances, two distinct nonzero-P&L trading days per stage, the Quick Strike ratio, and 30-calendar-day inactivity. Run 60-day inactivity for every configuration recording a Phase 1 pass in either model. Fixed firm floor $4,600 and firm daily limit $200. Internal floor $4,750 and daily stop $37.50. Size down near the floor. Report observed Phase 1 and joint passes, distinct overlapping starts, hard breaches, inactivity, and the best observed balance delta. Promotion to independent validation requires passing the economics gates, at least 60% observed joint passes and at most 5% hard breaches in both models. The 180-weekday horizon is a research decision. Keep all results and source hashes.
