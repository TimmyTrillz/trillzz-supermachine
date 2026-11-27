# S008 pair-integrity audit

Date: 2026-11-20. Model: claude-opus-5-5.

**Scripts:**
- `src/s008_pair_integrity.py`: root cause and reconstruction; no P&L.
- `src/replay_v8.py`: risk-compliant replay.
- `src/s008_unconstrained_diag.py`: like-for-like diagnostic, added after the seal.

**Evidence:**
- `outputs/v8/S008_DROP_LOG.csv`: every dropped leg and the position that blocked it.
- `outputs/v8/s008_integrity_numbers.json`
- `outputs/v8/signals/S008R*.csv`

## Verdict
**The original S008 performance is INVALID FOR THE REGISTERED STRATEGY.** S008 is registered as a simultaneous
long-winner / short-loser currency basket. The frozen signal file mixes 40 two-leg baskets with 42 one-leg directional
bets. Every S008 figure published from batch 1 through v7 measures that mixture, not S008:
- batch 1 BASE +$61.32;
- v4 +$60.07;
- v6 +$53.08;
- v7 +$9.36.

The referee's count is reproduced exactly: 82 weekly groups = 40 complete + 42 incomplete.

## 1. Exactly why one side was lost
1. The S008 generator (`src/fxlab/strategies/s008_xs_momentum.py`, unchanged since batch 1) **always emits both legs**.
   It produced 96 weeks × 2 = 192 signals, and every raw week has two legs.
2. The batch-1 runner then applied the generic framework filter `engine.accept_non_overlapping`. The filter is
   **per symbol, not per basket**: it drops a signal if the same strategy already holds that symbol, using the test
   `sig.i <= busy_until[symbol]`.
3. S008 holds each leg for 480 bars (one market week). The previous week's time exit therefore lands on the **same
   09:45 Monday bar** as the new decision: `exit_i == sig.i`, so `<=` treats it as busy. In reality that position closes
   at the close of the bar, before the new order fills at the next open.
4. Whenever a currency stayed top-ranked or bottom-ranked two weeks running, which is common under momentum, that leg
   was dropped while the other leg was kept.

**Evidence:**
- Raw signals passed through this exact filter reproduce `outputs/signals/S008.csv` **byte for byte**
  (`frozen_file_reproduced_exactly = true`).
- 70 legs were dropped. All 70 were blocked by a TIME exit of the previous S008 position on the same symbol:
  - 62 exited on the same bar as the new decision;
  - 8 were genuinely still open, because a holiday shifted v1's bar count.
- In 69 of the 70, the blocking position was on the **same side**. The strategy wanted to keep holding it, and the
  filter turned the renewal into a one-legged week.
- 14 weeks lost both legs. 42 weeks kept only one.

This is a framework defect. The overlap rule was never part of S008's specification, and it was applied leg by leg to
a basket strategy.

## 2. Post-defect correction (a correction, not a new discovery)
Both reconstruction rules were fixed in `V8_RISK_POLICY_PREREGISTRATION.md` before any P&L was computed.

- **S008R (primary):** atomic weekly basket. A whole basket is skipped only if an earlier S008 leg is still held
  **after** the close of the decision bar.
  - Result: all 96 weekly baskets, with no week skipped and none cancelled. This matches the specification's "every
    Monday ... hold ~1 week".
  - sha256 `0a4e8285…`
- **S008R_V1CMP (sensitivity):** the same rule with v1's `<=` comparison.
  - Result: 53 baskets; alternate weeks are skipped because each exit lands on the next decision bar.
  - sha256 `e5e5797d…`

## 3. Results (reported, not used for promotion; S008 stays REJECTED)
**Like-for-like, unconstrained** (0.01 lot per leg, no account limits, engine v6; the same setting that produced the
invalid original figures). This diagnostic was added after the seal.

| Version | Weekly units | BASE net | 2023 | 2024 | STRESS net | Unit t | PF |
|---|---|---|---|---|---|---|---|
| Frozen file (INVALID: 42 one-leg) | 81 | **+$53.08** | +70.78 | −17.70 | +37.57 | 0.67 | 1.14 |
| **S008R: correct two-leg basket** | 95 (+2 open at data end) | **−$124.59** | −8.43 | −116.16 | −157.93 | −1.76 | 0.83 |
| S008R_V1CMP (sensitivity) | 53 | −$61.94 | +3.69 | −65.63 | −84.55 | −1.13 | 0.85 |

**The defect flattered S008.** Its one-legged weeks were directional bets that happened to make money in 2023. The
registered dollar-neutral spread lost money in both reconstructions and in both cost models.

**Risk-compliant** (engine v8, `RISK_COMPLIANT_REPLAY.csv`):
- S008 stops are 2.5 × daily ATR: median 166 pips, minimum 101. Only 8 of 192 legs fit the $12.50 per-trade budget
  (maximum about 113 pips at 0.01 lot), and only 1 of 96 baskets has both legs inside it.
- P0: 0 baskets (the two-leg notional is $1,224-$2,447).
- P1 and P2: 1 basket admitted, 95 rejected for cash risk; net −$1.16.

S008 as registered cannot be executed under the $12.50 per-trade risk budget, whatever the notional ceiling.

## 4. Consequences
- S008's decision is unchanged: **REJECTED**. It now also stands on corrected evidence, which is worse than before.
- The other baskets were checked for the same defect:
  - S003: 518 baskets, all complete.
  - S007: 96, all complete.
  - S011: 16, all complete.

  (`V7A_INCOMPLETE_BASKET_AMENDMENT.csv`.) S008 is the only affected strategy.
- The frozen `outputs/signals/S008.csv` and all earlier S008 results are preserved unchanged. They are now labelled
  INVALID_FOR_REGISTERED_STRATEGY in RISK_COMPLIANT_REPLAY.csv and in the trial ledger.
