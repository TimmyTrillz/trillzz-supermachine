# PREREG Batch 17 (lane A, FX-first): weekly cross-sectional FX composite (carry, momentum, value)
Date: 2026-12-12 (UTC). Research risk $37.50/trade (also reported at $25). Sealed before running.

## Why
Owner rule 12:48: FX first, no crypto. Simulator v2 shows a strategy needs ~100+ trades/yr to pass in reasonable time.
Single-pair daily FX trend/carry failed in batches 1-13. Cross-sectional currency factors (carry, momentum, value) are the
best-documented FX premia (Lustig-Roussanov-Verdelhan 2011; Menkhoff et al. 2012, 2017; Asness-Moskowitz-Pedersen 2013) and
value has never been tested in this project. Weekly rebalancing gives the pace.

## Universe and data
7 currencies vs USD, traded through majors EURUSD GBPUSD AUDUSD NZDUSD USDJPY USDCAD USDCHF (MetaQuotes-Demo M15 -> daily).
Rates: FRED/OECD monthly short rates (data/fred_rates, sha b6a64957), used with a 2-month lag.
D = 2011-01-01..2018-12-31, V = 2019-01-01..2024-12-31 (value variants start 2013 because price data starts 2010). 2025-26 sealed.

## Scores (per currency c vs USD, measured at each Monday's daily close)
carry = rate_c - rate_USD (IRSTCI, else IR3TIB); mom = 12-month return of c vs USD skipping the last 21 days;
value = minus the 36-month return of c vs USD (nominal long-term reversal; 36 not 60 months because data starts 2010).
Each factor is z-scored across the 7 currencies each week. Composites: CM = mean(z_carry, z_mom); CMV = mean(all three).

## Trades
Each Monday: long the top K currencies and short the bottom K vs USD (via the major; long JPY = short USDJPY), K in {1,2,3}.
Enter next bar open (cost pack already includes a 3x table-spread floor for rollover fills, batch-11 engine), stop k x ATR14
with k in {2,3}, time exit after 5 trading days (re-entered next Monday if still selected). One position per pair; max 2K open.
Variants: factor {carry, mom, value, CM, CMV} x K {1,2,3} x k {2,3} = 30. Costs base and stress (trillzz-costs).

## Gates
Discovery (D): n >= 100, mean R > 0, t >= 2.0. Validation (V): BH q=0.10 on one-sided p across the D-passers, V mean > 0 under
stress, >= 4/6 positive V years. Survivors re-tested with entry at 01:00 UTC Tuesday (hourly bars) before they count, then
scored with challenge_sim v2 (net R, max DD, trades/month, pass/breach/inactive odds, days to funded, net after fee).
