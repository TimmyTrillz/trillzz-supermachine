# Currency value: primary research

Date: 2026-11-20. Model: claude-opus-5-5. No paper's performance numbers are carried into account projections.

## Sources actually read
| Source | Access | Status |
|---|---|---|
| Menkhoff, Sarno, Schmeling and Schrimpf, "Currency Value", accepted version dated 8 June 2016 (forthcoming RFS); open access at City, University of London | `external_data/literature/MSSS_2016_FXVALUE_Rev3_cepr.pdf`, sha256 `6729f47e…`. Text extracted locally with `src/tools/pdf_text_stdlib.py`; kept local | **Read**: introduction, framework, data, panel regressions, portfolio construction, robustness, implementation lags. The tables appear only in summarised form in the extracted text |
| Published version: *Review of Financial Studies* 30(2), 416-441 (2017), doi:10.1093/rfs/hhw067 | Paywalled | Not read. It may differ in detail |
| Rogoff (1996), "The Purchasing Power Parity Puzzle", *J. Economic Literature* 34, 647-668 | PDF downloaded (sha256 `3dc46399…`), but **no extractable text** (scanned) | Half-life consensus taken from a secondary source that quotes it: Cashin and McDermott, IMF Staff Papers (2003), "about three to five years". The same paper says least-squares half-lives are **biased downward** |

## What the evidence says
| Question | Answer (MSSS 2016/17 unless stated) |
|---|---|
| **Mechanism** | From a present-value identity, the real exchange rate (RER) reflects expected currency risk premia, expected real-interest differentials and the long-run expected RER. A currency that is cheap in real terms against the USD (5-year RER depreciation) earns **higher future excess returns**, interpreted as compensation for risk. A secondary channel is slow PPP reversion (Rogoff: half-life 3-5 years) |
| **Signal** | The 5-year change in the log RER, q = p_US − p* − s (CPI-based), "to avoid non-stationarity and base-year effects". Results are similar with absolute PPP levels (Internet Appendix) |
| **Unadjusted vs fundamental-adjusted** | Unadjusted: the raw 5-year RER change. Adjusted: the residual from quarterly cross-sectional regressions of the 5-year RER change on productivity (Harrod-Balassa-Samuelson), export quality (IMF), net foreign assets and output gaps. Adjusting raises the Sharpe from about **0.44-0.51** to about **0.8-0.9**, mostly through lower volatility |
| **Horizon** | Quarterly rebalancing. Local projections: unadjusted value predicts excess returns for **about one year**; adjusted for about two years |
| **Number of currencies** | **22** currencies vs USD (23 economies, advanced and emerging), 1970Q1-2014Q1, quarterly, mostly Global Financial Database data |
| **Excess returns** | Currency excess returns **including the interest differential** (forward-based). Spot change plus carry, i.e. financing-inclusive |
| **Statistics** | Panel regressions with **time fixed effects** (cross-sectional), clustered by time. Unadjusted slope 0.027 (t = 2.89); with all fundamentals 0.039 (t = 4.0) |
| **Persistence, turnover, drawdown** | Quarterly turnover about 18% (standard value). Drawdowns are plotted (Figure 3) and shrink with the fundamental adjustment; magnitudes were not extractable |
| **Point-in-time caveat** | The authors state that real-time data **do not exist** for their fundamentals. They use a two-quarter implementation lag as an approximation, which lowers returns and Sharpe |

## Does it apply to a four-pair USD universe?
**Only weakly:**
1. **The evidence is cross-sectional** (time fixed effects; long cheap / short expensive among 22 currencies). With four
   foreign currencies the cross-section has **3 independent spreads** per period instead of about 21.
2. **The four pairs share the USD leg** (monthly correlation 0.66, so about 1.35 effective pairs). A time-series version
   is mostly a bet on the dollar, which MSSS's time fixed effects deliberately remove.
3. **The sample is advanced and emerging markets 1970-2014.** Much of the dispersion comes from emerging and
   high-inflation currencies absent here.
4. **The adjusted version** (where most of the improvement lies) cannot be rebuilt point-in-time
   (VALUE_POINT_IN_TIME_AUDIT.md).

**Conclusion:** the documented premium is real in a broad cross-section. Its transfer to AUD/EUR/GBP/NZD vs USD is
untested and structurally weaker.
