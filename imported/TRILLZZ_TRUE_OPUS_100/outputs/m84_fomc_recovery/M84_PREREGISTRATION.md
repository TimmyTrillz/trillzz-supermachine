# M84: recovered S011, FOMC-day short-USD, one pair, account-rule compliant, tested on never-used 2010-2022

Date 2026-12-15 · model claude-opus-5-5 · sealed in `M84_SEAL_SHA256.txt` before any 2010-2022 GBPUSD price or the
2010-2022 FOMC date list is loaded.

**Owner directive (TB-EXEC-006, pasted 2026-12-15):** "recovering profitable historical opportunities overlooked
across OPUS, TRUE OPUS, SUPERMACHINE ... Strategies with positive results across genuinely separate chronological
periods ... Every research cycle must produce ... An executed historical profitability test. ... No ... contaminated
holdouts."

## What is being recovered and why
- **S011** (True Opus, 2023-2024, 16 FOMC days, four-leg basket): **+$127.11** net modeled; day-level t 2.22.
  - Status in `S011_FINAL_INDEPENDENT_READINESS.md`: **RESEARCH ONLY**, not rejected.
  - It was blocked by notional and risk caps and by FundedNext rule conflicts: entry inside the 00:00-02:00
    settlement window, four same-direction positions, and exit at the statement minute.
- That document prescribes this step: *"register a new, constraint-compliant specification (for example a
  single-pair notional-compliant version, with entry after 02:00 server time and exit at least 5 minutes before the
  statement) before looking at any further data. Then test that new specification on the independent holdout."*
- **Published mechanism:** Mueller, Tahbaz-Salehi & Vedolin (2017, J. Finance).
  - Short-USD excess returns are concentrated on FOMC days, about 75% earned before the 14:15 ET statement window.
  - It is a premium paid to constrained intermediaries for bearing policy uncertainty.
- **2010-2022 has never been used for S011 or for this mechanism in any project.** The paper's sample ends in 2010.
  Registry M12 is "OPEN: research only".

## Choices fixed before data (from the paper, not from results)
- **Pair: GBPUSD,** the highest t-statistic in the paper's Table 1 (GBP +15.2bp, t 2.94). One position only, so no
  one-sided basket.
- **Events:** every **scheduled** FOMC statement day 2010-01-01 to 2022-12-31, taken from the Federal Reserve's
  historical FOMC calendar pages. Unscheduled or emergency meetings are excluded, because they are not known in
  advance.
- **Entry:** BUY GBPUSD at the open of the **02:15 server** M15 bar on the statement day, after FundedNext's
  00:00-02:00 settlement window.
- **Exit:** the earliest of:
  - the open of the M15 bar starting at **13:45 New York time** (15 minutes before the 14:00 ET statement; converted
    to server time with the S011 module's US-DST and EU-DST functions);
  - the stop: 1.0 x ATR14 (daily, from server-day bars up to the previous day) below entry;
  - the target: 2.0 x ATR14 above entry.
- **Intrabar:** a gap beyond the stop or target fills at the bar's open; if one bar touches both, the stop counts
  first.
- **Size:** 0.01 lot (1,000 GBP). P&L = 1000 x (exit - entry) USD.
- **Cost (FundedNext view, trillzz-costs):** (0.35 + 0.40 pip) x $0.10 + $0.14. C14 (E-table 1.4 + 0.6 + 1.4 pips)
  is reported for information.
- **Data:** MT5 M15 bid GBPUSD 2010-2022 (`external_data/mt5_demo/hist`).
- **Clock:** server = London + 2h is verified from 2015. 2010-2014 uses the same convention, unverified; disclosed.
  A wrong clock can only blur the effect.

## Win rules (all must hold)
- **W1:** net after FundedNext costs > 0 over 2010-2022.
- **W2:** random-direction twin z >= 1.645 (one-sided p <= 0.05), with a 1,000-flip Monte Carlo check (seed
  20261127).
- **W3:** at least 8 of 13 years net positive.
- **W4:** still net positive after removing the 5 best event days. This is the same robustness check the reviewer
  applied to B23.

**Reported, not deciding:**
- C14-cost net;
- per-year results;
- $5k Stellar Lite challenge odds at 1% risk vs luck. At about 8 trades a year this is a slow, capital-preservation
  candidate, not a challenge candidate. That is stated in advance.

**Power disclosure:**
- about 104 events;
- the minimum detectable effect is about 0.24 SD per trade;
- the paper-sized effect is about 0.25 SD;
- so the power is only about 50%, and a FAIL does not prove the effect is absent.

Nothing is changed after any number is seen.
