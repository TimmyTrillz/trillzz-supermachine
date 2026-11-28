# M101 overlap screen — FX volatility-risk-premium spot strategy

**Date:** 2026-11-28. **Stage:** overlap screen only; no project return data scored.  
**Mechanism:** Cross-sectional FX volatility risk premium (VRP): option-market hedging/insurance demand makes some currencies’ volatility protection relatively expensive; with constrained arbitrage capital, that insurance-cost gap predicts spot appreciation/depreciation in the following month. The published strategy uses the option signal to trade spot currencies; it does not trade options.

## Published trading evidence

Della Corte, Ramadorai & Sarno (2013), “Volatility Risk Premia and Exchange Rate Predictability,” form monthly long-short portfolios, buying currencies in the highest one-year VRP quintile (cheap insurance) and shorting the lowest VRP quintile (expensive insurance). In its developed-country sample the published annualized Sharpe is 0.48; the developed-plus-emerging sample Sharpe is 0.29. Its strategy is based on data from January 1996 to August 2011. This is reported trading performance, not only a forecast test. [Author working paper](https://www.eief.it/files/2013/06/pasquale-della-corte.pdf)

## Overlap estimate before coordination

| Existing sleeve | Evidence / estimate | Stage-1 view |
|---|---|---|
| Carry | Paper reports VRP correlations of −0.18 (developed) and −0.21 (full sample). | Below 0.30; distinct in the source sample. |
| EMOM activity and inflation trends | No direct published correlation located. VRP is a cross-sectional options-insurance-price signal; EMOM ranks macro releases/trends (IP, retail, unemployment, CPI, PPI). Both can load on broad risk regimes, but the source reports VRP spot predictability not explained by carry/momentum. | Likely below 0.30, with material uncertainty; requires paired return series if the idea survives the preflight. |
| CVM (carry + value + momentum) | Paper reports VRP vs momentum +0.09/+0.10 and carry −0.18/−0.21. It does not report correlation with the value leg. These observed components make a composite correlation above 0.30 less likely, but value overlap remains unknown. | Likely below 0.30, not established; do not treat as a PASS. |

The paper’s Table 3 is the basis for the carry and momentum values. The Table 3 sample covers the paper’s original monthly strategy period, so it is evidence about the mechanism, not a correlation estimate against our current BOT-3 implementations. The paper also notes that the result is related to funding liquidity and risk aversion; this is why the EMOM estimate is uncertain rather than assumed zero. [Paper, results §§4.1–4.2](https://www.eief.it/files/2013/06/pasquale-della-corte.pdf)

## Gate decision

**OVERLAP SCREEN: provisional pass to coordinate, not a research pass.** No existing sleeve is likely to correlate at or above 0.30 on the evidence located. The direct EMOM/CVM pairwise correlations are not published and remain unverified. The same FX pairs and shared market shocks do not by themselves imply a high sleeve correlation.

This candidate is now written as SCREENING in Chat 1’s shared additions ledger so Chat 2 can select a different mechanism. The next step is the required no-return preflight. Known risk: the original paper’s implied-volatility data are proprietary; FRED has the spot series but not the option surface. No paid data will be obtained.
