# Gold, Nasdaq-100 and S&P 500 Phase 1 replay

Freeze before P&L. Use MetaQuotes-Demo bid/ask ticks for XAUUSD, USTEC and US500 as proxies for FundedNext XAUUSD, NDX100 and SPX500. Gold starts May 2025, and the indices start January 2023. End before November 2026. Use New York wall time with DST for all setups. Use the existing exchange closure fixture on the indices. Exclude any actual holding window overlapping the EUR/USD news proxy by 15 minutes. No overnight positions.

## Setup rules

Use completed, contiguous 15-minute midpoint bars. One signal at its stated clock per setup and date. Trade long for a positive signed signal and short for a negative signal. Threshold O is one median 15-minute high-low range in the eight bars preceding the decision. The gold session reference is 01:00–03:00 New York. Overnight and premarket features use complete observed CFD tape in the stated interval. Prior cash close is the last eligible previous exchange session's quote just before 16:00. Exact directional mirrors, thresholds and closed bars are in the implementation.

| ID | Setup | Entry NY | Exit by NY |
|---|---|---|---|
| G1 | Fade a sweep and rejection of the earlier gold range | 04:00 | 08:00 |
| G2 | Follow the London-session gold drive after a shallow countertrend pullback | 06:00 | 10:00 |
| G3 | Follow a gold recovery through the prior session close after an opposing morning drive | 10:00 | 14:00 |
| G4 | Fade a gold midday displacement when alternating candles signal low efficiency | 12:00 | 15:30 |
| G5 | Fade a large opening gold impulse when the last completed candle rejects it | 05:00 | 09:00 |
| G6 | Follow gold when the early New York advance overtakes an earlier opposing range move | 09:00 | 13:00 |
| N1 | Fade a Nasdaq cash opening gap when its first half hour erases part of the gap | 10:00 | 13:30 |
| N2 | Follow a broad, efficient Nasdaq opening drive that extends the gap | 10:30 | 14:30 |
| N3 | Follow a Nasdaq breakout with same-direction S&P cash-session confirmation | 11:00 | 14:30 |
| N4 | Follow a Nasdaq lunch compression breakout on high candle-body conviction | 13:30 | 15:45 |
| N5 | Fade a Nasdaq opening-range extreme retest after afternoon rejection | 14:45 | 15:55 |
| N6 | Follow Nasdaq when its afternoon impulse restarts the direction of the cash open | 15:00 | 15:55 |
| S1 | Fade the S&P's failed sweep of the first half-hour cash range | 10:30 | 14:30 |
| S2 | Follow a steady S&P cash-session trend from favorable range location | 13:00 | 15:45 |
| S3 | Fade a displaced S&P when successive morning closes alternate | 13:00 | 15:30 |
| S4 | Follow a lagging S&P toward Nasdaq when Nasdaq leads and S&P begins to turn | 12:30 | 15:45 |
| S5 | Follow an S&P afternoon reversal that recaptures the cash opening level | 14:00 | 15:55 |
| S6 | Fade S&P morning extension if prior-session direction conflicts and momentum has waned | 15:00 | 15:55 |

For both cost models, stop distance is 1.35 × O, subject to floors of $3 for gold, 18 points Nasdaq and 5 points S&P. Target is 2.2× stop. Entry requires spread at most 25% of stop distance and a fresh quote within 30 seconds. Base assumes 250 ms and 0.2 observed entry spreads of adverse residual per market side, stress 1 second and 0.7 spreads. Minimum adverse residuals are specified in code. Model gold commission as 0.0018% of notional on each side (conservative reading of conflicting public presentation), index commission as zero, with an additional spread/slippage sensitivity in stress. Use 100 oz/lot gold and 10 units/lot indices. Size down using $12.50 and $25.00 separately, with 0.01 step/minimum and an alternate 0.10 minimum for indices. Use conservative 1:10 simulated leverage and margin no greater than 25% of initial allocation. Stops exceeding available minimum-lot budget are skipped. Gold lot step and both hypothetical index minimum-lot assumptions require validation against actual account specs. Quote adequacy checks are retrospective.

Replay Phase 1 at $5,000 with +$400 booked profit, two qualifying days, Quick Strike profit below 30%, firm daily $200 and static $4,600 floor. The research internal limits are $75/day and $4,700 equity. Mark worst liquidation-side quote including fee. Reduce lot near the floor. The 180-trading-weekday horizon and 60-day inactivity are test settings, with 30-day inactivity as a stricter sensitivity for any repeating rule. One position per setup-day. Report rolling starts for context and one fresh start per successive, non-overlapping 180-weekday block for repeatability. List dated hits. Also report first and second chronological block economics, actual costs, sample size and concentration. Promotion requires two non-overlapping stressed passes for the same setup/risk/minimum-lot case, positive stress net with the top five wins excluded, at least 100 fills and at least 35 in each of the two chronological halves, with net positive both halves in both execution models. A history screen cannot prove future performance or FundedNext fills. Continue to seal November 2026 onward.
