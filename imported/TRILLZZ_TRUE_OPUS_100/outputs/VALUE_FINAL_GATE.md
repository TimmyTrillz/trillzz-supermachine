# Currency value feasibility gate: FINAL VERDICT

Date: 2026-11-20. Model: claude-opus-5-5.

## Verdict: **B. BLOCKED BY INSUFFICIENT POWER** (INSUFFICIENT EVIDENCE)

**Also independently: C, economically incompatible with the account.**

| Gate step | Result | Exact reason |
|---|---|---|
| 1. Primary research | Done | MSSS (accepted 2016 version) read: cross-sectional, 22 currencies, 1970-2014, 5-year RER change, about 1-year predictability, Sharpe about 0.44-0.51 unadjusted. Rogoff half-life 3-5 years via a secondary source (the scan was unreadable) |
| 2. Data / point-in-time | **Partial** | Fundamental-adjusted value is **not** point-in-time (the authors concede it). BIS REER and OECD PPP are revised vintages (OECD returned 403). The unadjusted CPI-RER signal is plausibly point-in-time, but the foreign CPI release and revision histories were **not verified** |
| 3. Power | **FAIL** | The best expected t in the available sample is **1.9** (largest of either model, any horizon) against **3.66** required (project-wide multiple testing, 80% power). Even a hypothetical 50-year history gives 2.59. Causes: 1.35 effective pairs, 3 cross-sectional spreads, 26 years, about 1-year predictability |
| 4. Account economics | **Incompatible** | The $12.50 stop is hit with 87-90% probability within 3 months. S3 swaps alone exceed $12.50 after about 8 months. A P1 4-leg book reaches −$150 with 67% probability within a year. $400 takes about 10 years before swaps and is negative after swaps |

## What this verdict means
- **Not registered:** no value experiment is registered. **No strategy, EA, optimisation or new strategy ID was
  created.**
- **No returns:** no directional return of any value signal was computed.
- **Unchanged:** S004 stays BLOCKED_DATA, S019 RESEARCH ONLY, the weekend hypothesis blocked. All earlier failures stand.

## Recommendation (as instructed if the gate fails)
**Stop low-powered macro strategy discovery** until at least one of these changes:
1. **Better data:** licence-verified point-in-time fundamentals or long intraday bid/ask history.
2. **A broader currency universe:** about 10 or more currencies, so cross-sectional mechanisms have breadth.
3. **Verified broker specifications:** commission lot basis, actual swaps and minimum lot on the Stellar Lite platform.

**Across the project:**
- About 21 primary hypotheses have now been tested or gated, with **no** cost-surviving, adequately powered edge.
- The binding constraints are structural: a four-pair USD universe, 0.01-lot fixed costs, a $12.50 per-trade stop, and
  a two-year development window. Further idea generation under the same constraints is unlikely to change that.
