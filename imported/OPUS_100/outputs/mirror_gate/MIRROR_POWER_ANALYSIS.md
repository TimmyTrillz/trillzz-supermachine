# MIRROR POWER ANALYSIS: can unseen data settle T15M? (2026-11-26)

**Answer: no. Do not spend the 2025–2026 holdout on this.**

- **Pre-registration:** `T15M_PREREGISTRATION.md`, sealed `2b100cbb…a69`. The script checks the seal before it runs.
- **Data used:** only 2010–2024 data that had already been examined (T15A's 1,026 trades). No 2025–2026 file was opened.
- **Code and numbers:** `outputs/code/power15m.py` and `power.json`.

## The best case for the mirror
As an in-sample upper bound, I took the exact **opposite side of every T15A trade**: same entry, same exit, same costs. This is hindsight, so the real mirror would do no better on new data.

| Cost case | Mirror $/trade (0.01 lot) | 15-year total | In-sample t | Trades needed for p_RC < 0.01 (full effect) | Half effect |
|---|---|---|---|---|---|
| **Decisive: C14 + swap −0.5 pip/night** | **−$0.06** | **−$58** | −0.06 | **never** (no positive effect) | never |
| C14, zero swap | +$1.29 | +$1,319 | 1.47 | 9,897 trades = **145 years** | 39,587 = 579 years |
| Spread only (no commission, no swap) | +$1.43 | +$1,463 | 1.63 | 8,048 trades = 118 years | 32,192 = 471 years |

Settings behind these figures:
- **Significance:** one-sided α = 0.01 / 98 (z = 3.71), with 80% power (K = 4.56).
- **Spread:** per-trade SD is about $23–24.
- **Overlap:** a design effect of 1.49 corrects for overlapping holds and correlated pairs (10-day block bootstrap).
- **Trade rate:** 68.4 trades per year over 8 pairs.

### What this means
1. **Swaps eat it.** The 2010–2024 "reversal" is worth about 1.4 pips a trade before swap. Holding for a typical 19 nights at the assumed −0.5 pip per night costs about 13 pips. Real swaps are unknown: some legs would earn swap and some would pay. At the decisive assumption, the in-sample effect is **zero**.
2. **It isn't even significant in-sample.** With zero swap, t = 1.47 over 15 years. The "worse than random" z = −2.1 found for T15A came mostly from both legs paying costs, not from a strong reversal.
3. **The holdout is far too short.** At most 1.99 years remain (2025-01-01 to today), which is about **136 trades**. The smallest edge that sample could detect is **$11.43 per trade**, about 9× the best in-sample effect and infinitely more than the decisive one.
4. **P0 rules it out anyway.** About **11** trades would pass the P0 limits in the holdout, against the 30 the rule requires. Most trades break the $1,000 notional cap or the $12.50 risk cap, since a typical 2×ATR stop is 156 pips.

## Gate step 3 (unconditional quantities)
| Quantity | Value |
|---|---|
| RMS of the holding-window move | 233.5 pips |
| Round-trip cost (spread 1.08 + C14 1.39 + swap SW1 13.11) | 15.58 pips (cost/RMS = 0.067, fine) |
| K (gate formula, α = 0.05/98) | 4.13 |
| N_eff 2010–2024 → MDE | 689 → 36.7 pips |
| N_eff holdout → MDE | 91 → 100.8 pips |
| Ceiling 0.15 × RMS | 35.0 pips |
| **Gate: MDE + cost ≤ ceiling** | **FAIL** on 2010–2024 (52.3 > 35.0) and **FAIL** on the holdout (116.4 > 35.0) |

Gate step 2 also fails: no forced flow or risk premium is named, so this is an indicator idea.

## Decision (pre-stated rule applied)
"If the holdout is too short to reach p < 0.01 for the mirror effect, recommend NOT spending it." It is too short by a factor of more than 70 in trades, even on the most favourable cost case. **Recommendation: do not open the holdout for T15M.** Keep it for an idea that passes the gate first.

## What would have to change for a test like this to be worth running
- **More data, but not enough exists.** About 145 years of 8-pair data would be needed at zero swap.
- **More markets.** Adding about 20 more liquid pairs would cut that to about 40 years. Those pairs are not in our data, and most fail P0's notional cap.
- **Known, favourable swaps.** If real swap history showed that the fade legs earn carry, the effect could be larger. That would then be a carry trade (M19), not a reversal, and should be gated as carry.
- **A bigger effect.** Only a named mechanism with a published effect size of at least about $11 per trade (about 110 pips) could be settled on two years of data. Nothing in the registry is near that.
