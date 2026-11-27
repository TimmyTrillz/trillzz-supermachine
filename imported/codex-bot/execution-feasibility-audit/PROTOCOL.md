# Frozen EUR/USD execution feasibility audit

Measure whether ordinary 30-minute EUR/USD moves leave room to cover modeled round-trip costs. The midpoint-imbalance, London-fix reversal and cash-open continuation rules stay parked. Use no signal, trade direction, position, stop or target.

## Population and clock

- Use the 961 previously pinned NYSE-session dates from 3 January 2023 to 30 October 2026. This is a fixed comparison calendar, so conclusions apply to these dates. Include early-close dates. Keep November 2026 onward sealed.
- Use MetaQuotes-Demo EUR/USD bid/ask ticks and the archived broker DST mapping. Audit exactly three entry clocks in London civil time: **09:00**, **12:00**, and **15:00**. These represent the previous morning decision, London midday, and the London–New York overlap. Use only one **30-minute** horizon from actual entry in each scenario. No alternative clocks or horizons.
- Require coverage from the archived high-impact EUR/USD news proxy and exclude timestamps from 15 minutes before the entry clock through 45 minutes 35 seconds after it, inclusive. This covers the maximum entry delay, exit delay, and 15-minute buffer. Report news exclusions against all 961 dates.

## Quotes and cost

- Use the first valid two-sided quote at or after the window clock and strictly before clock plus 30 seconds with spread at most **1.2 pips baseline** or **0.8 pip stress**. A valid quote has positive bid and ask at or above bid. Use the first valid exit quote from entry plus 30 minutes through five seconds later, inclusive. Apply no exit spread cap.
- Require every interval between successive valid quotes from entry through exit to be at most 60 seconds. Retain unavailable entries, exits and continuity failures under separate statuses.
- Baseline round-trip break-even midpoint movement is half the entry spread plus half the exit spread plus **1.4 pips** ($14 per standard lot). Stress adds **0.5 pip per side plus half the entry spread**. Entry and exit spreads are measured separately from each scenario's actual quotes. For either direction, the signed midpoint move in the eventual forecast direction must exceed this cost for a positive exit.
- Measure absolute exit-minus-entry midpoint movement. Report medians, interquartile bounds, absolute-move-to-cost ratios, and shares at or above 1× and 2× break-even. The absolute move uses the realized endpoint direction and therefore measures available movement, with no estimate of directional accuracy, strategy expectancy, or P&L. Scenarios can use different entry ticks or select different dates. Windows on the same date can be dependent.

## Feasibility screen

A window warrants considering a new directional hypothesis only if its stressed sample supplies **at least 50 usable dates in every observed year**, at least **50%** of all stressed usable dates reach **2×** that date's modeled break-even movement, and at least **40%** reach 2× in **each** observed year. Include the partial 2026 cohort in both per-year gates. The 2× threshold requires a cushion beyond bare cost, and the per-year floor guards against a single year carrying the result. This screen grants research priority only. Any later candidate preserves $12.50 planned risk and the original Stellar Lite gates. No result unlocks the sealed interval.
