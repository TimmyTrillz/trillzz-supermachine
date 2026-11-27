# Updated final status (after v12: carry closure, HistData time-zone audit, weekend power gate)

Date: 2026-11-20. Model: claude-opus-5-5 (system-stated; the user's `/status` row in MODEL_ID.md is still blank).

The previous version is in `outputs/archive_pre_v12/UPDATED_FINAL_STATUS.md`.

## Decisions
| Status | IDs |
|---|---|
| Eligible for funded execution or the final holdout | **none** |
| RESEARCH ONLY | S011, S019 |
| REJECTED | S001-S003, S005-S010, S012, S013, S017, S018. S008's original results are INVALID |
| BLOCKED_DATA | S004, S014, S015, S016 |
| BLOCKED (power gate failed; never implemented, returns never inspected) | H1 weekend-reopen reversal |

## This round
1. **Batch 5 closed.**
   - Five earlier carry pages that used +$119/yr or −$414 now carry a **SUPERSEDED** banner.
   - Their original bytes are archived. The hashes match the v10 checkpoint.
   - The corrected fixed-lot figures stand: +$75.04 / +$24.58 / −$66.09 per year; worst −$511.79.
   - S019 is unchanged and was not re-optimised.
2. **HistData time zone, tested day by day** (HISTDATA_TIMEZONE_AUDIT.md):
   - **2019-24 files follow EU daylight-saving dates.** EU_DST fits all 935 pair-days; NY_LOCAL fails all 54 mismatch
     days.
   - 2018 files follow NY local time.
   - The v11 "unexplained Sunday quotes" were a one-hour conversion error: the count goes from 30,830 to 0.
   - Impact on v11 2023-24 costs is ≤ $2.10. The 2018-22 New-York-session tail claim is withdrawn
     (TICK_CONVENTION_ERRATA_v12.md).
   - Feb and May 2023 provider gaps are listed in full in `outputs/v12/HISTDATA_MISSING_INTERVALS.csv`.
3. **Weekend-reopen power gate:** **FAIL** (WEEKEND_REOPEN_POWER_GATE.md). It was preregistered and hashed before any
   statistic was computed.
   - **Power vs cost:** for large gaps a test would need **11.1 pips** gross reversal (4 h) against a generous ceiling of
     4.9 pips. The smallest detectable edge alone (6.7 pips) exceeds the ceiling.
   - **Data:** 21.2% of the sampled trade windows touch provider gaps (limit 20%).
   - **Consequences:** no coverage extension, no frozen hypothesis, no strategy.
   - **Bug found during the run:** a run-1 bug in the G3 denominator was fixed and disclosed. Run 1's output is
     preserved.
4. **Next distinct mechanism (recommendation only):** month-end foreign-equity hedge rebalancing (S004). It needs owner
   authorisation for free equity-index data up to 2024-12-31.

## Standing constraints (unchanged)
- **Risk limits:** P0 ($1,000) is the baseline; P1 is research only. $12.50 / $25 / $50 / $150.
- **Data and trading:** 2025-26 untouched; no live trading, accounts, payments, credentials or risk-limit changes.
- **Broker facts:** actual broker swaps and the commission lot basis remain **UNKNOWN**.
