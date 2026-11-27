# Next hypothesis: identified, NOT registered or tested

Date: 2026-11-20. Model: claude-opus-5-5. This is a research recommendation only. No ID is assigned, no code was
written and no data was examined for it. Batch 3 would register it, with hashes, before any test.

## Recommendation: liquidity-provision premium after market-wide FX illiquidity shocks
**One sentence:** when liquidity evaporates across the dollar pairs at once, prices of the riskier currencies
(AUD, NZD) overshoot as constrained liquidity providers withdraw. Whoever supplies liquidity by buying after such a
shock is compensated over the following 1-3 days.

### Economic mechanism and support
| Element | Source | Support level |
|---|---|---|
| Returns to liquidity provision (short-term reversal) are small on average but rise sharply when market-wide stress or illiquidity is high, because constrained intermediaries withdraw | Nagel (2012), "Evaporating Liquidity", RFS 25(7) 2005-2039, https://www.nber.org/papers/w17653 | **Direct, but in US equities** (abstract and working-paper level) |
| FX liquidity has strong commonality across currencies; investment currencies such as AUD/NZD are exposed to liquidity risk, funding currencies insure against it; liquidity spirals | Mancini, Ranaldo & Wrampelmeyer (2013), JF 68(5) 1805-1841, https://doi.org/10.1111/jofi.12053 | **Direct for FX liquidity commonality and risk pricing**; indirect for the reversal step |
| Illiquidity can be measured from OHLC alone (high-low spread estimator) | Corwin & Schultz (2012), JF 67(2) 719-760, https://doi.org/10.1111/j.1540-6261.2012.01729.x | Methodological; designed for daily equity data, so its transfer to FX bid-only bars is an **assumption** |
| Applies to AUDUSD/NZDUSD in 2023-24 | none | **Unsupported assumption** to be tested |

### Why it is genuinely distinct from S001-S016
- It is not an unconditional reversal (S006 is an intraday Asian-session band fade with no state condition).
- It is not time-of-day (S003/S009) and not event-calendar (S011-S013).
- The signal is a **market-wide state variable** (cross-pair illiquidity measured from all four pairs at decision
  time) that conditions a **daily-horizon** reversal in one risk currency. The mechanism is intermediary capital and
  liquidity withdrawal, which no earlier ID uses.
- Honest overlap: it belongs to the broad reversal family. If Batch 3 registers it, the catalog must say so.

### Testable specification (draft, to be frozen before any data is viewed)
- **Instrument:** AUDUSD only (one position at a time), with NZDUSD as a separately registered sensitivity. This
  keeps notional at about $575-705 at 0.01 lot, within the **$1,000 aggregate ceiling**.
- **State variable (causal):** for each completed broker day, a Corwin-Schultz spread estimate for all four pairs,
  averaged, then z-scored against the prior 60 completed days. "Illiquidity shock" = z >= 2.
- **Entry:** on the first completed bar after the shock day (broker 01:00, after rollover) and only if AUDUSD fell
  on the shock day. BUY AUDUSD.
- **Exit:** clock deadline 3 trading days later (engine v4 clock exit). Stop 1.5 x 20-day ATR, capped so that stop
  pips x $0.10 <= **$12.50** (stop <= 125 pips at 0.01 lot); target 1.5 x ATR.
- **Falsifiers:**
  - Zero-cost mean return after shocks <= 0.
  - Not better than the same entries on non-shock down days (the placebo isolates the "state" part of the claim).
  - BASE net <= 0 in either 2023 or 2024.
- **Expected power:** low to moderate. A 2-sigma state threshold triggers on about 2-5% of days, so roughly 5-12
  trades per year, too few for the 30-per-year gate. **Batch 3 must decide the threshold and the minimum-sample gate
  BEFORE looking at the data.** If a pre-specified threshold cannot produce about 30 events per year, the honest
  outcome is "untestable at adequate power in 2023-24".
- **Costs:** daily-horizon moves (AUDUSD ATR about 60-80 pips) against about 2 pips all-in cost, so cost is not
  decisive, unlike most batch-1 ideas.

### Main risks
- The Corwin-Schultz estimator on retail bid-only M15-aggregated bars may measure volatility rather than
  illiquidity. The placebo against high-volatility, non-illiquid days is essential.
- Equity evidence may not transfer to FX.
- 2023-24 had few liquidity crises (August 2024 carry unwind aside), so the condition may be rare.

## Alternatives considered and set aside
| Idea | Why not next |
|---|---|
| Cross-pair lead-lag (EUR/USD to AUD/NZD) | Most direct study (Basnarkov et al., arXiv 1906.10388) finds lagged cross-pair correlations mostly insignificant; contrary evidence dominates |
| Intraday same-slot return periodicity | Strong in equities (Heston, Korajczyk & Sadka 2010, JF 65(4)); no FX evidence found; 15-60-minute moves are small relative to cost |
| Carry using official policy rates | Strongly supported (Lustig, Roussanov & Verdelhan 2011), but P&L depends on broker swap rates, which are unknown; rate history would need an external download |
| Carry-crash risk (Brunnermeier, Nagel & Pedersen 2008) | Needs futures positioning and interest rates; also AUD/NZD were not carry currencies against a 5%+ USD in 2023-24 |
| RBA/RBNZ announcement effects | Need surprise measures (consensus data unavailable); Mueller et al. find no significant non-Fed uncertainty premium |
| A notional-compliant FOMC variant | Would not be genuinely distinct from S011 and would inherit its evidence problems |
