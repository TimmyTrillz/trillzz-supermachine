> **SUPERSEDED (limits), 2026-11-26:** written under P0. The owner has since replaced P0 with ACCOUNT_C v3 (see CURRENT_STATUS.md), so the P0 money figures below no longer apply. The evidence summary still stands.

# Is there any route left to a profitable strategy under my limits? (2026-11-26)

**Short answer: not with the data, markets and limits we have now. No test in any of the four projects has found an edge that survives costs. One idea is still open with real research behind it (carry). Even if it works, your P0 limits make it worth very little money.**

## What the evidence says (from the ledgers only)
- **Tested:** 204 trial rows here plus 68 executed tests in the other three projects, covering 56 mechanisms.
- **Found:** **0 validated after-cost edges.** 40 mechanism rows are now on the do-not-retest list.
- **Short-term trading (minutes to a day):** costs of about 1.4–2.4 pips are 25–40% of a typical move. Every intraday idea that looked good in one year failed in the next, or failed under stress costs. S034 was the best: positive 2015–2018, negative 2019–2024, about +0.2 pip a trade overall.
- **Multi-day trading:** costs are small (about 7% of the move), so they were not the problem. Trend following lost money on its own over 15 years on 8 pairs. Its mirror (fading breakouts) is about zero once swaps are counted, and would need about 145 years of data to prove.
- **Your P0 limits ($1,000 notional, $12.50 per trade, $150 total):**
  - Only one AUDUSD or NZDUSD 0.01-lot position fits, and USD-base pairs fit only one at a time. EURUSD, GBPUSD and EURGBP never fit.
  - Most multi-day stops are 100–250 pips, which is more than $12.50 at 0.01 lot.
  - A realistic edge of a few dollars per trade, at about 5–10 allowed trades a year, comes to **roughly $10–50 a year**.

## Routes still open, honestly ranked
1. **Carry (M19: hold the higher-interest currency against the lower).** This is the one FX return source with decades of published evidence, and it works on multi-day holds where costs are small.
   - **What it needs:** real swap rates. Today's rates can be exported read-only from your MT5 demo, and historical policy rates are free from central banks.
   - **Downsides:** it loses badly in crashes (2008, 2020), and P0 would allow only one small position.
   - **First step:** a power and feasibility gate, not a backtest.
2. **Change the limits (your decision, not a research result).** The SLEEVE_C policy (multi-day holds only, $50 per trade, $5,000 notional) would let normal multi-day stops fit. It does not create an edge; it only stops the limits from blocking one. It only makes sense after something passes a gate.
3. **Other markets or data** (stock indices, more pairs, order-flow or positioning data). These are outside our data, often paid, and gold and indices break P0's notional cap.

## What not to do
- Don't run the mirror test on the 2025–2026 holdout. It cannot decide anything, and it would use up the only clean data.
- Don't trust "live results" videos, EA sellers or high win rates. 35% of 200,000 coin-flip bots made money over a month.
- Don't rescue rejected ideas with new parameters. Each one adds to the multiple-testing penalty.

**Bottom line:** the project has done its job well. It has stopped you from trading a dozen strategies that looked profitable in one year and weren't. Under these limits, the most likely profitable choice is to trade nothing until an idea with a named reason (carry is the only candidate) passes a gate on unseen data.
