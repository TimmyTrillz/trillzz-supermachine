# S030 out-of-time register: frozen before any 2015–2022 S030 return was computed (2026-11-26)

- **Model:** claude-opus-5-5
- **Workspace:** OPUS_100
- **Owner request (in chat):** "TEST THE ONLY SURVIVOR".

## Read first
- **S030 is a duplicate of a closed mechanism.** It is M05 in the shared registry ("month-end pre-fix move reversal"), which True Opus rejected as S013 and which is on DO_NOT_RETEST. **This test settles that disagreement only.** It is not a new idea and introduces no new parameter.
- **Why it is the candidate:** in the 2026-11-26 audit, S030 was the only strategy positive in both 2023 and 2024 and under stress at conservative costs (+$26.64, 52 trades).
- **Its variant was chosen on 2023 data** out of several, so its 2023–2024 result is optimistic by construction.

## Rule (exactly as frozen in `outputs/code/strategies_batch2.py::s030`, parameters `{"mode": "rev", "k": 0.5}`)
- **Pairs:** AUDUSD, NZDUSD, EURUSD, GBPUSD.
- **Signal bar:** 17:15 broker time on the last Monday–Friday calendar day of each month. That is 45 minutes before the London 4pm fix, which falls at 18:00 broker time all year under the verified EU-DST clock.
- **Signal:** r = close now − close of the last bar of the previous month. Trade only if |r| ≥ 0.5 × ATR14(M15) × √1000.
- **Direction:** **against** r (reversal).
- **Exits:** stop = target = max(15 pips, 8 × ATR14 in pips); maximum hold 16 bars (4 hours).
- **Fills:** next-bar-open entry; engine v2.0.0 (gap-aware stops and targets; same-bar stop first).
- **Code:** the signal function is called unchanged. Only the start date is moved from 2023-01-01 to 2015-01-01.

## Data
- **Source:** MetaQuotes-Demo M15 bid bars from `DATA_EXT/mt5_demo_2010_2024` (manifest sha256 in `MANIFEST_15Y.csv.sha256`).
- **Loaded:** 2014-07-01 to 2022-12-31. 2014 serves only as ATR and previous-month-end warm-up.
- **Signals:** 2015-01 to 2022-12 only. These years were never examined for S030.
- **Not used:** 2023–2024 (already seen) and nothing after 2024.

## Costs (conservative, `trillzz-costs`)
- **Spreads:** EURUSD 1.0, AUDUSD 1.2, GBPUSD 1.4, NZDUSD 1.6 pips, doubled at broker hours 23 and 0.
- **Slippage:** 0.3 pip per side.
- **Commission:** C14 = $0.14 per 0.01-lot round trip.
- **Stress:** spread × 1.5 plus 1.0 pip slippage per side (reported, not decisive).
- **Size:** 0.01 lot.

## Statistics
- **Random-twin null:** 20,000 twins with the same entry and exit bars, random direction and the same costs, seed 20261119. The larger of the empirical and analytic-normal p is used.
- **Block bootstrap:** 10-day blocks, 5,000 resamples.
- **Reality Check:** Bonferroni with **M = 101** configurations: p_RC = min(1, 101 × p).

## Decision rule (fixed)
**PASS only if both hold at the conservative base:**
1. Net > 0 in at least **6 of the 8** years 2015–2022.
2. **p_RC < 0.01.**

Otherwise **REJECT**: S030 is closed, and M05 stays closed. A PASS would only reopen M05 for one more sealed test on unseen data. Nothing goes to the demo on this result alone. Thresholds are not changed after the numbers are seen.
