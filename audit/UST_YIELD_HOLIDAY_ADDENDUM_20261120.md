# Pre-return market-calendar amendment for frozen Treasury yield FX experiment

Parent published preregistration commit: `44b3719e2bdd60a3a749b144600899991c04fd2c`.

**At this stage NO FX P/L or strategy returns have been calculated.** Source calendar coverage audit identified exactly 3 prior-day-yield signal entries on **December 25**, in 2018, 2019 and 2020, with an 00:00 UTC AUDUSD opening quote but H1 quotes missing from 08:00 to 11:00 UTC (holiday closure). Exactly 2 other source signals have no 00:00 FX entry quote, and must be rejected at entry.

**Frozen amendment (calendar-causal):** Exclude every December 25 at entry based on public calendar knowledge, regardless of symbol, direction or price. If any other admitted trade later encounters missing future held H1 hours, fail unresolved (do NOT retroactively exclude it from the signal schedule). Keep *all other* original rules, 00:00-12:00 UTC hold, 40pip stop, direction sign, costs and $1000/$12.50/$50/$4850 caps unchanged. This is a holiday source-coverage correction before return testing, not fitted alpha parameter adjustment.

No broker authentication, trading, unsealing, fee payments or merges. Proceed to the **one** frozen 2017-2020 development screen only if this calendar addendum is met.
