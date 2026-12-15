---
name: thread-c-structural
description: Search C structural FX research from TB-EXEC-005 (15 Dec) on: C24 status, C25+ results
---
# Search C structural research (continues thread-c-avenues.md)
- TB-EXEC-005 (owner, 15 Dec 01:32 UTC): C = structural research only after checking the register, economic rationale and point-in-time data; no rate momentum, no generic price patterns. X15 (Tokyo pre-fix, C24) is Search C's; B confirmed it does no Tokyo pre-fix work.
- C24 timing pitfall: shared/costs/analyze_ticks.py labels Sun and Mon 00:00-01:00 UTC as 'week_open', so the hour-0 row only counts Tue-Fri. The 5-day minimum is first met by Tue 22 Dec. Check moved to 2026-12-22 06:00 UTC; A was asked for an export ending >= 22 Dec 03:00 server time.
- Register CSV is now edited by hand. Do NOT rerun register/build_register.py: it rebuilds the 12 Dec snapshot and drops the later X18/X15/X29/X30 edits.
- Free official weekly flow data, fetched via laptop RC (Python): thread-c/data/flows.
  - MOF weekly securities flows 2005-2026, Shift-JIS, unit 100m yen, revised values only.
  - SNB cube snbgwdchfsgw sight deposits (GI from 2009, total TG from 2011-08), published Mon 10:00 CH.
- 2026-12-15 C25 MOF net flows -> JPY (prereg f37b89e4): NO-GO 0/16.
- 2026-12-15 C26 SNB sight-deposit change -> CHF (prereg 59390b13): NO-GO 0/16.
- Both are new register mechanisms (X29, X30), now NO_EDGE. Register: 30 mechanisms, 21 NO_EDGE. Result: thread-c/results/C25_C26_RESULT_20261215.md. Runner code/weekly_flow_run.py takes any weekly z signal.
