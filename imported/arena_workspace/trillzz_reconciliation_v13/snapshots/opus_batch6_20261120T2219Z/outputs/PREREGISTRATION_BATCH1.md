# Preregistration: batch 1 (S001-S010)

Written 2026-11-20, BEFORE `src/run_batch.py 1` was first executed. No strategy P&L had been computed when this was
written. The only prior analysis was the data-quality and timezone diagnostics in DATA_QUALITY.md, which compute no
strategy returns.

## What is fixed
- Each strategy's PRIMARY parameters (`PARAMS`) and at most 2 neighbour VARIANTS live in its module, hashed below.
  Only PRIMARY is used for any decision. Variants are sensitivity checks only.
- Global filters: signal bars only in 2023-2024 (2022 is warm-up). No new signal on Fridays at or after broker 20:00.
  The next bar must exist within 1 hour.
- Execution: next-bar-open fill, BID data plus an assumed spread, stop-first when stop and target fall in one bar,
  one position per strategy per symbol (see ENGINE_AUDIT.md).
- Cost models: BASE (primary), STRESS (robustness), ZERO_DIAGNOSTIC (tests whether any gross predictability exists;
  never used for selection).
- Sizing: 0.01 lot per signal, $5,000 paper balance. No compounding, no leverage scaling.

## Decision rules (applied mechanically by `decide()` in src/run_batch.py)
1. **REJECT_DEV**: 2023 BASE net USD <= 0, or fewer than 30 trades in 2023.
2. **REJECT_VAL**: 2024 BASE net <= 0, or 2024 profit factor <= 1.05, or fewer than 30 trades in 2024.
   2024 is chronological validation. It is never used to tune.
3. **REJECT_ROBUST**: STRESS-cost 2023-24 net <= 0, or neither pre-registered variant is net positive at BASE.
4. **WATCHLIST**: passes 1-3, but the BASE result is below the 90th percentile of 40 random-entry sets (same symbols,
   years, stop/target/hold profile; random time and side; seed 20261120+batch), or the trade t-stat is below 2.0.
5. **CANDIDATE**: passes everything. This still does NOT mean profitable: 2023 is in-sample and 2024 is validation,
   not a holdout. The Bonferroni threshold over all configurations run so far is reported alongside.

## What would count as cheating (not allowed)
Changing PARAMS or VARIANTS after seeing results, deleting ledger rows, choosing among variants by performance,
re-running with different seeds and keeping the best, or editing a signal file by hand.

## Source hashes at registration (SHA256)
    e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 *src/fxlab/__init__.py
    f843819f4718b13cf85de14f22fd2e5aaf12480a3066656d803c167b35b13d41 *src/fxlab/data.py
    836e760b663a65c2b085ea21ddae195e9feea891349a1101e693517e1e2e96df *src/fxlab/engine.py
    4ab05481fa4408bd9b2bb639e5e87836024dbdfbe3680ff23d622a58771faf88 *src/fxlab/indicators.py
    1469578c3d883b97261763e8b05491dcd76b97ec9f049904320ab6f156e96d14 *src/fxlab/metrics.py
    88cb192d8570cdc24f2801d2eac699185c246ecfdbc0e50d89f6451f89933a5a *src/fxlab/tz.py
    ba3e2ac8d43fbc311668f5709b5a7007ed17b6d979bca58c6d87d80556fd1139 *src/fxlab/strategies/common.py
    c7bd1f22ee21958d8c0f3309229f8d29dd5cb69ec5cb2ae15547c27b63a417cc *src/fxlab/strategies/s001_tsmom.py
    642d45ba394b4180dd3d273f9c373b303b4d043addd6b1538ac1e4e5dab20e1c *src/fxlab/strategies/s002_intraday_momentum.py
    9ca8577e38630f708c8cc3bbd1b69e30e0cac7b66557926b502d1bb070143b41 *src/fxlab/strategies/s003_fix_reversal.py
    4cb9d8bd86c53c3f82dc677caadc2c985ff8e847d5bcf5cbf942fb2d6a643b94 *src/fxlab/strategies/s004_month_end_hedging.py
    218c9b4d3d865d901d2f4c32652ea2260c3cdc3f7c212535bd304548a8dd16b0 *src/fxlab/strategies/s005_asian_range_breakout.py
    9b9be508b24d4128dcd23730013a5ff2456566592d6ddcec65d50bdc55b3cabe *src/fxlab/strategies/s006_asian_reversion.py
    66c4528253f6f9e82abcefd5a045668f0f71331c798bea4ee1858f2d1ca0544c *src/fxlab/strategies/s007_aud_nzd_relative_value.py
    4037878a3c7ad569dbff2e94b30effcae46a46871b7381f5eb5729f42a36b0b2 *src/fxlab/strategies/s008_xs_momentum.py
    31484061336d2c23b998608ed632064e7aafe3df259ea5fd87e80fdf705c7e26 *src/fxlab/strategies/s009_home_hours_segmentation.py
    f14671ac6aa1ab02a4b9ffc1a3128219f8d77e57375d27da7dfdfafcf40fc7d3 *src/fxlab/strategies/s010_round_number_rejection.py
    c1aa5bcbdd31e2087634f32b648d03a7c1a135f488e6152f44dd656dd2a03bee *src/run_batch.py
