# Batch 2 preregistration (S011-S016), engine v2

Written 2026-11-20, BEFORE `src/run_batch2_v2.py` was first executed. No batch-2 strategy P&L had been computed. The
only pre-run checks were: signal counts per year (no prices beyond the signal bar, no P&L), the no-lookahead truncation
test, and the engine-v2 unit tests.

**Disclosed pre-run change.** S013's first draft used `min_pre_atr = 0.10` as primary. The signal-count check gave 26
signals in 2024, below the 30-trade gate. The primary was changed to trade every month-end (`min_pre_atr = 0`) and the
filtered rule became variant 1. This was decided on count alone, before any return was seen.

## Frozen specification per strategy
| ID | Instruments | Timeframe | Signal bar / fill | Side | Stop / target | Hold | Primary params |
|---|---|---|---|---|---|---|---|
| S011 | AUDUSD NZDUSD EURUSD GBPUSD | M15, 16 FOMC days | completed broker 00:45 bar / fill 01:00 open | BUY all | 1.0 / 2.0 x ATRd(20) | to the bar ending at 14:00 ET (80 or 76 bars) | `{"entry":"BROKER_0100","exit":"PRE_ANNOUNCEMENT","k_stop":1.0,"k_tgt":2.0}` |
| S012 | all four | M15 | completed 08:30-ET bar (broker 15:30, or 14:30 in DST-mismatch weeks) / fill next open | sign(bar body) | 0.5 / 0.75 x ATRd | 8 bars | `{"k_shock":3.0,"hold_bars":8,"k_stop":0.5,"k_tgt":0.75}` |
| S013 | all four | M15, last trading day of month | completed broker 17:45 bar / fill 18:00 open (16:00 London) | against the 15:00-16:00 London move | 0.5 / 0.5 x ATRd | 4 bars | `{"hold_bars":4,"k_stop":0.5,"k_tgt":0.5,"min_pre_atr":0.0,"month_end_only":true}` |
| S014-S016 | - | - | - | - | - | - | BLOCKED_DATA (not implemented) |

Two variants per strategy, listed in each module's `VARIANTS`, are sensitivity checks only.

## Execution, sizing, costs, financing
- Engine **v2.0** (`src/fxlab/engine_v2.py`): next-bar-open fill; BID data with ask = bid + spread; stop-first on
  ambiguous bars; gap fills at the open; time exit at bar close. Forced exit before intraweek data holes
  (2024-07-02 outage, Christmas). Stale-quote rejection. One position per strategy per symbol.
- Sizing: 0.01 lot ($0.10 per pip) per signal, $5,000 paper balance, no compounding, no scaling.
- Costs (unchanged from batch 1): BASE spreads EUR 1.0 / GBP 1.4 / AUD 1.2 / NZD 1.6 pips, x2 at broker 23:00-00:59,
  max with recorded spread; 0.1 pip entry slip; 0.3 pip stop slip; $0.07 commission per round turn. STRESS: 1.6 / 2.2 /
  2.0 / 2.6 pips, x3 rollover, 0.3 / 1.0 pip slips, $0.10. ZERO is a diagnostic only.
- **Financing / swap: NOT modelled.** Batch-2 holds are at most about 22 hours (S011 variant 2 crosses one broker
  rollover). The broker's swap rates are unknown, so overnight financing is an unmodelled cost; it is stated in the
  verdict for any trade that crosses 00:00 broker.

## Statistical and economic acceptance gates (applied mechanically by `decide()` in src/run_batch2_v2.py)
1. **REJECT_DEV**: 2023 BASE net USD <= 0, or fewer than 30 trades in 2023.
2. **REJECT_VAL**: 2024 BASE net <= 0, or profit factor <= 1.05, or fewer than 30 trades in 2024.
3. **REJECT_ROBUST**: STRESS 2023-24 net <= 0, or neither variant net positive at BASE.
4. **REJECT_RISK**: at 0.01 lot, breaches the hypothetical 10% max drawdown ($500) or 5% daily loss ($250) on $5,000.
5. **WATCHLIST**: passes 1-4, but random-entry percentile < 90 (40 sets, seed 20261122) or trade t-stat (net of
   commission) < 2.0.
6. **CANDIDATE**: passes all. Still not a profitability claim: 2023 is in-sample and 2024 is validation, not holdout.
   The Bonferroni |t| over every configuration in TRIAL_LEDGER.csv is reported alongside.
- Expectancy and t-stats are reported NET of commission (v2 units). Gross expectancy is reported separately.
- Funded-account feasibility (lot size for 0.5% risk; scaled drawdown against 10% / 5% limits) is **reported, not
  gated**, and uses generic hypothetical limits, not any specific firm's rules.
- Any change after this file's hashes are recorded is an exploratory trial with its own ledger rows and cannot
  replace these results.

## Source hashes at registration (SHA256)
    d62d8627a73e3a51b904d28ee71caafbb4f50f8e54130c4e0c58fab42bcf4a9d *src/fxlab/engine_v2.py
    836e760b663a65c2b085ea21ddae195e9feea891349a1101e693517e1e2e96df *src/fxlab/engine.py
    836e760b663a65c2b085ea21ddae195e9feea891349a1101e693517e1e2e96df *src/fxlab/engine_v1_frozen.py
    f843819f4718b13cf85de14f22fd2e5aaf12480a3066656d803c167b35b13d41 *src/fxlab/data.py
    88cb192d8570cdc24f2801d2eac699185c246ecfdbc0e50d89f6451f89933a5a *src/fxlab/tz.py
    4ab05481fa4408bd9b2bb639e5e87836024dbdfbe3680ff23d622a58771faf88 *src/fxlab/indicators.py
    ba3e2ac8d43fbc311668f5709b5a7007ed17b6d979bca58c6d87d80556fd1139 *src/fxlab/strategies/common.py
    d8c34d45b7f152f92c710ec2186c2877720549684c4976335cf6b7333a46f998 *src/fxlab/strategies/s011_fomc_short_usd.py
    ae0277152da34d8f5574edaef70cde3d3e06ec07ed2039abd61cd78bb10c36b6 *src/fxlab/strategies/s012_us_data_shock_drift.py
    36538877c78c3c87c78acf080735dc2d019ecee3b87380140df49b632c4b3c97 *src/fxlab/strategies/s013_month_end_fix_reversal.py
    7ebc6075272283cd3bdc2db738f57b9178c2997c3085103ccacc3125a9d39e5f *src/fxlab/strategies/s014_016_blocked.py
    a0b64c8b2804bdb8cd7d225540ab378eab7c404b66a94b0c7c0636c0f9165516 *src/run_batch2_v2.py
    9d397418d582f77f629a8182392b044938e3fff19a707811280198d2505c068a *tests/test_engine_v2.py
