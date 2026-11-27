# BOT-2 timing screen — M83 post-European-holiday VIX intraday momentum

**Date:** 2026-11-27  
**Decision:** KILL for BOT-2 execution research at the instrument/cost preflight. No return data inspected, no 2025+ market data used, and no counted test performed.

## Frozen screening hypothesis

On the first U.S. trading session after a European exchange holiday, use the first 30-minute VIX-futures return to set direction and hold that direction through the rest of the U.S. session, flattening before overnight financing. The proposed mechanism is VIX-option market-maker gamma hedging when European participants return. This is a literature lead only; these exact entry/exit rules have not been tested or preregistered.

## Register check

The combined register and M82 record were checked first. M02 (open-to-late intraday momentum), M07/M08 (Asian breakout/fade), M42 (generic range breakout), M44 (same-time persistence), M49 (weekly-open momentum), M59 (fix pattern), and M96 (calendar/weekday seasonality) are closed or otherwise not eligible for a variant. The register has no VIX-futures / post-European-holiday gamma-hedging row. This is a distinct timing mechanism and market, not an attempt to revive M82's index overnight premium.

## Source and frequency preflight

Huang, Tsai, Weng & Yang, *Intraday Momentum in the VIX Futures Market*, Journal of Banking & Finance 148 (2023), reports that the VIX intraday-momentum relation is stronger on the first post-European-holiday trading day, and attributes the relationship to VIX option market-maker hedging demand. The abstract also reports annualized returns of 6.12% and 17.88% for two timing strategies; those are aggregate published futures results, not a post-holiday-only net expectancy or a FundedNext CFD result. Source: https://doi.org/10.1016/j.jbankfin.2022.106746

The event calendar suggests a sparse setup class (roughly several U.S. sessions per year, therefore below one event/month on average), but the paper abstract does not give an exact eligible-event count. Exact source-era counts and actual signal counts would require a calendar/data reconstruction; neither was run in this preflight. The source does not establish a FundedNext VIX symbol or its tradable minimum lot. FundedNext's public conditions page lists selected index CFDs (SPX500, NDX100, GER30, US30, NIFTY50 and others), but does not establish VIX availability or the VIX symbol contract details: https://fundednext.com/general-rules/cfds/symbols-and-conditions

## Target and cost screen

At the user's $10,000 gross-notional cap, the lower 1% monthly account target is $50/month; the 2% target is $100/month. At an event frequency below one per month, that implies more than $50–$100 net per event for this strategy alone. If it were only one contributing strategy with a $16.50/month contribution hurdle, it still needs more than $16.50 net per event at that frequency. FundedNext index/VIX spread, commission, point value, lot minimum, and stop slippage are not established in the local cost source or the public conditions page. If all positions are closed before rollover, overnight financing would be $0 by design; spread, commission, and slippage remain unknown, so stressed cost/trade and net expectancy cannot be calculated.

For scale only, the paper's 17.88% annualized result corresponds to about $149/month gross on a hypothetical $10,000 linear exposure if it transferred unchanged. It is not a best-case estimate for the post-holiday subset, a guarantee, or an executable CFD projection. The source reports no verified per-event result for the filtered setup, so a source-backed best-case net/trade is unavailable. A numerical net/trade claim would be invented.

## Exact blocker and disposition

**Blocker:** instrument access and execution economics fail preflight. The source is VIX futures; this repository has no verified FundedNext VIX CFD symbol specification, point value, lot size, spread/commission history, or slippage observations. The event-only expected return and count are also not reported in the available source text. Therefore the $25 risk/trade sizing test, stressed net/trade hurdle, and challenge feasibility cannot be established. Do not seal a return test or substitute SPX/NDX direction without a separate hypothesis and evidence.

M83 is closed at preflight, with zero return tests. The literature lead is not disproven; it is not currently an executable BOT-2 candidate under the evidence standard.
