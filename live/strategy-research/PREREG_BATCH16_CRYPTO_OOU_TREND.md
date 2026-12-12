# PREREG Batch 16 (lane A, near-miss 3 fix): crypto long trend on coins not used to pick it
Date: 2026-12-12 (UTC). Research risk $25 and $37.50. Sealed before the new data is downloaded.

## Why
Near-miss 3: CRYPTO4 (BTC/ETH/XRP/LTC) long 100-day breakout with a 3 ATR stop and 3 ATR chandelier trail was positive
in D (2017-09..2019) and V (2020-24: +0.24 R, 52 trades at max 2 open) but too few trades to be significant.
Fix: run the SAME frozen rule on other large coins, which played no part in choosing it, for more trades and an honest test.

## Data
Binance public daily klines (free, no key), USDT pairs, downloaded on the laptop, checksummed:
ADA BNB BCH DOGE DOT LINK SOL AVAX TRX ETC XLM ATOM (12 coins; a coin needs >= 2 full years before 2025).
Window: listing date..2024-12-31. 2025-26 stays sealed (only the forward tracker sees those dates).

## Frozen rule (exact batch-13 E1 engine)
Long when close > highest close of the prior 100 days; enter next open; initial stop 3 x ATR14; chandelier trail 3 x ATR14
on closes; max hold 250 days; one position per coin.
CONTROL C: long on every 20th trading day per coin with the same stop/trail (buy-and-ride drift control).

## Costs and sizing
Spread 0.15% (0.30% stress), commission 0.04%/side, stop slippage 0.10% (0.20% stress), swap -25%/yr on notional (x1.5 stress),
fractional size = risk / stop, notional cap $1,250 per position (crypto leverage 1:... assumed tight); skip infeasible.

## Units and gates
U-all (every signal, one per coin) and pooled max 2 / max 5 open.
1. U-all mean R > 0 under base AND stress with t >= 2.0, and >= 4 of the 6-8 calendar years positive.
2. Beats control: Welch t >= 2.0 on U-all mean R(rule) - mean R(C).
3. Pooled max-5 (OOU coins + CRYPTO4) scored with shared/challenge_sim.py, horizons 365 and 1095 days.
If 1-2 pass, the rule (incl. the new coins) becomes forward candidate FWD-A3 under a new sealed note.
