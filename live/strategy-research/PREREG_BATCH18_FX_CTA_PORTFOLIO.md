# PREREG Batch 18 (lane A, FX-first): continuous vol-targeted FX trend/carry portfolio, account-level (2026-12-12)

Why different from batches 1-17: those were discrete entries with ATR stops and fixed exits, one position per signal,
capped at 2-6 open. This holds a CONTINUOUS position in all 7 USD currency pairs (EUR GBP AUD NZD JPY CAD CHF vs USD, via
EURUSD GBPUSD AUDUSD NZDUSD USDJPY USDCAD USDCHF), sized by inverse volatility to an account-level vol target, rebalanced on a
schedule with a no-trade band, at 0.01-lot granularity. No stops (risk is controlled by the vol target and the challenge guard).

Signals (all known at the rebalance close; no look-ahead):
- S1 TSMOM: mean(sign r63, sign r126, sign r252) of the currency's USD value.
- S2 carry: sign(rate_c - rate_USD), FRED/OECD monthly rates with a 2-month lag (data/fred_rates, as batch 17).
- S3 carry-with-trend: S2 where sign(S1)==S2, else 0.
- S4 blend: (S1 + S2)/2.
Sizing: USD notional_c = equity_basis * signal_c * (T/sqrt(7)) / vol60_c (annualised daily vol), T in {5%, 8%, 12%}; equity basis $5,000.
Rounding to 1,000 base units (0.01 lot). Band: trade a pair only if |target - held| > 25% of |target| or the sign changes or target is 0.
Rebalance: weekly (Tuesday daily close; avoids the Sunday-open/rollover spread artefact) or monthly (first Tuesday). 4 x 3 x 2 = 24 variants.
Costs: per side spread table (EURUSD 1.0, GBP 1.4, AUD 1.2, NZD 1.6, JPY 1.0, CAD 1.5, CHF 1.5 pips) /2 + $7/lot commission + 0.3 pip slippage;
stress: x1.5 spread. Swap: daily on held notional, long currency c earns (rate_c - rate_USD) - 1%, short earns (rate_USD - rate_c) - 1%; x3 Wednesdays.
Daily P&L on close-to-close; intraday equity is NOT observed (reported as unknown / close-based lower bound).
Periods: D 2011-01-01..2018-12-31, V 2019-01-01..2024-12-31. 2025-26 stays sealed.
Gate: D net Sharpe >= 0.70 (base costs) AND D t >= 2 (daily returns), BH at q=0.10 over 24; survivors need V Sharpe > 0.30 under stress costs.
Then challenge scoring on the V daily equity path (P1 +$400, P2 +$200, $200 daily loss on close-to-close (lower bound), $4,600 floor,
monthly starts, 1y and 3y). Report all 24 rows; negatives kept.
