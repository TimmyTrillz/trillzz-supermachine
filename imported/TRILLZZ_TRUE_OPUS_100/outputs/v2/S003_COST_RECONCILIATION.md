# S003 cost reconciliation (gross -> net), batch-1 record audited with engine v2

Inputs: `outputs/trades/S003_BASE.csv` and `outputs/trades/S003_ZERO_DIAGNOSTIC.csv` (batch 1, unchanged; hashes in CHECKPOINT_BATCH1_SHA256.txt).

- Trades: 2072 (all BUY). The ZERO and BASE lists hold identical signals: verified row by row.
- Gross (ZERO-cost) total: 1738.7 pips = 0.839 pips/trade = $173.87
- BASE total: -1183.3 pips = -0.571 pips/trade before commission
- Modelled spread paid at entry: mean 1.300 pips/trade (recorded spread exceeded the assumed spread on 0 entries)
- Entry slippage: 0.1 pip x 2072 = 207.2 pips; stop slippage: 0.3 pip x 36 stop exits = 10.8 pips
- Expected pip cost = spread 2693.6 + slippage 218.0 = 2911.6 pips; observed gross-minus-base = 2922.0 pips; residual (path effect: costlier entry moves stop/target triggers) = 10.4 pips
- Exact per-trade identity on 2003 trades with identical time-exit paths: max |residual| = 0.000000 pips (rounding of the 2-dp CSV only)
- Commission: $0.07 x 2072 = $145.04 (= 0.7 pip-equivalent per trade)
- Net USD check: -1183.3 pips x $0.10 - $145.04 = $-263.37; recorded batch-1 BASE net = $-263.37

## Finding on units

No P&L error. The units were inconsistent in one place: v1 `avg_pips` and `t_stat` were computed on pips BEFORE commission, while `net_usd` and profit factor included it. For S003 that makes the pip expectancy look 0.7 pips/trade better than the USD expectancy. All-in cost per trade is about 2.11 pips against a gross edge of 0.84 pips. The batch-1 record is left unchanged. Engine v2 reports `gross_pips`, `pnl_pips` (after spread and slippage) and `net_pips_incl_comm` separately.

## v2 re-simulation of the same S003 signals

- v2 trades: 2072 (v1: 2072); v2 BASE net $-263.37; v2 mean gross 0.834 pips; mean net incl. commission -1.271 pips
- v2 exit reasons: {'STOP': 36, 'TARGET': 26, 'TIME': 2010}
- Any difference comes from the v2 stale-quote and data-hole rules only.

Per-symbol mean BASE pips/trade (before commission): AUDUSD -0.792 (n=518), EURUSD -0.375 (n=518), GBPUSD -0.090 (n=518), NZDUSD -1.028 (n=518)
