# Next three research gates (power-first, on 10-15 years of MT5 history): ALL FAIL

Date: 2026-11-24. Model: claude-opus-5-5.

**Preregistration:** `outputs/mt5/NEXT_GATES_PREREGISTRATION.md`, sha256 `9aa7ad18…`, sealed 17:02:54Z before any number.
`src/mt5_next_gates.py` refuses to run on a hash mismatch.

**Output:** `outputs/mt5/next_gates.json`.

**Computed:** only counts, RMS of window returns, uncentred cross-pair second moments and costs. **No strategy return
was computed.**

**Costs:** HistData-based spreads plus 0.3 pip slippage per side plus $7 per lot per side (1.4 pips per 0.01-lot round
trip).

| Gate | Sample | Smallest detectable net edge | Cost per trade | **Needed** | **Allowed (frozen)** | Result |
|---|---|---|---|---|---|---|
| **G1** weekend-reopen reversal (H1 re-gate; \|gap\| ≥ 10 pips, entry +60 min) | 769 large-gap pair-weekends, 385 weeks, N_eff about 500 (2015-24) | 3.35 pips (4 h) / 8.0 (20 h) | 4.4 pips | **7.7** / 12.4 pips | 5.8 pips (¼ of the mean gap of 23.3) | **FAIL** |
| **G2** Tokyo-fix USD demand (00:00-01:00 UTC, AUD and NZD) | 2,586 weekdays; AUD/NZD correlation 0.70, so 1.18 effective pairs | 0.65 / 0.56 pips | 3.0 / 3.1 pips | 3.65 / 3.66 pips | 1.62 / 1.40 pips (0.15 × RMS) | **FAIL**: cost alone exceeds the allowance |
| **G3** weekly dollar-factor reversal (4-pair basket, Friday to Friday) | 775 weeks (2010-24) | 0.139% | 0.037% | **0.176%** (per-trade Sharpe 0.152) | 0.173% (Sharpe 0.15) | **FAIL (marginal)** |

## What the failures mean
- **G1:** ten years of consistent data shrink the detectable edge from 6.7 to 3.35 pips. **Cost (4.4 pips) is now the
  binding part.** Entering an hour after the reopen still pays 2-6 pip spreads.
- **G2:** a one-hour Asian-session window moves about 10 pips (RMS). A round trip costs 3 pips at 0.01 lot with the
  $7-per-side commission, so no plausible calendar effect clears that.
- **G3:** the weekly basket is cheap to trade (0.04% per round trip), and the sample is large enough. But passing would
  need a per-trade Sharpe above 0.15 (**annualised above 1.0**), and there is no evidence for that in a 4-pair dollar
  factor. It misses the frozen bar narrowly, and **the bar is not moved**.

## The structural blocker, now quantified with 15 years of data
At 0.01 lot with $0.14 commission, a mechanism needs **either** a large per-trade edge at short horizons (cost dominates)
**or** an annual Sharpe of about 1 at weekly horizons (the detectable-edge threshold dominates). Neither is plausible for
the documented mechanisms in a four-pair USD universe.

## Highest-value missing evidence and next experiment
1. **Real round-trip cost on the target account.** Commission basis ($0.07 vs $0.14 per 0.01 lot) and realistic
   spreads. At $0.07, G1's cost falls to about 3.7 pips, and **G1 would still fail** (3.35 + 3.7 = 7.05 > 5.8).
2. **A wider universe.** The MT5 demo serves 13,226 symbols. Cross-sectional mechanisms such as carry, value and
   momentum need about 10 or more currencies. Exporting more pairs from the same server (bounded at 2024-12-31) is the
   one change that alters the power arithmetic. It needs owner approval as a new research scope.
3. **2010-2014 clock verification** (FOMC timing test) before any time-of-day use of those years.

No hypothesis qualifies, so **nothing is frozen, implemented or backtested**. S004 stays BLOCKED_DATA and S019 RESEARCH
ONLY; no rejected strategy is revisited.
