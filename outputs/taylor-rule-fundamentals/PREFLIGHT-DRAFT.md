# Taylor-rule fundamentals — preflight (Chat 1 / BOT-3)

**Date:** 2026-11-27
**Status:** DRAFT / preflight only; no directional returns computed and no sealed test authorized.
**Candidate:** Taylor-rule fundamentals forecast of monthly FX changes, based on Molodtsova & Papell (2009).
**Register:** M84 proposed; distinct from M20 rate-differential drift because it forecasts with inflation, activity/output-gap fundamentals and lagged rates in a recursively estimated exchange-rate equation. It is not an outright rule that buys the higher policy-rate currency.

## Paper rule and headline version

The paper’s Section 2.1 derives its rule by subtracting the foreign-country policy reaction function from the US one. In Equation (8), a one-month-ahead change in the log exchange rate is forecast from a constant, current inflation levels in both countries, current output gaps in both countries, and (in the smoothing specification) lagged interest rates in both countries. The coefficients are estimated without sign or magnitude restrictions. Symmetric means no real-exchange-rate/PPP-target term. Heterogeneous means US and foreign coefficients can differ. “Smoothing” adds lagged rates. Equation (8) is a forecast equation—not the textbook Taylor formula with fixed 0.5 coefficients.

The paper calls the symmetric, heterogeneous-coefficient, smoothed model with a constant its strongest overall specification: it reports one-month-ahead forecasting evidence for 10 of 12 currencies with at least one output-gap measure. This was one result among many models, and the authors used a superior-predictive-ability correction for data snooping. The headline is not a Sharpe ratio or a net trading result. The author’s 2011 “Taylor Rules and the Euro” paper is a different euro-only sample; its headline omits interest-rate smoothing. Do not mix those specifications.

Source sections: [Molodtsova & Papell (2009), §2.1, Eqs. (1)–(8)](https://uh.edu/~tvmolodt/forecasting.pdf); headline version and qualification in §4.2. The paper describes estimating Equation (8) without restricting coefficient signs or magnitudes and identifies the symmetric heterogeneous smoothed-with-constant specification as strongest overall. The abstract reports 11/12 currencies for the family of specifications, not a deployable portfolio result.

## Candidate operating interpretation for reviewer (not frozen)

- **Frequency/horizon:** one monthly forecast per eligible currency pair; enter at next month’s first executable quote and exit after one calendar month, consistent with the paper’s one-month horizon. No stop or trade-selection rule is specified by the paper.
- **Universe:** the approved pack’s 9 currencies vs USD: AUD, CAD, CHF, EUR, GBP, JPY, NOK, NZD, SEK. This is nine forecast opportunities per month before portfolio constraints; it is not yet a feasible nine-position portfolio.
- **Execution:** broker bid/ask and account-currency conversion are still required. The approved macro pack’s FX series are noon mid rates, not executable quotes.
- **Risk basis:** BOT-3 monthly FX = $10,000 account basis, $50 per position, $200 daily loss, $9,400 floor, $20,000 gross notional, $2,500 margin. The equal long/short basket exception permits up to $300 aggregate stop risk only for equal counts long and short vs USD, rebalanced together. A nine-position equal-risk portfolio is not balanced and at $50 each would exceed that cap. A 3-long/3-short portfolio would be a new selection/ranking rule and must be preregistered; it is not in Molodtsova–Papell.
- **Stop-fit:** **not measurable from the paper** because it specifies no stop. At 0.01 lot, $50 is an approximate 500-pip gross stop budget on USD-quoted pairs at $0.10/pip, before stressed costs and conversion. This is only a sizing ceiling, not an authorized stop or evidence that any natural stop fits.
- **Monthly costs:** the project cost schedule gives EURUSD reference round-trip costs of about 3.1 pips ($0.31 at 0.01 lot) base and 4.8 pips ($0.48) stressed before financing. Using the saved demo EURUSD swap snapshot only as an illustration, a 30-day hold is roughly another $0.21 long / $0.30 short, producing about $0.52/$0.61 base and $0.69/$0.78 stressed. Other pairs have different costs; funded swaps are unpublished/unknown in the local evidence. This is not a measured nine-pair average.
- **Expected strategy cost vs edge:** cannot calculate because the paper reports predictive-accuracy tests, not average executable return or Sharpe. A one-month horizon is long relative to the 4.8-pip EURUSD stress cost, but that alone says nothing about whether the forecast advantage pays the cost.
- **Power, 2010–2022:** 156 monthly portfolio observations before dependence adjustment. The paper reports no portfolio Sharpe, so “power at paper Sharpe and half” is undefined. For reference only, an IID one-sided 5% test with 80% power would need about Sharpe 0.20 on the 156-month portfolio series; this is a generic threshold, not a paper effect estimate. Cross-pair dependence and serial dependence reduce effective sample size.
- **Expected correlation:** likely positive and potentially above the BOT-3 sleeve limit of 0.30 with EMOM because both are monthly cross-currency macro strategies and share CPI/IP inputs and USD exposure. Taylor-rule levels differ from EMOM’s changes/momentum, so the actual correlation could be lower; only synchronized strategy return series can establish it. Expected correlation with CVM is lower than with EMOM but not safely assumed zero because all trade currency-vs-USD exposure. No returns/correlation were calculated.
- **Years already used:** the EMOM shared pack contains 2000–2024 macro/FX data and has already been used to design and power-check EMOM. The 2010–2022 block is therefore **not unseen**, even though this project has not scored Taylor-rule returns. Molodtsova–Papell’s original data end 2006; their 2015 extension covers through 2014. No 2025+ data accessed.

## Data availability and exact reviewer reques

The shared EMOM pack has monthly CPI and industrial-production series for these countries, plus 9 daily FRED H.10 FX mid-rate series, but no short-rate series, output-gap series, point-in-time vintages, or executable quotes. Its README explicitly says macro observations are latest revised values. The original paper uses IFS CPI, industrial production and money-market/call rates; its quasi-real-time output gap is recalculated each month from data through t−1. The shared pack’s three-month lag helps release timing but does not remove revisions.

Please have the reviewer download monthly OECD/FRED 3-month interbank-rate series for the US and nine economies; these match the paper’s money-market-rate input more closely than central-bank target rates:

| Economy | FRED series ID |
|---|---|
| US | IR3TIB01USM156N |
| Australia | IR3TIB01AUM156N |
| Canada | IR3TIB01CAM156N |
| Switzerland | IR3TIB01CHM156N |
| Euro Area 19 | IR3TIB01EZM156N |
| United Kingdom | IR3TIB01GBM156N |
| Japan | IR3TIB01JPM156N |
| Norway | IR3TIB01NOM156N |
| New Zealand | IR3TIB01NZM156N |
| Sweden | IR3TIB01SEM156N |

These are 3-month interbank rates, not pure policy target rates; FRED labels them monthly OECD Main Economic Indicators series. If the reviewer wants exact policy targets instead, that would be a different input definition and needs a separate freeze. We also need the download’s first/last observations, revisions/vintage availability and exact publication lag. FRED latest-vintage history alone is not point-in-time data. The listed IDs are directly verified for all 10 economies against FRED pages in this preflight.

Output gap: no extra FRED series is strictly required to reproduce the paper’s preferred industrial-production construction: use the shared country IP series and recursively quadratic-detrend using observations only through t−1, as described by the paper. The existing pack has IP coverage but revised values and uneven ends; do not interpolate quarterly data. If the reviewer insists on a ready-made official gap rather than the paper’s detrending method, request OECD Economic Outlook output-gap vintages, not a current revised FRED series.

## Frozen gates proposed for reviewer (not yet accepted/sealed)

1. Before any return scoring, reviewer confirms the paper interpretation, one output-gap construction, 120-month rolling estimation window, no-sign restrictions, forecast/sign convention for each USD pair, portfolio selection under the 3-long/3-short/$300 cap, and exact account stop rule. These choices are absent from the paper.
2. Data preflight must establish point-in-time inputs for all 10 economies, price/quote coverage, pair alignment and enough observations. No 2025+ data unless owner separately approves.
3. Development comparison may use 2010–2022 only, explicitly **seen** and development-only. No claim of an unseen validation period from the EMOM pack.
4. Pass gates must include net positive expectancy after C14/spread/slippage/swap, a predeclared confidence/cluster method, robustness to removal of the largest five winners, comparison with holding the same FX basket, risk-cap compliance, and 2010–2022 power. No paper Sharpe gate can be evaluated unless an actual published Sharpe or a predeclared replacement effect size is supplied.
5. Expected correlation with EMOM must be below 0.30 before it can qualify as a separate BOT-3 sleeve. A higher correlation means it can only be considered as a replacement/combined redesign, requiring owner/reviewer direction.

## Verdic

**DRAFT FOR REVIEW; NOT READY TO SEAL.** The mechanism is distinct from M20 rate-differential drift and the paper reports short-horizon forecast predictability, but the authors do not report a trading Sharpe, stop, portfolio rule or after-cost trading results. The approved data pack lacks rate inputs and is revised rather than point-in-time. Under the risk cap, the natural nine-pair stream also cannot be traded as nine $50-risk positions simultaneously. Do not run a return test or build an EA until the reviewer resolves those exact missing design/data fields and approves a sealed preregistration.

Exact short quote from §4.2: “the specification that produced the most evidence of exchange rate predictability was a symmetric model with heterogeneous coefficients, smoothing, and a constant.” (Molodtsova & Papell, 2009.)
