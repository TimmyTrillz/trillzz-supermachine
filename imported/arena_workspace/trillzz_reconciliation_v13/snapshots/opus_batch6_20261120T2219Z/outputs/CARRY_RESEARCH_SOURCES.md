# Carry research sources (batch 5)

Date: 2026-11-20. Model: claude-opus-5-5.

**Retrieval:** pages were read by web-fetch helpers. Three NBER working-paper PDFs were decoded locally by a stdlib text
extractor in the session scratchpad; the decoded text was treated as data. Quotes are kept short.

## Original research read
| # | Citation | What was read | Method facts used |
|---|---|---|---|
| R055 | Burnside, Eichenbaum, Kleshchelski & Rebelo, "Do Peso Problems Explain the Returns to the Carry Trade?", NBER w14054 (2008, rev. 2010); RFS 24(3):853-891, 2011 | **Working-paper text** (https://www.nber.org/papers/w14054 and the revision PDF) | Defines the **equally weighted carry trade**, which S019 copies. Non-overlapping monthly observations. Spot and one-month forward rates, Jan 1976-Jul 2009. Covered interest parity deviations "small and rare". Bid-ask costs: the GBP-home Sharpe falls from 0.748 to 0.507. The abstract says payoffs are "uncorrelated with traditional risk factors" |
| R056 | Lustig, Roussanov & Verdelhan, "Common Risk Factors in Currency Markets", NBER w14082; RFS 24(11):3731-3777, 2011 | Working-paper text | Currencies sorted on forward discounts; "forward discounts equal the interest rate difference" under covered parity. HML_FX 4.8%/yr log excess return, Sharpe 0.54, net of bid-ask, 11/1983-03/2008, 37 currencies |
| R057 | Lustig, Roussanov & Verdelhan, "Countercyclical Currency Risk Premia", NBER w16427; JFE 111(3):527-553, 2014 | Working-paper text | **Dollar carry**: long all foreign currencies when the average foreign rate is above the US rate, otherwise long USD. Sharpe "in excess of 0.50". Of $1,467 terminal wealth from $100, $860 came from the interest component and $607 from predictable dollar moves. Bid-ask included |
| R052 | Brunnermeier, Nagel & Pedersen, "Carry Trades and Currency Crashes", NBER w14473 (2008) | Abstract | Negative skewness; crashes tied to funding liquidity |
| R051 | Lustig & Verdelhan (2007), AER 97(1) | Abstract | High-rate portfolios earn positive excess returns |
| - | Menkhoff, Sarno, Schmeling & Schrimpf (2012, JF); Fama (1984, JME); Burnside, Eichenbaum & Rebelo "Gains of Diversification" | **Not read** (no verified official URL; the NBER number tried belongs to a different paper) | Not used |

## How the literature maps to components A-E
- **A, spot:** directly measurable (H.10 fixings, M15 closes).
- **B, gross differential:** our policy-rate gap. The literature uses **forward discounts or interbank rates**, not
  policy rates.
- **C, forward carry:** in the literature it equals B under covered interest parity. We have **no free official forward
  points**, so B is a **proxy** for C. It ignores the policy-to-interbank spread and covered-parity deviations, which
  were sizeable after 2008 (not measured here).
- **D, broker swap:** not studied in the literature. It is broker-specific, and FundedNext does not publish it
  (CARRY_FINANCING_FEASIBILITY.md).
- **E, executable:** the literature subtracts bid-ask. We subtract BASE spread, slippage and commission, plus swap
  scenarios.

## Data sources (reused from batch 4; nothing new downloaded)
Policy rates (Fed via FRED, BoE IADB, ECB Data Portal, BIS for RBA and RBNZ) and Fed H.10 daily FX. All are
server-limited, as recorded in OFFICIAL_SOURCE_REGISTRY.md. The M15 development data cover 2023-24.
