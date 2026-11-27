# M101 — Currency volatility-risk-premium preflight

**Decision: KILLED — required free option data are unavailable.** No directional returns were calculated. The overlap gate was completed first and passed provisionally; the full preflight below then found the data blocker. This is not an MQL/EA candidate.

## 1. Overlap screen (done before the rest of the preflight)

**Mechanism:** cross-sectional FX volatility risk premium (VRP): expected one-year realized volatility proxied by trailing realized volatility minus the option-implied one-year volatility-swap rate. The signal ranks the market price of FX volatility insurance; it does not rank interest rates, macro growth/inflation trends, exchange-rate valuation, or past spot returns.

**Published source:** Della Corte, Ramadorai & Sarno, *Volatility Risk Premia and Exchange Rate Predictability* (2013 working paper; later JFQA publication). Section 1 says the VRP returns are “uncorrelated with the returns from carry trade and momentum strategies.” Section 3/Table 3 reports sample correlations. Their defined VRP is the trailing realized volatility less the risk-neutral expected future realized volatility from FX options (Section 2, Eq. 5 and Section 3); paper portfolio results are monthly.

| Existing BOT-3 sleeve | Before full preflight: expected relation | Evidence / judgment | Overlap screen |
|---|---:|---|---|
| Carry | −0.18 to −0.21 | Paper Table 3 reports −0.18 in developed currencies and −0.21 in developed + emerging currencies. | Pass (<0.3) |
| EMOM (activity and inflation trends) | Estimated −0.10 to +0.20 | No EMOM comparison is published. This VRP is option-implied insurance pricing / limits-to-arbitrage information, while EMOM ranks lagged IP, retail, unemployment, CPI and PPI trends. Estimate is an economic prior, not a measurement. | Provisional pass (<0.3); not verified |
| CVM (carry + value + momentum) | Estimated −0.10 to +0.25 | Paper reports −0.18 to −0.21 vs carry and +0.09 to +0.10 vs currency momentum. It does not compare with value or the exact CVM blend. The option-risk-premium mechanism is distinct, but the value-leg contribution is unmeasured. | Provisional pass (<0.3); uncertain |

The screen proceeds because no sleeve is **likely** to exceed 0.3 from the published relationships and mechanism argument. Only the carry and momentum comparisons have measured paper correlations; EMOM and total-CVM estimates are unverified and must be measured on common development data before combination. This does not certify BOT-3 diversification.

## 2. Full preflight after the overlap screen

### Exact published rule and adaptation to the required nine currencies

Paper Sections 2–3, Eq. (5), and the VRP portfolio description in Section 3/Table 4 define `VRP_i,t = RV_i,t−1y − SW_i,t,1y`: trailing one-year annualized realized volatility less a synthetic one-year model-free volatility-swap rate from the option-implied volatility surface. The paper says it sorts at period end and “allocate[s] 20%” to the highest and lowest VRP portfolios (Section 3); Table 4 describes a long top-VRP / short bottom-VRP portfolio with equal weights. Formation uses only information available at t−1; portfolios rebalance monthly.

Paper universe of 10 developed currencies is AUD, CAD, DKK, EUR, JPY, NZD, NOK, SEK, CHF, GBP, all against USD. Required universe here is AUD, CAD, CHF, EUR, GBP, JPY, NZD, NOK, SEK vs USD (9); Denmark is omitted. With 9 names, 20% rounds to **2 currencies per tail**: long the two highest VRPs (cheapest implied insurance relative to trailing realized vol), short the two lowest VRPs (most expensive insurance), equal notional per leg. This 2+2 adaptation and omission of DKK are explicitly new implementation details, not paper results.

### Frequency, costs, stop, power

| Preflight item | Result |
|---|---|
| Trades per month | Monthly signal/rebalance. Four concurrent legs (2 long + 2 short): at most 4 new entries and 4 exits in a monthly cycle, or 4 one-month leg holds/round trips. Rank stability can reduce actual turnover; paper calls turnover low but the four-name rule does not guarantee four changed constituents every month. No forced trades. |
| Cost per monthly hold | Existing FX stress proxy ≈4.8 pips per round trip, or about **$0.48 at 0.01 lot** for USD-quoted pairs. Four one-month leg holds ≈**$1.92 per monthly cycle** transaction cost. This is only a spot CFD spread/slippage/C14 estimate. Monthly swaps are additional and cannot be completely specified for all 9 long/short directions from current local broker data; therefore total cost/hold is unresolved. |
| Proposed stop fit | The paper has no stop. A separate safety wrapper could use a **2.0% adverse spot move from entry** and liquidate on executable quotes. On approximately $1,000 notional per 0.01 lot, 2.0% is about $20 plus the $0.48 stress transaction cost, below the owner’s $50/position cap. USDJPY/inverse quote pip values require event-time conversion; gaps can exceed the stop. This is only a proposed risk overlay, not paper-tested. Adding it means the paper Sharpe does not transfer unchanged. |
| Paper Sharpe and 2010–2022 power | Developed-currency VRP portfolio Sharpe **0.48 annualized** (Table 2/3); half-Sharpe case **0.24**. At 156 monthly observations and a one-sided 5% normal/iid approximation, theoretical power is **about 53%** at 0.48 and **about 22%** at 0.24. This is a rough design calculation only; it ignores serial dependence, using a 9-name universe instead of the paper’s 10, stop changes, all costs and sample differences. |

### Data needed and exact free-data IDs

The paper’s core option surface came from **proprietary J.P. Morgan OTC FX options**, daily Jan 1996–Aug 2011, with one-year tenor and five quotes: 10Δ/25Δ risk reversals, 10Δ/25Δ butterflies, and ATM delta-neutral straddle. The authors say these quotes are proprietary (Section 3 and Table 4 notes). There are **no corresponding free FRED series IDs** in the existing 59-series FRED/OECD pack, and a search of FRED sources did not identify a historical nine-pair one-year implied-volatility surface. The cited paper used spot and forward data from Datastream as well. Under the free-data rule, this strategy cannot be reconstructed faithfully; using a single ATM implied-volatility series or a realized-volatility substitute would be a different strategy and would not be preregistered as this paper’s VRP.

For completeness, the existing FRED daily spot inputs used to calculate trailing realized volatility are:

| Currency | FRED spot series |
|---|---|
| AUD | `DEXUSAL` |
| CAD | `DEXCAUS` |
| CHF | `DEXSZUS` |
| EUR | `DEXUSEU` |
| GBP | `DEXUSUK` |
| JPY | `DEXJPUS` |
| NZD | `DEXUSNZ` |
| NOK | `DEXNOUS` |
| SEK | `DEXSDUS` |

These series are already present in the local EMOM pack (2000-01-03 to 2024-12-31), are noon mid-rates, and are adequate for a descriptive realized-volatility input only; no additional spot download is needed. No 2025+ data were accessed. The necessary implied-volatility options data have no free FRED IDs to give the reviewer.

### Data-use note

The target 2010–2022 window is outside most of the paper’s 1996–2011 sample, except for 2010–2011. Per owner clarification, using the same FX prices for a different signal does not alone make this mechanism trained; the decisive missing input is the option surface. The existing FRED spot data are reused for EMOM/CVM but that is acceptable for a genuinely different mechanism under the owner’s instruction. No strategy returns were computed in this screen.

## Verdict

**KILLED: required free option-implied volatility data are unavailable.** The overlap gate was promising (published carry/momentum correlations are below 0.3), but the strategy’s defining VRP input requires proprietary historical option quotes. FRED spot rates alone cannot form the signal. No proxy or variant is introduced, no returns are tested, and no claim is made about after-cost profitability.

## Sources

- Della Corte, P., Ramadorai, T. & Sarno, L., *Volatility Risk Premia and Exchange Rate Predictability*, Sections 2–3, 4.1–4.2, Eqs. (5), Table 3 and Table 4: https://www.eief.it/files/2013/06/pasquale-della-corte.pdf
- FundedNext costs: `.claude/skills/trillzz-costs/SKILL.md` (C14 and stressed spread/slippage); owner FX limits: `risk/RISK_POLICY.md` and `risk/risk_policy.json`.
- Free spot pack: `C:\Users\joshp\trillzz-shared\data\emom\README.md` and `MANIFEST.csv`.
