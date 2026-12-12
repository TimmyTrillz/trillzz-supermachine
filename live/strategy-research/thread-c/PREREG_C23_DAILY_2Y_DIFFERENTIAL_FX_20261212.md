# C23: daily 2-year yield-differential momentum into FX (pre-registered 2026-12-12, BEFORE the yield data exists)
Register item X18 (DATA_LIMITED): the market-implied, daily version of rate-differential dynamics. C18 used monthly OECD
3-month rates with a 2-month lag; prior-project M20 used policy-rate changes. Neither used daily 2-year yields.
Mechanism: 2-year yields price the expected policy path; FX real-money hedgers and reserve managers rebalance to changes in
expected rate differentials over days to weeks (slow-moving capital), so a widening differential may keep supporting the
currency after the yield move.
Data (being downloaded on the laptop from official sources: US Treasury, Bundesbank, BoE, MOF Japan, BoC Valet, RBA, SNB;
trimmed to <= 2024-12-31): data/yields2y_20261212/yields2y_daily_2009_2024.csv. Pairs used only if both yields exist:
EURUSD (DE-US), GBPUSD (GB-US), AUDUSD (AU-US), USDJPY (US-JP), USDCAD (US-CA), USDCHF (US-CH). Point in time: a signal for
trade day d uses yields dated <= d-1 (all those closes precede 07:00 UTC on d).
Signal: diff = foreign 2y - US 2y (for USDxxx the foreign currency is the quote; direction mapped so that a rising foreign
differential means buying the foreign currency). delta = diff[d-1] - diff[d-1-N], N = 5 or 20 trading days.
Direction: mom (buy the currency whose differential widened) or rev (control). Filter: none, or |delta| >= trailing
250-day std of delta.
Holding: H1 = enter every weekday 07:00 UTC, exit 19:45 UTC same day; H5 = enter Monday 07:00, exit Friday 19:45 (signal
through the prior Friday). Stop 1.0 x ATR20 (H1) or 1.5 x ATR20 (H5). One position per pair.
Variants: 2 N x 2 direction x 2 filter x 2 holding = 16, pooled over available pairs. Holm over 16.
D 2010-2017, V 2018-2024, 2025+ sealed. Costs: C18 engine (0.5 pip/night) AND the shared fx_costs model; both must pass.
Gates as C10. If fewer than 4 pairs have data, the test runs on what exists and says so.
