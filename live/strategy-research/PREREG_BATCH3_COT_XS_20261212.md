# Batch 3 pre-registration — CFTC positioning + cross-sectional currency ranking (2026-12-12)
Written before any batch-3 signal was computed against prices. Same protocol, costs, sizing, periods, basket risk
(max 2 open, $25 each) and selection rules as batch 2 (D min 100 trades, V min 60, BH q=0.10 over batch-3 D-passers).

Data: CFTC Traders in Financial Futures (free; owner's archived zips, 2006-2024). Contracts: EUR 099741, JPY 097741,
GBP 096742, AUD 232741, NZD 112741, CAD 090741, CHF 092741, S&P 500 e-mini 13874A. Positions are as of Tuesday and
public Friday afternoon US time, so a report is usable from the Friday 21:00 UTC daily close: signal on the Friday
bar (or the next available bar), entry at the next bar open. Currency futures map to pairs: EUR, GBP, AUD, NZD long
= pair long; JPY, CAD, CHF long = USDJPY/USDCAD/USDCHF short. S&P -> US500 (2017+ only, index periods).

Families
- C1 leveraged-funds net (long-short)/open interest, z-score over trailing W weeks (W 52, 156); trigger |z| >= t
  (t 1.5, 2.0); mode fade or follow.
- C2 same for asset managers.
- C3 weekly change in leveraged-funds net / OI, z-scored over 52 weeks; trigger |z| >= t (1.5, 2.0); fade or follow.
- C4 cross-sectional: each Friday rank the 7 currencies by C1 z (W 52 or 156); trade the top and bottom currency
  (follow or fade) vs USD.
- X1 cross-sectional price: each Friday rank the 7 currencies' returns vs USD over L weeks (1, 4, 12, 26); trade the
  top and bottom (momentum or reversal).
Exits for all: stop k x ATR20 (k 2, 3), optional target 2 x ATR (0 or 2), time exit T days (5, 10, 20). Every variant
run as one strategy on the FX7 basket (US500 alone for C1-C3 on the S&P contract).
