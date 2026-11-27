# DRAFT preregistration — Taylor-rule fundamentals FX forecast

**Status:** Draft only. Not sealed; no outcome data inspected.  
**Date:** 2026-11-27  
**Lane:** BOT-3 FX fundamentals (Chat 1 supporting BOT-3).  
**Mechanism:** A central bank reacting systematically to inflation and real activity creates relative monetary-policy expectations; the Taylor-rule fundamentals regression uses those macro inputs and smoothed interest rates to forecast the next month’s currency change. This differs from M20’s direct rate-differential drift.  
**Primary source:** Molodtsova & Papell (2009), “Out-of-sample exchange rate predictability with Taylor rule fundamentals,” §§2.1 and 4.2.

## Proposed rule pending reviewer decisions

Use the authors’ strongest overall one-month specification: symmetric (no real-exchange-rate term), heterogeneous country coefficients, lagged-rate smoothing, and a constant. Forecast one-month log FX changes with the Equation (8) fundamental vector: US and foreign inflation, US and foreign output gaps, US and foreign lagged short rates, and a constant. Estimate coefficients with a rolling 120-month OLS window; enter at the first executable quote after the next month boundary in the forecast direction and close after one month. Use the 9 shared-pack currencies vs USD, provided the reviewer approves the quote orientation and available-vintage macro mapping.

The 120-month window is based on the paper’s reported initial estimation length, but its transfer to a modern tradable strategy is a proposed adaptation requiring reviewer approval. The paper does not specify account stops, portfolio selection, or FundedNext sizing. Those are unresolved and must be frozen before sealing. Do not invent a stop or a top/bottom-3 portfolio after seeing outcomes.

## Data / costs / risk

- Development block proposed: 2010-01 through 2022-12 only. It is already used/shared for EMOM and is not unseen.
- No 2025+ rows. 2023–2024 are not to be used for a pass claim because the data pack is already built/shared; any subsequent holdout requires owner approval.
- Macro pack: CPI, IP and FX mid data exist but are revised; short-rate inputs must be added. No point-in-time release vintages are currently available in this worktree.
- Candidate cost reference at 0.01 EURUSD: $0.31 base / $0.48 stress round trip, plus roughly $0.21 long / $0.30 short financing for a 30-day hold based on the project demo snapshot. Other currencies require their own spread, commission conversion and swap assumptions before a portfolio test.
- Risk policy: monthly FX $10,000 basis; $50 per position; $200 daily; $9,400 floor; $20,000 gross notional; $2,500 margin. Balanced long/short exception allows $300 aggregate risk only when equal numbers of long and short positions are rebalanced together.

## Pass/fail items to freeze before a counted test

1. Reviewer approves one output-gap measure, vintage/release-lag treatment, rate series, FX orientation and rolling estimation details.
2. Freeze a portfolio mapping that fits risk. Nine simultaneous $50 positions do not fit the $300 balanced basket limit; selecting six as three long and three short is a new rule, not the authors’ paper.
3. Freeze a natural stop or other bounded-loss mechanism; otherwise stop-fit and per-trade risk cannot be verified.
4. Require positive net expectancy after all costs, a predeclared uncertainty test, robustness to removal of largest five winners, comparison with a matched buy/hold basket, all policy limits respected, and incremental value vs EMOM with return correlation below 0.30.
5. Power: the paper gives CW/MSPE predictive-accuracy evidence, not a portfolio Sharpe. Do not call the paper’s reported test statistic a Sharpe. A replacement numeric edge/power threshold must be approved before running returns.
6. Any fresh confirmation period is currently unavailable without explicit owner authorization for 2025+ data.

**Deliberately not computed:** directional returns, trade returns, Sharpe, correlation, drawdown, pass odds, or any EA behavior.

**Seal condition:** resolve items 1–6, then obtain reviewer and owner approval. Only then create the immutable SHA-256 seal. Thresholds are not changed after numbers are seen.
