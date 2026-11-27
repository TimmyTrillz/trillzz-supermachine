# M100 — FX yield-curve term-spread preflight (DRAFT)

**Status:** DRAFT FOR REVIEW. No directional strategy returns were calculated. No test is sealed or authorized. This is a BOT-3 second-FX-sleeve screen, separate from BOT-2 timing work.

## Choice and prior-art check

The latest fetched `research/combined_attempt_register.csv` has 131 rows plus its 7-column header. It contains M20 (policy-rate-differential-change drift, closed), M38 (value, research-only), and EMOM; no yield-curve slope/term-spread entry appears in the register. The owner also explicitly closed carry alone, value alone, FX trend/momentum, and month-end flows. This draft is not a retest of those: it ranks long-minus-short yield-curve slope, not rate changes, spot returns, or month-end flow.

**Chosen idea:** reverse-ranked cross-sectional term-spread portfolio based on Ang & Chen, “Yield Curve Predictors of Foreign Exchange Returns.” This is more promising as a preflight than Taylor-rule fundamentals because it has a directly specified monthly, multi-currency portfolio and a reported G10 Sharpe. Taylor-rule results require point-in-time output-gap/inflation vintages that the existing pack does not contain; the widely cited Molodtsova–Papell 2009 result is an out-of-sample forecasting study, not a nine-currency executable portfolio. The Taylor candidate is not tested.

The prompt’s citation “NBER w16100” is mismatched: that working-paper number is not Ang & Chen’s FX paper. The paper is an AFA 2011 meeting paper/SSRN manuscript dated March 2010.

## Paper rule and proposed implementation

Paper sections 2 and 4.2.4 / Appendix B and Table 1 define the relevant signal as each currency’s term spread, the long yield minus the short rate, measured relative to the U.S. The paper says “currencies with low (or negative) term spreads should be purchased” and high-slope currencies sold (Section 4.2.4). It sorts currencies monthly and uses equal-weight long/short thirds (Section 4.1 and Table 4 note). Its return evidence is frictionless and net of interbank lending/borrowing, not CFD spread, commission, or broker financing.

Important deviation: the paper used one-month interbank rates (three-month government bill fallback for some) and 10-year government yields, substituting five-year yields for AUD, CAD, CHF, NZD, and SEK. The owner’s candidate suggests 10-year minus three-month. The existing free FRED/OECD data pack has neither yield-curve series. To make a practical 9-currency test, this draft proposes **10-year government yield minus 3-month interbank rate** for AUD, CAD, CHF, EUR (Euro Area 19 proxy for post-1999 DEM), GBP, JPY, NZD, NOK, and SEK, all in USD-relative cross-sectional ranks. This is a transparent adaptation, not the paper’s exact input. Reviewer approval is required before freezing it. If exact-paper fidelity is required, this implementation must be rejected or data sourced for the paper’s original short and long maturities.

Frozen mechanics proposed for review only:

1. At each month-end, compute `slope_i = 10y_yield_i - 3m_interbank_i`; subtracting the corresponding U.S. slope is optional because the common U.S. term cancels in cross-sectional ranks.
2. Rank the 9 currencies by slope; long the 3 lowest-slope currencies and short the 3 highest-slope currencies, equal USD notional per leg. This reverses the raw sign reported in the paper.
3. Rebalance once monthly using completed month-end rates, enter on the first executable quote on the next trading day, and exit/rebalance after one month. No signal-side discretion, leverage scaling, volatility weighting, added filters, or stop is in the paper.
4. Use six 0.01-lot legs only if each pair fits the risk cap and basket limits; otherwise skip the entire basket for that month. No forced fills.

## Requested no-return preflight

| Item | Preflight result |
|---|---|
| Universe | AUD, CAD, CHF, EUR, GBP, JPY, NZD, NOK, SEK vs USD (9 currencies). EUR substitutes for DEM after the euro’s introduction. |
| Expected fills | Six currency legs per monthly rebalance, i.e. **6 entries/month** and up to 6 exits/month; 3 long + 3 short. That is up to 6 completed one-month leg holds/month (each hold incurs one round-trip cost). This is the rule’s mechanical cadence, not a count of observed fills. |
| Stressed transaction costs | Existing policy’s USD-quote stress proxy: about 4.8 pips/round trip at 0.01 lot; at $0.10/pip that is **about $0.48 per leg**. Six leg round trips = **about $2.88 per month** before financing, pair-specific conversion, slippage-tail variation, or any spread gap beyond the proxy. Costs are not fully certifiable for all 9 pairs under the current broker-spec table. |
| Financing | Monthly FX holdings cross rollovers. FundedNext swap history is unavailable; current demo swaps cover only AUD, EUR, GBP, NZD, not all 9 currencies. Complete all-in monthly cost is **blocked** pending a reviewer-approved stressed financing table for every pair and direction. |
| Stop fit at 0.01 lot | The paper has **no stop**, so no strategy stop can truthfully be called risk-fitted. As an envelope only, a $25 total stop-risk budget minus $0.48 stressed round-trip cost permits roughly **245 pips** of stop distance for a USD-quote 0.01-lot position at $0.10/pip. USDJPY and inverse-quote conversion must use event-level FX. A stop or no-stop account-risk treatment must be decided before any return test; do not silently invent one. |
| Aggregate risk | If all six 0.01 lots are treated as equal balanced long/short currency legs, the owner-approved balanced-basket ceiling is $300 total open risk; six legs at $25 each = $150. This is conditional on the risk implementation recognizing this as a balanced basket. Gross notional at 0.01 lot/leg is approximately $6,000, within $10,000. Actual MT5 contract size, conversion, margin and lot-step remain unverified. |
| Paper Sharpe / power | G10 paper term-slope portfolio annualized Sharpe is **−0.667 raw**, so reverse the portfolio for +0.667. For 156 monthly observations (2010–2022), simple iid one-sided 5% normal power approximation is **about 78%** at the paper Sharpe and **about 33%** at half. This is only a theoretical ceiling: paper is 1975–2009, the 9-name adaptation differs, cost/financing and serial dependence are not deducted, and it is not measured power on unseen returns. |
| Expected relation to EMOM/CVM | Against CVM, expect positive/significant overlap risk because the reverse term-slope sleeve is related to yield/carry; the paper reports absolute correlation **0.728** between term portfolio and carry portfolio. This is not acceptably “diversified” by assumption. Against EMOM, mechanism is different (yield-curve risk premium vs lagged macroeconomic momentum), so lower correlation is plausible, but no correlation value is claimed without returns. BOT-3’s <0.3 sleeve-correlation gate is unproven. |
| Data years already used | Existing EMOM FX daily midpoint data cover 2000-01-03 through 2024-12-31; macro pack covers 2000–2024. Those FX observations have therefore been used elsewhere and **cannot be called pristine unseen data**. Yield-curve series are absent from the pack and no rate observations have been scored in this workstream. A 2010–2022 study would be fresh only for the yield-curve mechanism, not for the FX price input; use a genuinely untouched holdout period selected before any result, or explicitly label as reused-data development. No 2025+ observations are permitted. |
| Executable FX quotes | Pack contains FRED H.10 noon mid-rates only, not bid/ask. Cost estimates above are policy stress proxies, not execution replay. There is no bid/ask coverage proof for the nine instruments in this pack. |

### Paper effect and cost scale (not a return test)

Table 4 reports the G10 term portfolio’s raw Sharpe as −0.667 and its monthly standard deviation as 1.137%; reversing the portfolio gives +0.667. The paper assumed costless execution and interbank funding. Its return denominator is not directly comparable to six 0.01-lot CFD legs, so no converted dollar expectancy is asserted. The approximately $2.88/month spread/commission proxy excludes financing; costs are material enough that this preflight cannot pass without a properly reconstructed portfolio and full cost model.

## Data requests for the reviewer

No rate series are present in `C:\Users\joshp\trillzz-shared\data\emom`. Please download monthly FRED/OECD series for Jan 2000–Dec 2024 (exclude 2025+ rows from research extracts), with vintage/download date and SHA-256 recorded:

- 10-year government yield: `IRLTLT01AUM156N` (AUD), `IRLTLT01CAM156N` (CAD), `IRLTLT01CHM156N` (CHF), `IRLTLT01EZM156N` (Euro Area 19), `IRLTLT01GBM156N` (GBP), `IRLTLT01JPM156N` (JPY), `IRLTLT01NZM156N` (NZD), `IRLTLT01NOM156N` (NOK), `IRLTLT01SEM156N` (SEK), and U.S. benchmark `IRLTLT01USM156N`.
- Three-month interbank rate: `IR3TIB01AUM156N`, `IR3TIB01CAM156N`, `IR3TIB01CHM156N`, `IR3TIB01EZM156N`, `IR3TIB01GBM156N`, `IR3TIB01JPM156N`, `IR3TIB01NZM156N`, `IR3TIB01NOM156N`, `IR3TIB01SEM156N`, and U.S. benchmark `IR3TIB01USM156N`.

FRED confirms the Australia long-rate ID and Australia/Norway interbank IDs; remaining IDs follow the same OECD/FRED nomenclature but need validation on download. FRED observations are revised monthly series, not point-in-time vintages. Any post hoc revisions and publication lags must be handled and disclosed; no rates should be downloaded or scored until reviewer approval.

## Candidate gate decision

**DRAFT — NOT PASSED.** There is enough published rationale to justify a reviewer preflight, but not enough evidence to claim an edge clears costs: financing for 9 pairs is missing, the paper’s frictionless G10 term spread has high carry overlap, the current nine-currency proxy is an adaptation, the paper does not define stop protection, and the 2010–2022 power estimate is an optimistic calculation from a pre-2010 paper Sharpe. Do not run the directional test until the reviewer approves the exact signal/data mapping, all-direction financing costs, stop/risk policy, and an untouched holdout. No returns were scored here.

### Proposed preregistration decision lines (review required)

- **Hypothesis:** after reversing the sign, month-end low-slope currencies outperform high-slope currencies over the next monthly holding period across the specified nine-name universe, net of stressed bid/ask, C14 commission, slippage, and long/short financing.
- **Pass line:** on a reviewer-approved, untouched executable bid/ask holdout, net mean portfolio return > 0 after all costs; one-sided block-bootstrap confidence interval excludes zero; each leg is feasible at the actual 0.01-lot grid under $25 risk including stop costs; balanced-basket open risk ≤ $300, daily loss ≤ $200, equity ≥ $9,400 on the $10k basis; and return correlation with each existing sleeve < 0.30 on the predeclared common sample.
- **Fail line:** any cost-adjusted mean ≤ 0, bootstrap interval includes zero, sizing/stop/risk gate fails, correlation ≥ 0.30, or data cannot establish point-in-time availability and complete bid/ask coverage. A failed test is logged and not tuned on its holdout.
- **Holdout status:** **not available or sealed yet**. The supplied FX series is already-used midpoint data, 2010–2022 was specifically requested for a theoretical power calculation and is not executable bid/ask, and no 2025+ data are authorized. Reviewer must nominate an untouched permitted period/data source or this remains an idea screen only. This is deliberately not a sealed preregistration.

## Sources

- Ang, A. & Chen, J. S., *Yield Curve Predictors of Foreign Exchange Returns*, especially §§2, 4.1, 4.2.4, Appendix B, Table 1 and Tables 4–5: https://www.ckgsb.com/Userfiles/doc/Chen_Predict_FX.pdf
- Official FRED series references: `IRLTLT01AUM156N` https://fred.stlouisfed.org/series/IRLTLT01AUM156N; `IR3TIB01AUM156N` https://fred.stlouisfed.org/series/IR3TIB01AUM156N; `IR3TIB01NOM156N` https://fred.stlouisfed.org/series/IR3TIB01NOM156N; Euro-area long yield `IRLTLT01EZM156N` https://fred.stlouisfed.org/series/IRLTLT01EZM156N.
- NBER Working Paper 16100 is V. Kerry Smith, *How Can Policy Encourage Economically Sensible Climate Adaptation?*, not the FX yield-curve paper: https://www.nber.org/papers/w16100.
- Molodtsova & Papell (2009), *Out-of-sample exchange rate predictability with Taylor rule fundamentals*: https://doi.org/10.1016/j.jinteco.2008.11.001.
- Owner limits: `risk/RISK_POLICY.md`; costs: `.claude/skills/trillzz-costs/SKILL.md`; data availability: `C:\Users\joshp\trillzz-shared\data\emom\README.md` and `MANIFEST.csv`.
