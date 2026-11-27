---
name: trillzz-challenge-math
description: Prop-firm challenge math for TRILLZZ - turns any strategy's edge (win rate + reward:risk, or Sharpe), trade frequency and risk per trade into the odds of passing a FundedNext-style 2-phase challenge within N months, the luck baseline (zero-edge pass rate), and the edge a strategy NEEDS to pass in time. Use before gating or building any strategy meant for a funded account, whenever the owner talks about passing a challenge, "$X a week", "how many months", risk per trade, or compares strategies by how fast they could get funded.
---

# TRILLZZ challenge math: is this strategy fast enough to get funded?

The owner's goal is to **pass a funded challenge within about 1-6 months**, then earn from the funded account. A real
but slow edge (CVM: about 0.3-1% a year) cannot do that. Run this math **first**, so research only chases strategies that
could reach the target in time.

## Tool
```
python -I ~/.claude/skills/trillzz-challenge-math/scripts/challenge_math.py --winrate 0.40 --rr 2 --risk 1 --tpm 20 --months 6
python -I ~/.claude/skills/trillzz-challenge-math/scripts/challenge_math.py --sharpe 1.0 --risk 1 --tpm 20
python -I ~/.claude/skills/trillzz-challenge-math/scripts/challenge_math.py --solve winrate --rr 2 --risk 1 --tpm 20 --months 6
python -I ~/.claude/skills/trillzz-challenge-math/scripts/challenge_math.py --table --risk 1          # ~75 s
```
- **Rule defaults:** phase 1 +8%, phase 2 +4%, daily loss 4% (from day start), max loss 8% static. This is FundedNext
  as read by OPUS 1 on 2026-11-27; check the current rules before quoting them.
- **Facts from the same reading:** bots are only allowed under $50k with the EA add-on, so **$25k is the largest
  bot account**. Funded risk is 3%.
- **Assumptions:** closed-trade equity only, independent trades, costs already inside the inputs.
- **Noise:** about +/-0.1 Sharpe on `--solve`. Increase `--sims` for final numbers.

## Facts it produced (2026-11-27, 1% risk per trade, 2-phase, 6 months)
- **Luck baseline:** a ZERO-edge strategy (Sharpe 0, 20 trades/month) passes both phases **22%** of the time and fails
  51%. This is why YouTube "proof" is weak: about 1 in 5 coin-flippers passes.
  - **Always report a strategy's pass odds next to this baseline.** The edge is the difference, not the pass.
- **Edge needed for a >= 50% chance to pass both phases:**

| Trades/month | within 3 months | within 6 months | within 12 months |
|---|---|---|---|
| 5 | Sharpe 7.1 | 3.2 | 1.4 |
| 10 | 4.6 | 2.0 | 0.85 |
| 20 | 2.9 | **1.2** | 0.65 |
| 40 | 1.8 | 1.0 | 0.95 (daily-limit failures grow) |
| 80 | 2.1 | 2.1 | 2.1 (at 1% risk, 4 trades/day hits the daily limit; lower the risk) |

- **Example:** a 40% win rate at 1:2 reward:risk, 20 trades/month, gives a **71%** pass in 6 months. That is a real
  edge (Sharpe about 2.4) and very hard to find.
- **What this means for research:**
  - you need roughly **Sharpe >= 1 with 20-40 independent trades a month**;
  - monthly strategies (CVM) and rare events cannot pass in 6 months even if real;
  - very high frequency dies on costs (trillzz-costs) and on the daily limit.
  - **The target zone is 1-3 day holds across many markets.**

## How to use it in a decision
1. **Before the gate:** estimate frequency and the plausible edge. If even an optimistic edge gives < 2x the luck
   baseline within 6 months, say so and deprioritise. The idea may still be worth having as a long-run diversifier.
2. **After a backtest:**
   - convert the after-cost results to per-trade Sharpe x sqrt(trades/yr);
   - run `--sharpe` and report pass odds vs baseline, median months and fail odds;
   - use the **validation** period's Sharpe, never the training one.
3. **Risk per trade is set in `risk/RISK_POLICY.md`** (`OWNER_2026_11_27`: $25 per trade, $50 aggregate on $5k). P0, Sleeve C, FN25 and ACCOUNT_C v1–v6 are historical labels only.
   - Show the trade-off: more risk raises the luck baseline AND the fail rate.
   - Never present higher risk as "more edge".
4. **Never call a pass likely** unless the edge comes from unseen-data evidence (CLAUDE.md rule 8).

## Cross-check with OPUS 1 (REALISTIC_TIMELINE.md, 2026-11-27)
- At realistic net edges of 0.08-0.10 SD per trade with about 20 trades/month, the best recipe is **0.4% risk + 1R
  take-profit**. That gives about 72-83% pass **within 24 months** and a 9-14% fail rate; a typical pass takes
  12-24 months.
- Half risk beats full risk at realistic edges. FundedNext Stellar Lite has no time limit.
- **Be honest with the owner:** a 1-6 month pass needs an edge stronger than anything found so far.
