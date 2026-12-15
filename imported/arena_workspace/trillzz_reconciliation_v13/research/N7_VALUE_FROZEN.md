# N7 frozen specification: long-horizon currency value (bounding diagnostic, RESEARCH ONLY)

Frozen 2026-11-20, before any signed N7 return was computed. The gate (`gate/selection_gate.py`) used only unsigned magnitudes: 218 months, basket sd 2.77%/month, MDE 8.63%/yr at t = 3.0 with 80% power.

**Status before running:** BOUNDING_DIAGNOSTIC + RESEARCH_ONLY.
- The test is underpowered for the plausible 1-3%/yr effect. It can only bound large effects.
- It is not an approved-account backtest: the monthly hold is unstopped, which breaches the $12.50 stop cap at 0.01 lot.

## Mechanism (family F22, narrow M38)
Exchange rates revert slowly toward fundamental value. A currency that has depreciated a lot over five years tends to earn a positive excess return next.

References (from memory, not re-read this session):
- Asness, Moskowitz and Pedersen (2013, JF), "Value and Momentum Everywhere";
- Menkhoff, Sarno, Schmeling and Schrimpf (2017, RFS), "Currency Value".

Both use real exchange rates and broad cross-sections. This test uses **nominal** rates as a proxy, because no CPI is on disk. Over 1999-2022, the inflation differentials of these four currencies against the US were under about 1%/yr, against typical 5-year FX moves of 20-40%.

It is NOT a replication. It is not in the known registry, but global novelty is not claimed.

## Data
FRED H.10 noon buying rates, already on disk and not downloaded here:
- DEXUSAL, DEXUSEU, DEXUSNZ, DEXUSUK, 1999-01-04..2022-09-30, quoted as USD per foreign unit.

BIS CBPOL daily policy rates for AU, XM, NZ, GB and US.
- They are a proxy for 1-month rates and forward points, which are not available.

The protected 2025+ FX holdout and the 2023-24 M15 development files are not touched.

## Rule
1. **Month-end price.** S_t is the last valid observation in the calendar month.
2. **Signal.** At the end of month t, for each currency i: v_i,t = -ln( S_i,t / mean(S_i,t-66 .. S_i,t-54) ). This is the 13-month average centred five years earlier.
3. **Position.** Position p_i,t = sign(v_i,t): long the foreign currency if it is cheap, short if it is dear.
4. **Excess return over t to t+1.** x_i,t+1 = ln(S_i,t+1 / S_i,t) + (r_i,t - r_US,t)/1200. Rates are the policy-rate levels at the end of month t, in percent per year.
5. **Portfolio.** The portfolio return is the equal-weight mean over the currencies with a valid signal: R_t+1 = mean_i p_i,t * x_i,t+1.
6. **Sample.** Signals run from 2004-07; returns are measured to 2022-09.

## Costs (monthly, in return units)
- **Turnover.** Each position change (entry, or flip counted as 2) costs a round trip of 2.4 pips (base) or 4.1 pips (stress), divided by S.
- **Financing markup** beyond the policy-rate differential: 0.5 pip per night (base) or 1.0 pip per night (stress) for every position, times 30.4 nights, divided by S. This is the S019 assumption; FundedNext publishes no swap history.

## Preregistered outputs and decision
- Mean monthly R (gross, base, stress), annualised.
- Newey-West t (lag 3).
- 95% CI.
- Two halves: 2004-07..2013-06 and 2013-07..2022-09.
- Alpha against the equal-weight always-long-foreign basket (OLS, Newey-West lag 3).
- Per-currency descriptive means. These are not separate tests and do not count as discoveries.

**Decision on the base after-cost series:**
- **PREDICTIVE_SIGNAL_RESEARCH_ONLY** requires all of the following:
  - Newey-West t >= 3.0;
  - both halves have a mean > 0;
  - alpha t >= 2.0;
  - stress mean > 0.
- **NOMINAL_ONLY:** 2.0 <= t < 3.0. This fails the project-wide multiplicity threshold.
- **NOT_SUPPORTED:** t < 2.0. The report also states whether the 95% CI still contains the plausible 1-3%/yr. If it does, the result is UNDERPOWERED, not "no effect".

Whatever the result, N7 cannot be traded under P0 and is not a validated candidate. No parameter changes are made after the results.
