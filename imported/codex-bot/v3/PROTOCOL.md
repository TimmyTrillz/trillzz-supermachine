# V3 frozen H1-confirmed M15 pullback

One candidate. The hypothesis is that a persistent hourly move supplies enough follow-through for the existing M15 pullback to earn more than its execution costs. Use the identical v2 M15 setup, existing opportunity audit format, $5,000 allocation and $12.50 planned risk. The change is one H1 gate.

## Signal and execution

- On EUR/USD at each eligible M15 decision, take the three immediately preceding consecutive completed broker H1 bid candles. Label their closes H0, H1 and H2 from oldest to newest. At precisely an hour boundary the H1 candle closing at that boundary is available. A partial H1 candle and missing H1 candles make no contribution. If any required H1 candle is unavailable, reject that signal.
- A long requires H0 < H1 < H2 and H2 minus H0 of at least 10 pips. A short requires H0 > H1 > H2 and H0 minus H2 of at least 10 pips. Equality is allowed at the distance threshold. H1 and M15 direction must agree.
- The M15 rule uses seven consecutive completed bid candles B0 to B6. A long requires B4 close to exceed B0 close by 8 pips or more. B5 must close below B4 close, above B0 close and below its own open. B6 must close above its own open and at least 0.5 pip above B5 high. Place the stop one pip below the lower low of B5 and B6. A short mirrors each rule, using B6 close below its open and at least 0.5 pip below B5 low, with stop one pip above the higher high of B5 and B6.
- Check weekday London-time closes from 08:45 through 10:30 at 15-minute intervals. Use the first eligible bid/ask quote within 30 seconds that has spread at most 1.2 pips and price within 1.5 pips of the signal close. Require the stop to be 6 to 25 pips from entry and valid for the broker. An invalid or expired signal does not preclude a later independent signal. One fill per London day.
- Use a broker-side stop, a take-profit of twice actual fill-to-stop distance, and exit at whichever occurs first among stop, target, noon London, news embargo or account risk lock. Preserve the 15-minute buffer on both sides of covered high-impact EUR/USD releases, including closing an open position as the buffer starts. Missing calendar coverage blocks entries. Account day and risk checks use the v1 server clock and ledger.

## Evidence and gates

Run the frozen rules on MetaQuotes-Demo historical bid/ask data from 2 January 2023 through 30 October 2026 and compare the January 2025 through October 2026 slice with v2. Use $14 round trip per lot and the v2 spread/slippage stress and fixed-seed missed-fill overlay. The stress retains the recorded stop-crossing prices. Confirm representative native baseline fills against the tick replay. Compare P&L by year, direction, exit reason and the contribution of the largest wins. Track how much development trading time 100 trades would require at the observed annual pace.

The development screen is positive baseline and stress expectancy and baseline profit factor of at least 1.20 in the comparable development slice. If it clears those, run the v1 sequential Phase 1/2 and funded account models. Preserve 1 November 2026 onward for a final test. Original final gates remain 100 fresh trades, positive baseline and stress expectancy, baseline profit factor of at least 1.20, at least 60% joint phase completion in 180 weekdays and no more than 5% hard breaches. Keep the research EA tester-only.
