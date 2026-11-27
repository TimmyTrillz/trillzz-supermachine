# ERRATA 2026-11-26: C14 commission and EU daylight-saving broker clock

Applied at the owner's request after the cross-session review (`CROSS_SESSION_REVIEW.md`). **No original result, signal file, ledger row or frozen document was modified**; everything here is a separately versioned correction in `outputs/errata_20261126/`, produced by `outputs/code/errata_c14_eudst.py` (engine v2, same spreads/slippage as before). Snapshot of all 225 files taken first: `snapshots/pre_errata_20261126/` + `.sha256`.

## E1. Broker clock: EU daylight-saving dates, not New York + 7h (independently verified here)
Test: mean tick volume and absolute move of the 14:30 and 15:30 broker bars on weekdays, split by US/EU mismatch days (US on summer time, EU not; 35 weekdays in 2023-24) versus all other weekdays. The US 08:30 ET data releases fall at broker 15:30 under both hypotheses outside mismatch weeks, but at **14:30 under the EU-DST clock** and 15:30 under NY + 7h during mismatch weeks.

| Pair | mismatch 14:30 vol / pips | mismatch 15:30 vol / pips | normal 14:30 vol / pips | normal 15:30 vol / pips |
|---|---|---|---|---|
| AUDUSD | 1661.9 / 7.97 | 1355.0 / 4.52 | 523.0 / 2.71 | 1502.8 / 7.1 |
| NZDUSD | 891.3 / 7.19 | 772.3 / 3.8 | 396.3 / 2.43 | 963.9 / 7.12 |
| EURUSD | 1952.1 / 9.03 | 1477.9 / 5.4 | 805.1 / 3.23 | 2209.5 / 9.13 |
| GBPUSD | 2331.1 / 10.48 | 1739.2 / 7.36 | 966.4 / 4.55 | 2410.7 / 11.14 |

The spike sits at 14:30 in mismatch weeks on 4/4 pairs and at 15:30 otherwise on 4/4: the data's clock is **UTC+2 in winter / UTC+3 on EU summer-time dates**, as the TRUE OPUS project found from FOMC and payroll timing. My earlier assumption (broker = New York + 7h) was wrong in those weeks. The tick-volume test in `S034_FINAL_ROBUSTNESS.md` section 2 excluded mismatch weeks, so it **could not** distinguish the two hypotheses; its statement that it "supports a NY-aligned clock" is withdrawn.

Consequences:
- London 07:00 and 16:00 are broker 09:00 and 18:00 **all year**; New York 08:00 and 16:00 are broker 15:00 and 23:00 except in mismatch weeks, when they are **14:00 and 22:00**.
- S034's "timezone-aware" schedule T3 (10:00 start in mismatch weeks) was mis-specified. The correct schedule keeps 09:00 and ends at 14:00 in mismatch weeks.
- S040's mismatch-week trades should have started at 18:00 (not 19:00) and ended at 22:00 (not 23:00).
- Strategies S001-S030 were specified directly in broker hours, so their results do not change. Only the session descriptions attached to them (e.g. S008 "London fix", S003 "London open") are an hour off in mismatch weeks.

## E2. Commission: C14 ($0.14 per 0.01-lot round trip) shown beside the recorded C07 ($0.07)
FundedNext's official page says "$7 … per side" without naming the lot unit; under the standard per-lot reading a 0.01-lot round trip costs $0.14. The lot basis remains unconfirmed (no FundedNext account exists), so both are kept.
- Sum over all 32 selected signal files: base C07 $-6084.48 → C14 $-8831.49; stress C07 $-10680.8 → C14 $-13427.81. Full table: `errata_20261126/C14_RESCORE_ALL_SIGNALS.csv`.
- Positive in both years under base AND stress at C14: **S030** (S030: 52 trades, an unvalidated proxy; still watchlist only).

## E3. S034 and S040 under both corrections (engine v2; gross = zero-cost pips/trade; net USD at 0.01 lot)
35 of 519 S034 signals and 35 of 518 S040 signals change (exactly the mismatch-week days).

| Version | n | gross pips | base C07: 2023 / 2024 = total | base C14: 2023 / 2024 = total | stress C07 total | stress C14 total | PF (base C14) | max DD $ (base C14) |
|---|---|---|---|---|---|---|---|---|
| S034_recorded | 519 | 1.559 | 3.9 / 2.57 = **6.47** | -14.23 / -15.63 = **-29.86** | -41.14 | -77.47 | 0.941 | 60.95 |
| S034_EU_clock | 519 | 1.673 | 11.89 / 0.25 = **12.14** | -6.24 / -17.95 = **-24.19** | -35.73 | -72.06 | 0.952 | 56.65 |
| S040_recorded | 518 | 1.866 | 43.47 / -34.2 = **9.27** | 25.34 / -52.33 = **-26.99** | -44.99 | -81.25 | 0.947 | 71.08 |
| S040_EU_clock | 518 | 2.064 | 57.39 / -37.8 = **19.59** | 39.26 / -55.93 = **-16.67** | -34.59 | -70.85 | 0.968 | 73.81 |

Event studies re-run with the corrected clock (gross pips, same 10-day block bootstrap):

| Leg | n | mean | 2023 | 2024 | 95% CI | break-even C07 / C14 |
|---|---|---|---|---|---|---|
| S034 leg A EURUSD SELL | 518 | 1.9 | 2.083 | 1.717 | [0.079, 3.585] | 1.4 / 2.1 |
| S040 GBPUSD BUY | 517 | 2.008 | 3.865 | 0.159 | [0.065, 3.768] | 1.7 / 2.4 |
| S040 EURUSD BUY | 517 | 1.144 | 2.087 | 0.205 | [-0.426, 2.477] | 1.4 / 2.1 |

Reading:
- The corrected clock nudges both gross means up slightly: S034 from 1.56 to 1.67 pips/trade and S040 from 1.87 to 2.06. This is a bug fix, not a selected variant, and the totals move by only ~$6-10.
- **At C14 every version loses money at base cost, and every version loses under stress at either commission.**
- Under C14 both event-study means fall below break-even (EURUSD 2.1, GBPUSD 2.4 pips). S040 GBPUSD's 2024 mean is only 0.16 pip.
- **Verdicts unchanged: S034 REJECTED (frozen); S040 FAILS the economic bar.** No new configuration is promoted, and none will be tuned from these numbers.

## E4. Other corrections recorded
- **Model:** phases 1-5 of this workspace ran on Sonnet 5.5 (`claude-sonnet-5-5`); from 2026-11-26 the session runs on **Opus 5.5** (`claude-opus-5-5`). Appended to MODEL_ID.md.
- **Account context** (from the owner's other projects, not verified here): the owner's real account is a **£5,000 GBP MetaQuotes-Demo**; no FundedNext account has been bought. The owner's internal P0 policy ($1,000 notional, $12.50 per trade, $25 aggregate, $50 daily, $150 overall) admits only one AUDUSD or NZDUSD 0.01 position, so EURUSD/GBPUSD strategies such as S034 and S040 are not executable under P0 at all. This workspace's `FUNDED_FEASIBILITY.csv` used provisional third-party FundedNext limits and stays labelled provisional.
- **Isolation:** this workspace read other sessions' transcripts on 2026-11-26 at the owner's request (see CROSS_SESSION_REVIEW.md); later work is not independent of them.
