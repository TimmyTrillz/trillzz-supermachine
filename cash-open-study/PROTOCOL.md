# Frozen EUR/USD US cash-open continuation study

One hypothesis. A directional EUR/USD move during the first 15 minutes of the US cash-equity session may reflect sustained cross-market order flow. Test continuation after the move against the same formation-and-entry rule later in the overlap. This is a descriptive clock-time comparison with matched controls, including possible time-of-day effects.

## Calendar and frozen sample

Use scheduled NYSE core cash openings at 09:30 US Eastern from 2 January 2023 through 30 October 2026. Remove exchange holidays and the 9 January 2025 national day of mourning. Keep early-close dates because both observation windows finish before 13:00. Store the official closure fixture and calculate the calendar opportunities before MT5 reads. Keep 1 November 2026 onward sealed. All ticks come from MetaQuotes-Demo EUR/USD. Use the established broker civil clock and historical New York daylight-saving transitions.

## Event, control and prices

- Event formation is 09:30 to 09:45 Eastern. The same-day later clock slot 10:30 to 10:45 is the potential non-open control. No other clock slots or move thresholds are evaluated.
- Compute midpoint change between the last valid quote strictly before the slot start and the last valid quote strictly before its 15-minute end. Each quote may be at most 10 seconds old at its boundary. Require an absolute move of at least **4 pips**. Follow its sign, so an upward move is long and a downward move short.
- Use the first quote at or after the decision and before decision plus 30 seconds with spread at most 1.2 pips baseline or 0.8 pip stress. Enter at ask for long and bid for short. The sole primary horizon is **30 minutes from actual entry**. Exit on the first eligible bid/ask from then through five seconds later. Require calendar proxy coverage and exclude any high-impact EUR or USD timestamp from formation start minus 15 minutes through decision plus 45 minutes 35 seconds. This covers the full holding window and news buffer. Exits use the first valid quote at the horizon without an exit spread filter.
- Price P&L uses the actual bid/ask round trip. Both scenarios subtract 1.4 pips commission ($14 per standard lot). Stress adds 0.5 pip per side plus half the observed entry spread. Report signed midpoint return, gross executable pips, net pips and median maximum favorable/adverse executable excursion anchored at zero. No order, stop, target or lot sizing.

## Matching and preflight

First read only formation and entry-window quotes. Save all statuses and freeze preflight matches before querying any forward holding-window returns. For each scenario, chronologically match one eligible event to one eligible control without replacement, with exact calendar quarter and direction and at most three pips difference in absolute formation move. Rank first by smallest magnitude difference, then same weekday, calendar distance and earliest control date. A control can be on the same date as its event because the two position windows are disjoint. Same-quarter matching is retrospective. If either exit is unavailable, exclude the pair from paired outcomes and retain its status. Never rematch on outcomes. Require at least **60%** of eligible event dates to have an intact pair in each scenario. Also report preflight rates without using exit availability.

Report event-only and matched returns separately, with counts by year, balance and same-date pairs. Check structural overlap and baseline/stress sample sharing. Use 2,000 percentile bootstrap resamples of calendar-quarter clusters with seed 20261126. Keep same-quarter pairs and both intraday slots in the same cluster. The confidence interval describes development uncertainty and can be affected by a small number of quarters.

## Advance only if

Require at least **50 outcome-eligible stressed event dates per year**, at least 60% intact match coverage in both scenarios, positive all-eligible event net and matched net increment under both costs, at least eight stressed matched quarters, lower 95% bounds above zero for stressed all-eligible net and stressed paired increment, and positive stressed event net in at least three calendar years. Keep the $12.50 planned risk and existing Stellar Lite gates for any later EA. November 2026 onward remains sealed regardless of outcome.
