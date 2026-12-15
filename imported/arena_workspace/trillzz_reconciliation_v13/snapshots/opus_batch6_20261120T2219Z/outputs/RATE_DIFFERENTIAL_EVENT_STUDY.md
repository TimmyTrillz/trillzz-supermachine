# Rate-differential event study (batch 4, H-RD): REJECTED

Date: 2026-11-20. Model: claude-opus-5-5.

**Status:** the design was sealed at 15:51:29Z in `outputs/v9/V9_PREREGISTRATION.md` (sha256 `1305f35a…`, with all
inputs hashed in `V9_SEAL_SHA256.txt`) and then run once, unchanged.

**Evidence files:** `outputs/v9/event_study_results.json` and `outputs/v9/EVENT_STUDY_PAIR_EVENTS.csv` (every pair-event).

**Question:** after a change in a country's policy rate relative to the US rate, does XXXUSD keep drifting in the
direction of that change?

## Decision: REJECT. No strategy was implemented; S018 does not exist as a strategy file
| Gate | Requirement | Result | Pass? |
|---|---|---|---|
| G1 | Clustered 5-day mean > 0 and t ≥ 2.5 (2000-2022, 251 event dates, 438 pair-events) | mean **−0.057%**, t **−0.45** | ✗ |
| G2 | Positive in ≥ 2 of 3 subperiods | +0.031% (2000-07, t 0.21); −0.164% (2008-14); −0.126% (2015-22) | ✗ |
| G3 | Net of costs > 0 | gross **−4.0 pips**, net **−9.7 pips** per pair-event | ✗ |
| G4 | Above 95th percentile of 1,000 placebos | 13.5th percentile (placebo median +0.032%, p95 +0.172%) | ✗ |
| G5 | 2023-2024 M15 development data, net > 0 (53 pair-events, 32 dates) | +9.2 gross, **+3.7 net pips**, t 0.44 | ✓ (no power) |

Four of five gates fail. The only positive sign comes from the short 2023-2024 sample, which has no power. It is not
evidence: the 2000-2022 history, with eight times as many events, points the other way.

## Other horizons and splits (reported, not used for decisions)
| Horizon | Clustered mean | t | Gross pips | Net pips |
|---|---|---|---|---|
| 1 day | +0.056% | 1.07 | +1.2 | −4.4 |
| **5 days (primary)** | **−0.057%** | **−0.45** | −4.0 | −9.7 |
| 10 days | −0.188% | −1.14 | −21.8 | −27.4 |
| 20 days | −0.218% | −1.01 | −18.9 | −24.5 |

**By pair** (5-day t): AUD −0.39, EUR −1.46, GBP +0.38, NZD −0.81.

**By driver:**
- US-driven (Fed changes, 61 dates): mean −0.148%, t −0.89.
- Foreign-driven (190 dates): mean −0.027%, t −0.18.

Nothing approaches significance. If anything, the 10-20 day signs lean toward *reversal*, not drift. That is consistent
with announced changes being anticipated, then partly unwound.

**What the power analysis means here:** the test could reliably detect only a drift of about 0.31% (about 23 pips) per
5 days. The data rule out a drift that large. A small drift below cost (about 5.6 pips) cannot be excluded, but it
would not be tradable.

## The four concepts, separated
1. **Carry (rate level), secondary diagnostic D1** (weekly, 2000-2022, sign(d) × return):
   - spot only: AUD +0.10%/wk (t 2.06), NZD +0.07% (1.40), EUR +0.02% (0.38), GBP −0.03% (−0.75);
   - with financing: AUD t 2.86, NZD t 2.24.

   This resembles the documented carry premium. It is close to holding AUD and NZD long for most of 2000-2022, comes
   with crash risk, and the t-values ignore that. It was **not preregistered as a hypothesis**, so it is not a finding.
   A carry test would need its own preregistration and the real broker swap rates.
2. **Change in the differential:** the primary test, **rejected**.
3. **Expected vs unexpected:** not identifiable with free official data. Measuring surprises needs futures or OIS
   expectations, which are not authorised. No change was labelled a surprise. A plausible reason the signal fails is
   that most changes were expected.
4. **Financing vs broker swap** (D3, 2023-24; theoretical financing per night at 0.01 lot):

   | Pair | Average differential vs USD | Financing |
   |---|---|---|
   | AUD | −1.02% | about −0.18 pips/night for a long |
   | EUR | −1.61% | −0.47 pips |
   | GBP | −0.24% | −0.08 pips |
   | NZD | +0.09% | +0.02 pips |

   The study charged 0.5 pips/night regardless of side (conservative). The broker's actual swap equals financing minus
   a markup, and FundedNext does not publish it, so it remains unknown.

## Failures and limitations kept on record
- Announcement times were not used, because the Fed and BoE times were not verified and RBNZ pages were blocked. This
  makes entries later than the announcement and could miss a fast early drift. However, the 1-day horizon was also
  insignificant (t 1.07, and negative after costs).
- RBNZ and RBA data are taken via BIS. RBA was verified against the RBA's own list; RBNZ was not.
- The ECB deposit rate was chosen over the MRO before 2024. This was preregistered and not varied.
- Literature was read at abstract level only. Four core papers could not be retrieved.
- The ledger records H-RD as REJECTED, and the ID S018 is retired with this hypothesis. The 2025-2026 data were not
  opened.
