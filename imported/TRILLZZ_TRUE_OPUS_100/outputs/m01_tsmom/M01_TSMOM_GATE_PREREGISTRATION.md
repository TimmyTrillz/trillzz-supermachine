# Gate M01-TSMOM: 12-month time-series momentum, monthly hold, Sleeve C (power-first; no returns)

Date: 2026-11-26. Model: claude-opus-5-5. Owner approved running this gate in chat ("Yes, gate it"). This file was
sealed in `M01_TSMOM_GATE_SEAL_SHA256.txt` before any number in this gate was computed.

## Registry position
- **Mechanism M01** (multi-week own-return time-series momentum) is **OPEN: needs more data** in the shared registry.
  - Earlier tests were daily or 20-day variants on 2023-24 (TOP-S001, SON-S001, SON-S011). All were rejected and are
    closed.
  - The monthly-horizon version (SON-SCR-M20) was screened only: "needs more years/currencies". Its MDE was 111 pips
    on a 2.2-year, 4-pair sample.
- This gate tests the **monthly horizon** that the screen left open, on 15 years and 7 USD pairs. It does NOT
  reopen the closed daily variants.
- Distinct from M03 (cross-sectional ranking, closed) and M48 (USD-basket momentum, closed): each pair trades on its
  own past return.

## Mechanism (plain English)
Currencies that have risen over the past year tend to keep drifting the same way for another month. Proposed
reasons: slow reaction to macro news, slow-moving institutional capital, and central-bank smoothing. The source is
Moskowitz, Ooi and Pedersen (2012, JFE), "Time series momentum"; **not read this session**.

The literature effect assumed here is a **per-instrument annual Sharpe of at most 0.4**, which is generous: FX trend
returns are widely reported to have decayed after 2009. That is a per-month Sharpe of 0.4 / sqrt(12) = **0.115**.

## Data
- MetaQuotes-Demo M15 bid bars in `external_data/mt5_demo/hist/`, 2010-2024.
- Universe: **AUDUSD, NZDUSD, EURUSD, GBPUSD, USDJPY, USDCHF, USDCAD**. EURGBP is excluded because it is a cross that
  duplicates EUR and GBP.
- **Month-end price** = close of the last M15 bar of each calendar month (server time). Monthly holding does not
  depend on time of day, so 2010-2014 is usable.
- Lookback: 12 months. 2010 is warm-up only. Evaluation months: **2011-01 to 2024-12 (168)**. Nothing after
  2024-12-31 is read.

## Computed (unconditional only)
**No signal is combined with a future return.** The mean monthly return and any signal-conditioned return are
deliberately not computed.
1. Per pair: the RMS of the monthly log return (2011-2024), in return units and in pips at the average price.
2. The correlation matrix of monthly returns across the 7 pairs, giving
   **m_eff = (sum of eigenvalues)^2 / (sum of squared eigenvalues)**.
   - Tradable breadth = **min(m_eff, 3)**, because Sleeve C allows at most 3 open positions.
   - N_eff = 168 x min(m_eff, 3).
3. All-in round-trip cost per trade, per pair, in return units at each month's own price:
   - spread (conservative E table; USDCHF and USDCAD 1.5 pips, matching the most expensive majors);
   - slippage 0.3 pip per side;
   - commission C14 ($0.14 per 0.01-lot round trip, converted at the pair's own price);
   - plus **swap for one month**: 30 swap-charges (about 21.7 weekday nights plus Wednesday triples), using the
     owner's demo swaps in points (10 points = 1 pip). Conservative: a debit counts as a cost, a credit counts as 0,
     and the cost is averaged over the long and short sides (the direction is not known in advance).
   - Demo swaps are today's rates, not historical. This limitation is disclosed.
4. Sleeve C feasibility per pair:
   - the stop distance a $50 planned risk allows at 0.01 lot;
   - P(stop hit within a month) = 2 x Phi(-stop / monthly sd);
   - the 4R target distance;
   - expected $/yr of a 3-position book at the literature Sharpe.

## Multiple testing (binding)
- **30 hypotheses** have now been tested in this project (S001-S019, H1 weekend, S004, value, G1-G3, X1-X3, this one).
- One-sided alpha = 0.05 / 30, so z = 2.935. 80% power adds 0.842, giving **K = 3.78**.
- Reported but not binding: K if all 69 cross-project tests were counted.

## Pass rule (all must hold)
- **P1 (power):** required per-trade Sharpe S_req = (K / sqrt(N_eff)) + (mean cost / RMS) must be **at most 0.15**,
  the per-trade ceiling used in every earlier gate.
- **P2 (plausibility):** S_req must be **at most 0.115**, the literature effect.
- **P3 (account):** under Sleeve C, the median P(stop hit within the month) across the 7 pairs must be **at most 25%**.

**Decision:**
- PASS allows ONE strategy to be frozen before any return is seen:
  - signal = sign of 12-month return;
  - hold 1 month;
  - the 3 pairs with the largest |12m return| / 12m vol;
  - $50 stop, 4R target, month-end time exit.
- FAIL closes M01 at this horizon on this data.
- These thresholds are not changed after the numbers are seen.
