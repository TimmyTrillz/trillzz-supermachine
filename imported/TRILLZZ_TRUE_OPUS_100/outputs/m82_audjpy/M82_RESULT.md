# M82 (one-trade AUDJPY version of M80): step 1 FAILED, so 2025+ was NOT opened. Closed.

2026-12-15 · claude-opus-5-5 · plan sealed 59b73697 · `src/m82_step1.py` → `step1_result.json`,
`step1_trades.csv`.

**2018-2024 (seen data, information only):** 1,788 trades (21.3 a month).
- Gross **+$75**; costs $428; **net -$353**.
- Twin z 0.37 (Monte Carlo p 0.36).
- 2 of 7 years positive.
- At a 0.35-pip spread: still -$287.

**Gate:** net > 0 FAIL, twin FAIL, 4 of 7 years FAIL. Step 2 was not run, and **no 2025+ data was opened or
exported.**

**Why:** the AUD and yen part of M80 carried almost none of its before-cost edge (+$75 of M80's +$822). The reversal
was mostly in the NZD and CHF legs. Choosing those legs now would be fitting to seen data, so nothing more is done.
M80/M82 is closed.

## CORRECTION (self-audit, 2026-12-15)
The "Why" line above is wrong. Per-leg recomputation of M80 on 2018-2024, gross / cost:

| Leg | Gross | Cost |
|---|---|---|
| AUDUSD | -$157 | $384 |
| NZDUSD | +$2 | $384 |
| USDJPY | +$326 | $362 |
| **USDCHF** | **+$651** | **$394, so net about +$258** |

The reversal sits mostly in the **CHF** leg (and partly the JPY leg), not NZD. This is post-hoc information on seen
data, so nothing here counts as evidence.
