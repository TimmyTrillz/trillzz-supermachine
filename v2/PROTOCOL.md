# V2 research protocol

Exactly two candidates are registered. Use the frozen v1 London opening-range breakout as the control. Compare the candidates independently. Each uses the identical rules throughout evaluation and funding. The first V2 evaluation uses 2 January 2023 through 30 October 2026 where available, with January 2025 through October 2026 as the v1-comparable development slice. All of this history has informed the project. Preserve 1 November 2026 onward for independent validation. As of 26 November 2026 this gives fewer than 20 possible weekday sessions and fewer than the 100 trades required by the original gate. Leave this interval sealed.

## Shared execution

EUR/USD bid candles on M15. Use London clock time with British Summer Time. Evaluate closes at 08:45, 09:00, 09:15, 09:30, 09:45, 10:00, 10:15 and 10:30 on weekdays. All bars must be completed and consecutive. For a valid signal use the first quote before 30 seconds have elapsed with a spread at most 1.2 pips and executable price within 1.5 pips of the signal close. Enter using ask for buys or bid for sells. If that first eligible quote puts the stop outside 6 to 25 pips or inside the broker stops level, discard the signal. An expired signal may be followed by a later valid signal. Accept one fill per London day.

Place the specified rounded broker stop and a target at twice the actual fill-to-stop distance. Exit on stop, target, noon London, risk lock or a high-impact news embargo. Apply the existing 15-minute embargo on either side of relevant EUR and USD events, with the same historical TradingView proxy as v1. Require calendar coverage. Use the v1 execution, volume rounding, server clock, cost reserve, and account limits at fixed $12.50 planned risk on the starting $5,000 account. The native Study runs collect the trade stream. Apply path-dependent risk via the existing phase and payout ledger. Account orders are disabled in the research build.

## Trend pullback

Let seven consecutive closed M15 bid bars be B0 through B6 from oldest to newest. B6 is the signal and B5 the pullback. Buy when all conditions hold.

- B4 close exceeds B0 close by at least 8 pips.
- B5 closes below B4 close and above B0 close and below its own open.
- B6 closes above its own open and at least 0.5 pip above B5 high.
- Place the long stop 1 pip below the lower low of B5 and B6.

Sell the mirrored rule. B4 closes at least 8 pips below B0. B5 closes above B4, below B0 and above its own open. B6 closes below its own open and at least 0.5 pip below B5 low. Stop 1 pip above the higher high of B5 and B6.

## Failed-breakout reversal

Build the range from the 08:00 and 08:15 London bid candles. Accept an 8 to 30 pip range. The candle immediately before the signal must close inside the range, inclusive. The signal close must be inside both edges by at least 0.5 pip. A long requires the signal low to break the bottom by at least 1 pip and its high to stay at or below the upper edge. Stop 1 pip below the signal low. A short requires the signal high to break the top by at least 1 pip and its low to stay at or above the lower edge. Stop 1 pip above the signal high.

## Selection and stress

Test each candidate once at baseline and once at the v1 spread/slippage stress settings. Use $14 per lot round trip. The native stress pass multiplies observed spread by 1.5 for entry eligibility and increases the sizing reserve by 0.5 pip per side. The ledger applies 0.5 pip per side and half the observed entry spread as an incremental round-trip cost, then runs a separate seeded missed-fill and gap sensitivity on that trace. This stress model leaves historical stop crossings priced from the original quotes.

Classify the candidate as reject when the comparable development slice shows baseline or execution stress expectancy at or below zero, or baseline profit factor below 1.20. Carry candidates above all three screens into the original sequential challenge and 130-weekday funded models. A fresh final evaluation needs at least 100 trades, positive baseline and stress expectancy, profit factor at least 1.20, at least 60% historical joint completion within 180 weekdays, and no more than 5% hard breaches. Record time to pass, inactivity and withdrawals separately. For an eligible candidate, forward demo requires 30 trading days and 20 fills under the original brief. Report calendar-year and direction contributions and the profit from the five largest winners to expose concentration. The 2025–2026 slice remains development evidence.
