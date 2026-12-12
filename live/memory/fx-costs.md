---
name: fx-costs
description: Shared FX cost model (fx_costs v3+) facts and sensitivity results; read before costing any FX trade
---
- Owner: Search A. Code /mnt/project-files/strategy-research/shared/costs/fx_costs.py. Old versions kept: fx_costs_v1_20261212.py, fx_costs_v2_20261212.py (sha 34c0ef84). Never edit in place without archiving.
- 2026-12-12 v3 (TB-EXEC-004): all tiers $14/lot round trip ($7 per side is the published Stellar Lite charge; v2 low used $7 RT by mistake). Pip value converted at trade time from costs/data/USD_PER_QUOTE_DAILY_2010_2024.csv (prior 21:00 UTC close) + USD_PER_QUOTE_DAILY_FORWARD.csv (written by forward_m15 / forward.py from forward bars; env FX_USDQ_FWD_CSV overrides). Fixed table = labelled fallback only. cost_breakdown() gives spread/slippage/stop extra/commission/signed swap with measured_proxy/estimated labels.
- Spread source is MetaQuotes-Demo = BROKER PROXY, not FundedNext (no account; FundedNext publishes no averages).
- v2's fixed conversion overstated non-USD-quote commission before 2022 (JPY true/v2 0.54-0.86). Sensitivity doc shared/costs/FX_COSTS_V3_SENSITIVITY_20261212.md: no verdict changed; low-tier H1 FX8 flag and F8 USDJPY lead vanish at $14; C10-C22 base shift <= 0.004 R. Nothing reopened (costs only rose).
- Engines that already convert at real prices (unaffected): B's HR sim (usd_per_px/conv), search_b8.usd_per_quote, lane A core for USDxxx. Lane A core EURGBP uses a fixed GBP rate (immaterial).
- Tests: shared/costs/test_fx_costs.py (12) + shared/test_challenge_sim.py; run `python -m pytest -q test_challenge_sim.py costs/test_fx_costs.py` from shared/ (105 pass at v3).
