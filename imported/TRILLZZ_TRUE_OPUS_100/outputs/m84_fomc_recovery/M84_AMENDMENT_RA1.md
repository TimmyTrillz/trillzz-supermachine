# M84 amendment RA1: exit time (before any number is computed)

Date 2026-12-15 · amends M84_PREREGISTRATION.md (sealed 2751cf82) · sealed in `M84_AMENDMENT_RA1_SEAL_SHA256.txt`.

**State when written:**
- Only FOMC **dates** for 2010-2016 had been read from federalreserve.gov historical pages.
- No GBPUSD price, ATR, return or P&L had been loaded or computed.

**Problem found by self-audit:**
- In 2011-2012, statements on press-conference days were released at **12:30 ET**. Otherwise statements were 2:15 ET
  (2010-2012) or 2:00 ET (later).
- The sealed exit at 13:45 ET would therefore hold *through* some statements. That breaks the pre-announcement design
  and FundedNext's news-trade rule.

**Change (the only one):**
- Exit = the open of the M15 bar starting at **11:45 New York time** on every event day: 45+ minutes before the
  earliest statement time used in 2010-2022, and known in advance.
- Stop and target (1.0 / 2.0 x ATR14), entry (02:15 server), pair, events, costs and win rules W1-W4 are unchanged.

**Consequence disclosed in advance:** the holding window is shorter than S011's (02:15 server to 11:45 ET, about 8.5
hours), so the expected effect is somewhat smaller.
