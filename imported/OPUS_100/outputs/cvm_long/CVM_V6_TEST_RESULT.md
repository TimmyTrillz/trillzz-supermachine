# CVM under ACCOUNT_C v6 vs v5: account replay + FundedNext scorecard (2026-11-27)

- **Type:** DESCRIPTIVE ONLY. This is not a new trial and changes no verdict. The live demo EA stays on **v5**.
- **Code:** `outputs/code/cvm_v6_test.py`. **Data:** `cvm_long/cvm_v6_test.json`.
- **Policy code:** `risk_policy.py` v6 has 8/8 checks passing; seal `313f5d6c`.
- **Disclosure:** v6 was chosen *after* a 3% danger-total diagnostic had been seen, so this run is **not an independent test** of v6.

## Setup
- **Signals:** the sealed CVM signals.
- **Account:** one continuous $5k account in the challenge reading (realised losses not counted).
- **Scorecard:** a rolling start every month, with phase 1 +8%, then phase 2 +4%, and the firm's 8% max loss.

## Results
| Policy | Period | $/year | %/year | Worst drawdown | Pass | Fail | Never finished | Pass ≤ 2 months | Median time to pass |
|---|---|---|---|---|---|---|---|---|---|
| v5 | 1976–2009 | $85 | 1.70% | $465 | 65% | 4% | 30% | **0%** | 70 months |
| **v6** | 1976–2009 | **$108** | **2.16%** | $600 | **77%** | 7% | 17% | **0%** | **60 months** |
| v5 | 2010–2024 | $15 | 0.29% | $367 | 0% | 0% | 100% | **0%** | never |
| **v6** | 2010–2024 | **$61** | **1.22%** | $244 | **25%** | 0% | 75% | **0%** | **140 months** |

## What it means
- **v6 helps CVM about 4× in recent years** ($15 → $61 a year). The reason is the larger danger total: three 0.8% positions plus their floating losses now fit, so fewer trades are refused.
- **The position cap of 6 made no difference to CVM.** CVM never held more than 3 positions. The cap only matters for future bots that trade more markets.
- **It is still far from the goal.**
  - **Pass within 2 months:** 0% in both periods.
  - **Median time to pass:** 5 years (1976–2009) and about 12 years (2010–2024).
  - **Payout after passing:** about $60–110 a year on $5k.
- **Conclusion:** no risk setting turns CVM into a fast-pass bot, because its edge is too small. Reaching the goal needs **a new, stronger, validated strategy.** That is the development step.
