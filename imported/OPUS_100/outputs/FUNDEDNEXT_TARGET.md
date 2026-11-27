> **CORRECTION, 2026-11-26 (audit):**
> - **Wrong claim:** the line below saying ACCOUNT_C "matches the funded-stage 3% rule" was wrong. FundedNext also counts realised losses, and v1 did not.
> - **Fixed by:** ACCOUNT_C v3 (sealed 80b34726).
> - **Pass odds are now out of date:** they assumed v1 sizing. Under v3 a monthly strategy's stops are tighter, so the odds will be lower. They must be recomputed before they are relied on.

# Building the bot to pass the FundedNext challenge (2026-11-26)

## The rules (Stellar Lite, $5,000)
Published conditions, read from FundedNext's help pages on 2026-11-21 by the True Opus project (`TRILLZZ_TRUE_OPUS_100/outputs/ACCOUNT_RULES_EVIDENCE.md`). Re-check before buying.

| Rule | FundedNext | Our ACCOUNT_C |
|---|---|---|
| Phase 1 target | +8% = **$400** | - |
| Phase 2 target | +4% = **$200** | - |
| Time limit | **none** | - |
| Daily loss | 4% = $200 (floating, swaps and fees included) | $100 (stricter) |
| Max loss | 8% = $400 (equity) | $300 (stricter) |
| Funded stage: max at risk at any time | 3% = **$150** | **$150 (same)** |
| Minimum trading days | 2 per phase (5 for older accounts) | - |
| EAs | MT4/MT5 under $50k, with an EA add-on fee | - |

**ACCOUNT_C already matches the funded-stage 3% rule and is stricter than the challenge limits**, so a bot built to ACCOUNT_C would also be allowed after passing.

## The maths of passing
These figures come from a simple random-walk model:
- the yearly mean and swing of the CVM portfolio from `premia_gate/cvm_gate.json`;
- the target, versus the $400 maximum loss;
- daily limits, fat tails and stop-outs ignored.

They are an illustration, not a forecast.

| Size | Edge | Pass phase 1 | Typical time | Pass both phases |
|---|---|---|---|---|
| 0.01 lot (ACCOUNT_C) | **none** (costs only) | 37% | ~3.4 years | **21%** |
| 0.01 lot | modest (Sharpe ~0.35) | 78% | ~3.1 years | 66% |
| 0.01 lot | good (Sharpe ~0.6) | 90% | ~2.5 years | **84%** |
| 0.03 lot* | none | 46% | ~5 months | 29% |
| 0.03 lot* | good | 68% | ~5 months | 53% |

\*0.03 lot with month-long stops would risk about $140 per trade, so it **breaks ACCOUNT_C** and fits only one position under the funded 3% rule. It is shown only to illustrate the trade-off. Changing size is the owner's decision.

## What this means
1. **The edge decides whether you pass; size only decides how fast and how risky.** With no edge, bigger trades make passing a coin flip. Even then, the funded account slowly bleeds.
2. **No time limit is the important rule.** A slow, real edge at 0.01 lot has a good chance of passing, but it takes about 2–4 years.
3. **The risk limits are protection, not a source of profit.** Loosening them speeds things up only when there is an edge. Without one, it just speeds up failure.
4. **So the plan stays the same, with the challenge as the scorecard.** Prove the CVM edge on long history first. Then judge every candidate by its chance of passing both phases and its time to pass, not just by profit.
