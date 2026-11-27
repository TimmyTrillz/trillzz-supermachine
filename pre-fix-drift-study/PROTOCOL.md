# Frozen EUR/USD 15:00 London pre-fix short

The hypothesis is that pre-benchmark demand for USD creates a positive after-cost EUR/USD short return from 15:00 London over the next 30 minutes. The earlier feasibility audit selected a clock from unsigned movement. This is one development test of direction on the same sample. [Mechanism source](https://www.bankofcanada.ca/2021/10/staff-working-paper-2021-48/)

## Calendar, quotes and score

- Use only the pinned 961 NYSE-session dates from 3 January 2023 through 30 October 2026 and the already archived MetaQuotes-Demo EUR/USD quote endpoints and coverage statuses in the execution feasibility audit. November 2026 onward stays sealed. Do not download or query replacement history. Original clock, news and valid-quote rules are in the [audit protocol](../execution-feasibility-audit/PROTOCOL.md).
- Always short from the first eligible quote at or after 15:00:00 and strictly before 15:00:30 London, with recorded entry spread no more than 1.2 pips baseline or 0.8 pip stress. Exit at the first valid quote from actual entry plus 30 minutes through five seconds later. The 60-second path-gap ceiling and news exclusion from 15 minutes before the scheduled entry to 45 minutes 35 seconds after it both carry forward.
- Gross executable pips are entry bid minus exit ask, expressed in pips. Signed midpoint pips are entry midpoint minus exit midpoint. Net deducts 1.4 pips ($14 per standard lot). Stress also deducts 0.5 pip per side and half the actual entry spread. There are no orders, stops, targets, exit alternatives or parameter variants.
- Use the identically scored 12:00 London short on the same date as a descriptive placebo. Pair by date and cost scenario where both windows are usable. Keep unmatched 15:00 events in all-event estimates. Placebo timing can differ in liquidity and news exposure, so paired results do not isolate benchmark causality.

## Sequence and fixed robustness gates

1. Verify calendar and archived source hashes. From statuses alone count 15:00 entries and usable returns by year and same-day coverage by cost scenario. An actual spread-eligible entry counts even if the exit or path is unusable. Require at least **50 stressed entries in every observed year**, including January–October 2026, before computing signed returns. Save and hash the preflight.
2. Report gross and net means, signed midpoint mean, positive net share, trade counts and paired gross/net increments. Report annual event and paired results. Resample whole calendar quarters with 2,000 percentile bootstrap draws and seed 20261126 for all-event net and same-day paired net increment. Keep both legs in the same cluster.
3. Advance only if there are at least 50 usable 15:00 stressed outcomes in each year, at least 60% paired coverage in both scenarios, positive all-event net and paired net increment under both costs, at least eight stressed paired quarters, positive lower 95% stressed bounds for all-event net and paired net increment, and positive stressed net in at least three calendar years. Reject if any gate fails. Report every gate.

The study is research only. Keep the existing $12.50 planned risk and original Stellar Lite gates for any later EA.
