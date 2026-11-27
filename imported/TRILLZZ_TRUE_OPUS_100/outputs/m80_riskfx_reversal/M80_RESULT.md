# M80 risk-currency reversal: NOT A WIN. The effect is real before costs, but too small for retail costs

Date 2026-11-27 · model claude-opus-5-5 · sealed ed9539d8 · run once on 2018-2024 · `src/m80_run.py` →
`result.json`, `trades.csv`.

| 2018-2024 (unseen) | Value |
|---|---|
| Trades | 1,788 (21.3 a month; 4 legs each) |
| Gross (before costs) | **+$822** |
| Costs (FundedNext) | about -$1,524 |
| **Net** | **-$702** |
| Twin z / Monte Carlo p | **2.31 / 0.01** (beats random directions) |
| Years positive | 1 of 7 |
| Annual Sharpe (net) | -0.75 |
| $5k Stellar Lite pass in 6 months at 1% risk | **11.7%** vs luck **23.0%** |
| Net at C14 (information) | -$1,533 |

**Rules:**
- V1 (net > 0): FAIL.
- V2 (beats twins): PASS.
- V3 (4 of 7 years): FAIL.
- V4 (2x luck): FAIL.
- So **M80 is closed.**

**What was learned:**
- The reversal is genuinely there on data it was never fitted to: risk currencies give back part of the US-equity
  day the next day.
- But it is worth about **$0.46 per 4-leg trade before costs**, against about $0.85 of costs.
- No retail cost structure available to us (FundedNext's $7/lot/side commission) makes it pay.
- A cheaper implementation (fewer legs, futures, an institutional cost) would be a **new** hypothesis, sealed
  separately. Nothing is changed here.
