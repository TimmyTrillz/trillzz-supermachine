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
- TB-EXEC-006 (owner 01:52 UTC 15 Dec, supersedes 005): every cycle = executed test or documented blocker + next avenue; C = structural/behavioural/institutional FX. LANES.md / trillzz-team repo not reachable from here; shared queue is chatgpt-share/org/QUEUE.md (C updates its own row).
- C27 Fed vs ECB weekly balance-sheet growth -> EURUSD (prereg 365af8cc; FRED WALCL + ECB ILM.W.U2.C.T000000.Z5.Z01, ISO week = Friday): NO-GO 0/16. The portfolio-balance sign worked in 2010-17 and reversed in 2018-24. X31.
- C28 USD funding stress (FRED DCPF3M - DTB3; old M31, unblocked) -> USD (prereg 2439f6c4): NO-GO. The near-miss USD6 k2.5 H3 follow had V +0.19 R (t 2.2, Holm 0.20). It is carried by 5 crisis days (Mar 2020, 2022); without them it is negative. ~6 signal days/yr. DCPF3M has growing gaps since 2020. X32 UNDERPOWERED.
- C28B: the frozen C28 near-miss on unused 1999-2009 FRED H.10 noon rates (prereg 4f35d843) FAILED: +0.004 R, day-t 0.03, 2008 -36.8 R. X32 is now NO_EDGE.
- Register: 32 mechanisms, NO_EDGE 23, UNDERPOWERED 1.
- FRESH DATA RESOURCE: FRED H.10 daily noon FX 1999-2009 (EUR, GBP, AUD, NZD, CAD, CHF vs USD) in thread-c/data/fred_h10. No lane has used pre-2010 FX, so it can serve as an out-of-period check for any daily FX rule. It is close-only (no high/low).
- How-to: the laptop RC session (Python) reaches FRED, ECB, SNB and MOF. After stop_remote_control, wait ~2 min (send_later) before device_stage_files.
