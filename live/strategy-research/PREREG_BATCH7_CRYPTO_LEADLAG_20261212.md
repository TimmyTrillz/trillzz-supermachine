# Batch 7 pre-registration — crypto as a lead indicator for FX, silver and indices (2026-12-12)
Written before any batch-7 statistic was computed. Data: Binance BTCUSDT daily (checksum-verified, batch 6) as
driver; MT5 daily bars (batch 1 cache) as targets. Nothing after 2024-12-31 is used.
Hypothesis: large or persistent BTC moves carry risk-appetite information that FX/silver/index prices absorb
with a delay of days.
Timing (no look-ahead): Binance day X closes 00:00 UTC on X+1, inside MT5 daily bar X+1 (21:00 X to 21:00 X+1).
A BTC value of day X is therefore attached to MT5 bar X+1 and the trade enters at the open of MT5 bar X+2.
Targets: EURUSD GBPUSD AUDUSD NZDUSD USDJPY USDCAD USDCHF EURGBP XAGUSD US500 US30 DE40.
Periods (all targets, because index intraday data is only reliable from 2018): D 2018-01-01..2020-12-31,
V 2021-01-01..2024-12-31.
Families:
- L1: BTC 1-day return beyond t x 60-day sd (t 1.0/1.5/2.0), up or down; trade side +/-; stop k ATR20 (1, 2); hold T (1,3,5).
- L2: BTC N-day return (N 3,5,10) beyond t x sd x sqrt(N), same grid.
- L3: BTC regime: close above (or below) SMA n (20,50,100); while true, signal each day in the given side; k (1,2), T (5,10).
Costs, sizing ($25 risk, size_infeasible skipped), simulator: exactly as batch 1.
Evaluation: each (symbol, variant) as one strategy, plus each variant pooled over all 12 targets (max 2 open, one per symbol).
Selection: D >= 100 trades (pooled) / >= 60 trades (single symbol, reduced because D is 3 years), D mean R > 0, t >= 2;
V >= 60 trades; BH q=0.10 over all batch-7 D-passers on the one-sided V p-value; V mean > 0 at base and stress;
>= 3 of 4 validation years positive. Survivors then go to robustness and the protocol's holdout rules.
