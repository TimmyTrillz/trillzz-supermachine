# Batch 3 frozen experimental register: S017, FX liquidity-stress reversal (AUDUSD)

Frozen 2026-11-20 by claude-opus-5-5, BEFORE `src/batch3_event_study.py` was run. No AUDUSD (or any) forward return
had been computed for this hypothesis. Pre-freeze work was limited to the proxy distribution and event COUNTS
(`outputs/batch3/PRE_FREEZE_PROXY_CHECK.txt`, no returns), the unit tests, and a compile check.

**Disclosed pre-freeze change (counts only).** The first construction, the mean of per-pair z-scores, gave
5 independent events at z >= 2 (3 in 2023, 2 in 2024). The averaged z has sd < 1, so a "2-sigma" threshold was
effectively stricter than 2 sigma. The frozen construction z-scores the cross-pair MEAN instead: 10 independent
events (4 in 2023, 6 in 2024). The threshold was NOT lowered to raise the count.

**ID registered:** S017. Mechanism family: liquidity-provision premium conditional on market-wide stress (reversal
family; overlap with S006 disclosed).

| # | Item | Frozen choice |
|---|---|---|
| 1 | Primary stress proxy | Corwin-Schultz (2012) high-low estimator on consecutive M15 BID bars, broker hours 03:00-21:45, negatives set to 0, daily mean in bps (`fxlab/batch3_liquidity.py`). **It is a PROXY.** On bid-only data the estimator cannot contain a bid-ask component (its key assumption, highs at the ask and lows at the bid, fails), so it measures one-bar vs two-bar range behaviour (transient price noise), NOT spread, depth or institutional liquidity withdrawal |
| 2 | Shock threshold | z >= **2.0**, where z = (mean CS across reference pairs on day D - mean of the prior 60 valid days) / sd of those days; D excluded from its own baseline |
| 3 | Reference pairs | EURUSD, GBPUSD, NZDUSD (AUDUSD excluded so the signal is not mechanically its own price range). A day needs valid data for all three |
| 4 | Direction and timing | Shock day D = broker calendar day. Side = **opposite** to AUDUSD's day-D return (open of D's first bar to close of D's last bar); day-D return = 0 means no event. Decision bar = first printed AUDUSD bar from 00:45 to 02:30 broker on the next trading day; fill at the NEXT bar open (normally 01:00) |
| 5 | Horizon | **288 market-clock slots = 3 trading days** (engine v4/v5 clock exit; weekends skipped, holidays and outages counted) |
| 6 | Overlap | Shocks within 3 trading days after an accepted shock are ignored (one AUDUSD position at a time) |
| 7 | Frequency and minimum sample | Pre-freeze count: about 10 independent events (4 / 6). **Minimum for any acceptance: >= 20 independent events in total and >= 8 in each year.** If not met, the hypothesis cannot be accepted on 2023-24 data; sensitivity thresholds (1.5, 2.5) are descriptive only and cannot rescue it |
| 8 | Costs and financing | Engine v5: BASE (AUD spread 1.2 pips, x2 at 23:00-00:59, max with recorded, 0.1 entry slip, 0.3 stop slip, $0.07 commission) + **swap 0.5 pip/night**; STRESS (2.0 pips, x3, 0.3/1.0 slip, $0.10) + **1.0 pip/night**; BOUND = STRESS + **2.0 pips/night**. Swap is charged on both sides, triple on the Wed->Thu rollover. Weekend and stop gaps fill at the first observable open. Swap is never zero in any decision metric |
| 9 | Acceptance (ALL required) | **D1** sample (item 7). **D2** mean gross 3-day reversal > 0 in 2023 AND 2024. **D3** mean(event - its 5 matched controls) > 0 with month-block bootstrap 95% CI lower bound > 0 (10,000 reps, seed 20261121). **D4** shock mean > RV-shock benchmark mean AND > large-move benchmark mean, AND pooled-regression shock coefficient (controls: abs return/ATR, aligned prior-5-day return/ATR, RV stress z, Friday) has month-block 95% CI lower bound > 0. **D5** mean gross >= 2 x mean BASE all-in cost (spread + slippage + commission + swap) |
| 10 | Controls and placebos | **Matched controls:** for each event, the 5 nearest non-stress days (cs z < 1, not within +-3 trading days of any shock, same year, same Friday/non-Friday status) on standardised [abs day-D return/ATR20, prior-5-day return aligned with day-D direction/ATR20, AUD daily-return sd 20d/60d], with replacement. **Volatility-clustering benchmark:** identical rule on RV-stress days (realised variance, same z >= 2), excluding CS-shock days. **Large-move benchmark:** AUD abs day return >= 1.5 x ATR20, excluding CS-shock days. **Trend/momentum:** controlled through matching on the aligned prior-5-day return and the regression term. **Common-USD exposure:** USD-neutral residual reversal (AUD minus mean of the reference pairs, bps). **Lag placebo:** the same rule 5 trading days after each shock (if not itself stressed). **Descriptive:** recorded-broker-spread stress (SPR z >= 2); thresholds 1.5 and 2.5 |
| 11 | Inference | Independent events after declustering; time-blocked (calendar-month) bootstrap; results shown separately for 2023 and 2024 |
| 12 | Strategy (ONLY if D1-D5 all pass) | ONE configuration: S017 = the item-4/5 rule, stop min(1.5 x ATR20, 125 pips) [125 pips x $0.10 = $12.50 risk budget], target 3 x ATR20, 0.01 lot AUDUSD (notional about $575-705 < $1,000), engine v5. Gates: BASE all-in > 0 in 2023 and 2024; STRESS > 0. No parameter changes after results |
| 13 | Data limits | 2023-2024 only (2022 used for the 60-day baselines and ATR warm-up). No 2025-2026 data. No purchased data |

## Source hashes at freeze (SHA256)
    e4a48041348efeeaee93131dac19e419fc6c225130a3b41d593a6dc1f74df82d *src/fxlab/batch3_liquidity.py
    bed0f1f6074e8f943002d81a23da66ee94dd951e19747643dbd9852d4eb00eca *src/batch3_event_study.py
    58b14fa9db54b8b032f99963987422d6e23b29fa610f548651a868e552c58c07 *src/fxlab/engine_v5.py
    b19755ad7e3e13e041771dcfdb32a4c65debf36cd81b6bc0d2881fed079282a8 *src/fxlab/engine_v4.py
    836e760b663a65c2b085ea21ddae195e9feea891349a1101e693517e1e2e96df *src/fxlab/engine.py
    f843819f4718b13cf85de14f22fd2e5aaf12480a3066656d803c167b35b13d41 *src/fxlab/data.py
    4ab05481fa4408bd9b2bb639e5e87836024dbdfbe3680ff23d622a58771faf88 *src/fxlab/indicators.py
    ba3e2ac8d43fbc311668f5709b5a7007ed17b6d979bca58c6d87d80556fd1139 *src/fxlab/strategies/common.py
    8685a979ad8b10d0cf6f75ff16143380984035329e2b2044add18d8c417cf9e6 *tests/test_engine_v5_batch3.py
    9defc46020617880de1cff5eb3287da76395c41621369d2eae756e3ea0650cc0 *outputs/batch3/PRE_FREEZE_PROXY_CHECK.txt
