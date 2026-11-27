# Batch 4 preregistration: H-RD, policy-rate-differential change drift (S018 candidate)

Written 2026-11-20 by claude-opus-5-5, before any event-conditional FX return was computed.
- Already computed: the rate dataset (`build_rate_dataset.py`) and the power numbers (`event_study_v9.py power`). The
  power numbers use unconditional volatility only.
- Not yet run: `event_study_v9.py run`.

Owner authorisation (20 Nov 2026): free official interest-rate and policy data ending no later than 31 Dec 2024. No
payment, accounts, premium data or broker access. 2025-2026 stays unopened.

## 1. Economic research reviewed (honest depth)
**Abstract-level reading only.** Full methods could not be retrieved this session (paywalls, HTTP 403/404).

| Source | Read | Relevance |
|---|---|---|
| Eichenbaum & Evans (1995), QJE 110(4), doi 10.2307/2946646; NBER w4271 | Abstract | Contractionary US policy shocks lead to persistent, **delayed** appreciation, inconsistent with immediate overshooting. Shocks are VAR or narrative innovations (unexpected by construction), monthly horizon. This is the economic basis for a *gradual* response |
| Lustig & Verdelhan (2007), AER 97(1); NBER w11104 | Abstract | Carry: high-rate currencies earn positive excess returns. A **level** effect, distinct from a change effect |
| Brunnermeier, Nagel & Pedersen (2008), NBER Macro Annual; NBER w14473 | Abstract | Carry returns are negatively skewed, with crash risk tied to funding liquidity |
| Kuttner (2001) JME; Faust et al. (2003) JEEA; Andersen et al. (2003) AER; Engel (2016) AER | **Not read** (403/404; DOIs from memory unverified) | Surprise measurement needs fed-funds futures; FX reacts to news within minutes. Cited as background only, not used |

**What the literature implies for this test.** Documented evidence of delayed response concerns *unexpected* shocks at
monthly horizons. Our signal is the **announced change in the in-force rate**, which is largely *expected*. Many
changes are priced beforehand. Any drift we find may be weaker than in the literature, or absent.

## 2. The four concepts, kept separate
| Concept | Definition here | Treatment |
|---|---|---|
| (1) Carry | **Level** of d = i_foreign − i_USD | Secondary diagnostic D1 (weekly sign(d) × spot return, and with financing). Not traded |
| (2) Change in policy-rate differential | Δd on its in-force date | **PRIMARY hypothesis H-RD** |
| (3) Expected vs unexpected | Requires market expectations (fed-funds futures, OIS) | **NOT IDENTIFIABLE** with authorised free official data. No rate change is called a "surprise". The H-RD signal is the *announced* change |
| (4) Financing vs broker swap | Theoretical financing = notional × d / 360 per night; broker swap = financing − markup (unknown) | Diagnostic D3. Costs use a 0.5 pip/night swap **charge** regardless of side (conservative). FundedNext swap rates are not published in readable text |

**Distinct mechanism.** A rates-based signal (central-bank decisions), unlike every price-pattern strategy S001-S013 and
the S017 liquidity proxy. It is not S011 (an FOMC-day USD basket around the announcement): H-RD trades each pair after
the change is in force, in the direction of the differential change, from all five central banks.

## 3. Data and point-in-time rule
- **Rates** (`outputs/v9/POLICY_RATES_DAILY.csv`), with server-side end date 31 Dec 2024:
  - USD: Fed (FRED DFEDTAR, then the midpoint of DFEDTARU/L);
  - GBP: BoE IUDBEDR;
  - EUR: ECB deposit facility rate;
  - AUD: BIS series for the RBA cash rate, which matches the RBA official list exactly (57/57 changes 2000-2022-08);
  - NZD: BIS series for the RBNZ OCR from 17 Mar 1999 (the RBNZ site refused automated access).
- **Noise filter:** changes under 5 bp are filtered out (BIS AUD contained sub-basis-point noise).
- **Pre-test FX:** Fed H.10 noon NY rates (FRED DEXUSAL/EU/UK/NZ), 1999-01-04..2022-09-30, server-limited. These are
  disjoint from the M15 development data, which starts at 2022-10.
- **Point in time:** series are dated by the in-force (effective) date, and every decision is public by the end of that
  date. A signal therefore uses a change only from the first price strictly after E:
  - pre-test: the first H.10 fixing on a later date;
  - development data: the broker 19:00 bar (about noon NY) on the first broker business day after E.

  For some FOMC entries FRED dates the announcement day itself; the rule is still causal, because entry is at noon NY
  the next day.

## 4. Primary hypothesis and test (frozen)
- **H-RD:** for pair XXXUSD, on a date E where the in-force differential changes (same-date changes netted;
  |Δd| ≥ 5 bp), sign(Δd) × (return from the first fixing after E to 5 fixings later) has a positive mean.
- **Sample:** E in 2000-01-01..2022-09-30, with the exit also within that window: 438 pair-events on 251 event dates
  (power file).
- **Inference:** cluster by event date (mean across pairs on that date), then a t-test across clusters.

**Rejection criteria (all five must pass to implement the strategy):**
| Gate | Requirement |
|---|---|
| G1 | Primary clustered mean > 0 and t ≥ 2.5 (a single primary test; horizons 1, 10, 20 are reported, not gates) |
| G2 | Mean > 0 in at least 2 of 3 subperiods: 2000-07, 2008-14, 2015-22Q3 |
| G3 | Mean signed 5-day pips minus BASE round-trip cost minus a 7-night × 0.5 pip swap charge > 0 (pair-event mean) |
| G4 | Actual clustered mean > 95th percentile of 1,000 placebo draws. Each event is shifted ±20-60 business days with the same sign; seed 20261120 |
| G5 | Development confirmation, M15 2023-2024 (≈54 pair-events): mean net pips > 0. Directional check only; no power for significance |

**Power** (`outputs/v9/power_numbers.json`): the cluster SE of the mean is about 0.094% per 5 days. The minimum
detectable effect at 80% power and t = 2.5 is **about 0.31% (about 23 pips)**, against a cost of about 5.6 pips.
The test can only detect a large drift. A failure means "no large drift", not "no drift".

## 5. Execution rules if (and only if) all gates pass: S018 (frozen now, not tunable later)
- **Signal:** each development-data event as in G5.
- **Order:** BUY or SELL XXXUSD at the open of the broker 19:00 bar on the first broker business day after E. Fixed stop
  80 pips, target 160 pips, time exit after 480 market slots. Not inside the 00:00-02:00 settlement window.
- **Execution:** engine v8, 0.01 lot, BASE/STRESS costs, swap 0.5 pip/night. Reported under P0 (formal policy) and P1
  (owner-authorised research exception, simulation only).
- **Pass:** S018 becomes a frozen candidate for independent review. It is not traded and not opened on the holdout.
- **Fail:** H-RD is REJECTED and preserved, and no strategy file is created.

## 6. Secondary diagnostics (reported, never used for selection)
- D1: carry level.
- D3: financing per night versus the modelled swap charge.
- By-pair results.
- USD-driven vs foreign-driven events.
