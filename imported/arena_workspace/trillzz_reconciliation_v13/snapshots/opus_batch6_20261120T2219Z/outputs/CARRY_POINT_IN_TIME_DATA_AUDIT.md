# Carry point-in-time data audit

**Script:** `src/carry_pit_audit.py` → `outputs/v10/PIT_AUDIT.json`, `PIT_AUDIT_EVENTS.csv`. No FX returns are used.

**Question:** when was each policy rate *publicly known*, compared with the date our series assigns to it?

## 1. Series dates vs the central banks' own decision histories (2000 to Aug 2022)
| Currency | Official history read | Series vs official | Dating convention | Public knowledge vs series date |
|---|---|---|---|---|
| USD (FRED target) | Fed open-market table (federalreserve.gov) | 59 of 61 identical. Dec 2015 and Dec 2016 are dated one day **earlier** in FRED (the announcement day) | Mostly the effective day after the FOMC statement; two entries on the statement day | Statement (afternoon ET) on or before the series date. On the two announcement-day entries, the rate becomes public **during** that date |
| GBP (Bank Rate) | BoE Bank Rate history | 42 of 42 | Date changed = MPC announcement day | Public during that date |
| EUR (ECB DFR) | ECB key-rates table, 2000-2012 ("with effect from") | 34 of 34 | Effective date, typically after the Thursday announcement | Public before the series date |
| AUD (RBA via BIS) | RBA cash-rate table | 57 of 57 | Effective date; since 2008 the day after the "2.30 pm" announcement | Public before the series date |
| NZD (RBNZ via BIS) | **Not verifiable** (rbnz.govt.nz returned HTTP 403) | - | Assumed effective date | Unverified |

**Dev window (2022-10 to 2024-12):**
- All 9 FOMC changes are dated by FRED on the day **after** the statement, matching the official FOMC calendar.
- RBA changes match its media releases (effective the day after).

## 2. Disclosure lag adopted (frozen)
**Rule:** the carry signal for a month-end observation uses rates **in force at the close of the 3rd business day before
the observation**.

**Why it is safe:**
- It covers same-day announcements (BoE, two FRED entries) and any date mislabelling of one or two days.
- It also covers a potential NZD convention error of up to 3 business days.
- No series is dated earlier than the official announcement, except possibly the unverified NZD.

**Cost:** 28 of 324 changes (2000-2024) are deferred by one month (listed in PIT_AUDIT_EVENTS.csv).

## 3. BIS observation timing
BIS compiles the RBA and RBNZ series after the fact. The *information*, however, was public at the central bank's own
announcement. The study uses the BIS value only as a record of that public decision, never as if BIS publication were
the release. This is safe for AUD, which is verified against the RBA. For NZD it is an assumption.

## 4. Embargo
- Rates: last date 2024-12-31. FX pre-test: last date 2022-09-30.
- M15 development data: last bar 2024-12-31.
- No 2025-2026 prices were opened. The loader raises on any 2025+ row.
