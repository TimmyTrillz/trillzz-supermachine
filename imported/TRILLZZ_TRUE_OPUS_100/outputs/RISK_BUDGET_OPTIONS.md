# Risk budget options for slow-horizon strategies (DRAFT, owner decision, nothing adopted)

Date: 2026-11-26. Model: claude-opus-5-5. Status: **proposal only**. P0 stays in force until the owner picks an
option in chat and the choice is recorded in `outputs/TRIAL_LEDGER.csv`. No returns were computed for this
document. It uses only unconditional volatility already published in `outputs/b7/horizon_power.json` and the
FundedNext limits in `outputs/ACCOUNT_RULES_EVIDENCE.md`. This is a research-design choice for a demo, not financial
advice.

## The problem in one line
Costs make intraday trading hopeless, so only weekly or monthly holds are left. The P0 $12.50 stop is too tight for
those holds: normal noise stops the trade out before the idea has time to work.

## Chance a trade is stopped out by noise alone (no edge, 0.01 lot, 1 pip = $0.10)
Driftless random walk: P(stop hit before horizon) = 2 x Phi(-stop / sd_horizon).

| Pair (sd week / month, pips) | P0 stop $12.50 = 125 pips | Option B $25 = 250 pips | Option C $50 = 500 pips |
|---|---|---|---|
| AUDUSD (130 / 274) | wk 34%, mo 65% | wk 6%, mo 36% | wk 0%, mo 7% |
| EURUSD (156 / 331) | wk 42%, mo 71% | wk 11%, mo 45% | wk 0%, mo 13% |
| GBPUSD (201 / 389) | wk 53%, mo 75% | wk 21%, mo 52% | wk 1%, mo 20% |
| NZDUSD (116 / 244) | wk 28%, mo 61% | wk 3%, mo 31% | wk 0%, mo 4% |

Batch 8's 88% figure was worse than this table because it also charged swap over a 3-month hold.

## Reference limits
| | P0 (now) | FundedNext Stellar Lite $5k (published) |
|---|---|---|
| Risk per trade | $12.50 | none fixed |
| At risk at once | about $25 | funded stage: 3% = **$150** (swaps and commission excluded) |
| Daily loss | $50 | 4% = **$200** (floating, swaps and commission included) |
| Overall loss | $150 | 8% = **$400** |
| Notional cap | $1,000 | none (leverage 1:100) |

One 0.01-lot EURUSD position is about $1,080 of notional, so P0 cannot even hold one EURUSD trade. A 5% weekend gap
costs about $50-65 per 0.01-lot position.

## The three options

### Option A: keep P0 for everything
- **Changes:** nothing.
- **Allows:** intraday and daily strategies only, and those have all failed on cost so far.
- **Consequence:** slow mechanisms (M01 momentum, M19 carry, M38 value, M30 COT crowding) cannot be tested
  honestly. Research on free data is effectively finished. The next step would be paid data or stopping.
- **Risk:** lowest. Nothing new can blow up.

### Option B: weekly sleeve (smallest change)
- **Changes:**
  - risk per trade from $12.50 to **$25**;
  - notional cap from $1,000 to **$2,500**;
  - at most **2** positions open, so at most **$50** at risk.
- **Unchanged:** daily $50, overall $150, 0.01 lot fixed, floating-equity marking.
- **Allows:** holds of 1-2 weeks. Noise stop-outs fall to 3-21% weekly. Monthly holds are still 31-52%, so it is
  marginal for carry and value.
- **Known breach:** P0's 5% shock test. Two positions gapping 5% would lose about $110, over the $50 daily limit.
  The owner would have to accept that rare tail (Brexit 2016, CHF 2015 scale) in writing.
- **Shutdown distance:** 6 full stop-outs reach $150.

### Option C: monthly sleeve inside FundedNext's own rules
- **Changes:**
  - risk per trade **$50**;
  - at most **3** positions, so at most **$150** at risk (exactly the FN 3% funded rule);
  - daily **$100** (half of FN's $200);
  - overall **$300** (75% of FN's $400);
  - notional cap **$5,000** (the old P1).
- **Allows:** monthly holds. Noise stop-outs are 4-20%, so carry, value, monthly momentum and COT become testable.
- **Shock test:** three positions gapping 5% lose about $165-195. That is under FN's $200 daily limit but over the
  sleeve's $100.
- **Shutdown distance:** 6 full stop-outs reach $300.
- **Risk:** highest of the three, but still strictly inside every published FundedNext limit.

## What either option can realistically earn (illustration, not a result)
At 0.01 lot, one position swings about $95-105 a year (one standard deviation). For a 2-3 position book with
correlated USD pairs, the yearly swing is about $170-250.

| Annual Sharpe of the strategy | Expected $/yr | Years to the $400 Phase-1 target |
|---|---|---|
| 0.3 (typical published slow FX factor, after decay) | $50-75 | 5-8 |
| 0.5 (good) | $85-125 | 3-5 |
| 1.0 (rare, and suspicious if seen in-sample) | $170-250 | 1.6-2.4 |

For comparison, S011 under P0 makes about $12-16 a year.

**Honest takeaway:** unlocking a slow sleeve makes slow ideas testable, not rich. At 0.01 lot on $5,000, even a
real edge earns tens of dollars a year. Bigger dollars come only from a bigger account and larger lots, which
should only be considered after an edge survives a sealed gate AND a demo forward test.

## Recommendation (research design)
**Option C, preregistered as a separate sleeve, research and demo only.**
- **Why:** it is the only option under which the remaining open mechanisms can actually be tested. It sits inside
  FundedNext's published limits, so anything that passes is at least rule-compatible.
- **Why not B:** B is a half-step. Monthly holds are still stopped out 31-52% of the time, so they would fail for the
  wrong reason.
- **Conditions:**
  1. P0 stays the baseline for everything else.
  2. The sleeve parameters are sealed before any slow-horizon test.
  3. The sleeve is never resized after results are seen.
  4. The sleeve is demo-only until a gate and a 6-month forward test both pass.

## If the owner picks an option
1. Record the decision as a ledger row with the date and the owner's words.
2. Write `outputs/RISK_SLEEVE_<A|B|C>_PREREGISTRATION.md` and seal it with `trillzz-gate/scripts/seal.py`.
3. Add the sleeve to `src/fxlab/risk_controller.py` and the MQL5 `TRILLZZ_RiskController.mqh` as a new named policy,
   with tests. Never edit P0 in place.
4. Gate the first slow mechanism (suggested: M30 COT crowding or M01 monthly momentum) with `trillzz-gate`.
