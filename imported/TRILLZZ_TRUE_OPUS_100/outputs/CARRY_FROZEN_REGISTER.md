# Carry frozen register: S019, equally weighted four-currency carry vs USD (batch 5)

Frozen 2026-11-20 by claude-opus-5-5 before `src/carry_study_v10.py run` was executed. The hashes are in
`outputs/v10/CARRY_SEAL_SHA256.txt`. Only P0 and P1 risk policies, research only. No live deployment.

## 0. Prior exposure (declared)
Batch 4's secondary diagnostic D1 (outputs/v9/event_study_results.json) already computed weekly pair-level carry for
2000-2022 (sign of the differential × weekly spot return, with and without financing).
- **Results already known:** AUD positive (t 2.86 with financing), NZD positive (t 2.24), EUR about zero (0.93),
  GBP slightly negative (−0.30).
- **What follows for this register:**
  - The pre-test history is therefore **not** unseen for AUD and NZD at the pair level.
  - The specification below was **not** chosen from those results: it uses all four currencies with equal weights, as
    in the published equally weighted carry trade, and a different (monthly) schedule.
  - No currency was dropped or overweighted.
  - The prior exposure means p-values here are optimistic: a pass would be weaker evidence than its nominal level.

## 1. Independent motivation (methods read this session)
| Source | Read | Relevant method |
|---|---|---|
| Burnside, Eichenbaum, Kleshchelski & Rebelo, NBER w14054 (RFS 24(3) 2011) | Working-paper text (decoded locally) | **Equally weighted carry trade**: long every currency whose interest rate is above the home currency's, short every one below. Non-overlapping monthly observations, Jan 1976-Jul 2009. Forward-rate returns; bid-ask spreads lower the Sharpe ratio (GBP home 0.748 → 0.507) |
| Lustig, Roussanov & Verdelhan, NBER w14082 (RFS 24(11) 2011) | Working-paper text | Portfolios sorted on forward discounts. Under covered interest parity, forward discount = interest differential. HML_FX log excess return 4.8%/yr, Sharpe 0.54 net of bid-ask (11/1983-03/2008) |
| Lustig, Roussanov & Verdelhan, NBER w16427 (JFE 111(3) 2014) | Working-paper text | "Dollar carry": long all foreign currencies when the average foreign rate is above the US rate. Sharpe above 0.50; returns split into an interest part and a predictable spot part |
| Brunnermeier, Nagel & Pedersen, NBER w14473 | Abstract | Carry is negatively skewed, with crash risk |
| Menkhoff et al. (2012); Fama (1984) | **Not read** (no verified URL) | Not used |

## 2. Frozen specification
| Item | Frozen value |
|---|---|
| Universe | AUD, EUR, GBP, NZD vs USD (all four workspace pairs; none selected) |
| Direction | s = sign(i_x − i_USD) of official policy rates (outputs/v9/POLICY_RATES_DAILY.csv); 0 if equal |
| Weights | 1/4 per currency; a neutral currency holds cash (0) |
| Observation and holding | Monthly. Observation = last common H.10 fixing of each month (pre-test), or the last M15 bid close of each month (dev). Hold until the next observation. Non-overlapping |
| Data-availability lag | Rates in force at the close of the **3rd business day before** each observation (defers 28 of 324 changes; outputs/v10/PIT_AUDIT.json) |
| No look-ahead | Signal rates are dated at least 3 business days before entry; entry at the observation fixing; FX is never used in the signal |
| Interest / financing | B = \|d\| × days/365/100 per active leg, from signal-time policy rates. A **proxy** for C (tradable forward carry, not observed) |
| Broker swap D (not observed) | S0 = B (proxy); S1 = B − 1.0%/yr markup; S2 = no credit, 0.5%/yr charge; S3 = 0.5 pip per calendar night charge (triple-Wednesday convention) |
| Transaction costs | BASE spread + entry slip + commission, a full round trip per active leg per month (no netting) |
| Samples | **Pre-test:** holdings Dec 1999 → Sep 2022 (Fed H.10, disjoint from the M15 data). **Dev confirmation:** Dec 2022 → Dec 2024 (M15 bid). 2025-26 unopened |
| Sizing and stop risk (feasibility only) | 0.01 lot per leg. A 4-leg basket needs a stop of about 55 pips per leg to stay within the $25 aggregate; a single leg about 113 pips for $12.50. The stop-hit share is measured, not optimised |
| Basket / USD risk controls | Mandatory 4-leg basket (all-or-none). Net USD exposure reported every month. USD-exposure-matched control |

## 3. Statistical acceptance criteria (frozen)
- **Inference:** non-overlapping monthly observations; circular block bootstrap (12-month blocks, 10,000 resamples,
  seed 20261120); one-sided p.
- **Multiple testing:** Holm across the two primary claims, family α = 0.05 (smallest p ≤ 0.025, the other ≤ 0.05). A
  project-wide Bonferroni check, 0.05/19 = 0.0026, is also reported.

| Gate | Criterion |
|---|---|
| C1 | Theoretical total return A+B has mean > 0 and passes Holm |
| C2 | Carry beyond USD exposure: (A+B) − n_t × EW-basket total return has mean > 0 and passes Holm, where n_t is the book's net foreign exposure |
| C3 | Mean A+B > 0 in at least 2 of 3 eras: 2000-07, 2008-14, 2015-22Q3 |
| C4 | At least 240 independent months (pre-test has 273) |
| C5 | Executable proxy under S1, after costs: mean > 0 and p ≤ 0.05 |
| F | Historical broker swaps reconstructable for these pairs and periods: **FAILS by construction**. FundedNext publishes no readable swap table or history (CARRY_FINANCING_FEASIBILITY.md) |

**Decision rule:**
- **REJECTED** if C1, C3 or C4 fails.
- **RESEARCH ONLY** if C1, C3 and C4 pass but C2, C5 or F fails.
- **Implement one frozen strategy** only if every gate including F passes. That is impossible here, so **no strategy
  will be implemented in batch 5 under any result**.

**Power** (outputs/v10/carry_power.json, spot volatility only):
- 273 months; MDE about 5.5%/yr.
- Power about 66% if the true Sharpe is 0.5, about 30% if it is 0.3.

## 4. Benchmarks and diagnostics (reported, never used for selection)
- **Passive benchmarks:** long AUDUSD and long NZDUSD (spot, and total return including financing); equal-weight long
  all four (short USD); long USD; the USD-exposure-matched control; and zero-carry spot returns with the same signs (A).
- **Regression:** OLS alpha of A+B on AUD, NZD and EW passive returns, with a block-bootstrap p.
- **Crash episodes:** Aug 2008-Feb 2009, Feb-Mar 2020, Aug-Sep 2011.
- **Account economics:** stop-hit feasibility, P0/P1 notional, account-dollar scaling, and the S3 vs S0 swap gap.
