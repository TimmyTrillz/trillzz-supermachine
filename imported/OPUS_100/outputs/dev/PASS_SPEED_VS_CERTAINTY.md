# What it takes to pass FundedNext Stellar Lite: speed against certainty (2026-12-15)

- **Type:** maths only. No strategy returns, no new trial, no policy change. Code: `outputs/code/pass_speed_vs_certainty.py`.
- **Optimistic:** the 4% daily limit, our own 6% stop, minimum lots and inactivity rules are not modelled.
- **Quality input:** 0.42 is CVM's Sharpe in the 2010-2024 v6 account replay, with an account swing of about 2.7% a year. That period's result is not statistically proven, and v6 was chosen after a diagnostic had been seen. The live bot runs v5, which did worse.

| Edge | Yearly account swing | Pass in 12 months | Pass eventually | Fail eventually | Typical months if it passes |
|---|---|---|---|---|---|
| None (luck) | 12% | 18% | 31% | 69% | 11 |
| CVM-like, 0.42 | 3% (about today's size) | 0% | 85% | 14% | 87 |
| CVM-like, 0.42 | 12% (about 4x bigger) | 30% | 50% | 50% | 11 |
| Sharpe 1.0 | 12% | 50% | 73% | 27% | 10 |
| Sharpe 2.0 | 12% | 82% | 94% | 6% | 7 |

- **No setting guarantees a pass.** Bigger size buys speed and pays with failures.
- **4x size is not allowed** under ACCOUNT_C: planned open risk would be about 11%, against our 2.8% limit.
- **No open-ended search.** Testing until something passes would produce a false winner by chance. About 130 ideas are already counted; each new one raises the bar.
