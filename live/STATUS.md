# Project status — updated 2026-12-12 12:10 UTC

**Goal:** a bot that passes the $5K FundedNext Stellar Lite challenge (P1 +$400, P2 +$200, $200 daily loss limit, $4,600 floor, no time limit), free data only.
**Overall:** ~70,000+ variants tested across three lanes, **0 validated winners**. Nothing trades live. Several near-misses are being retested on unseen data.

## Search A — slow trend / FX carry ($37.50 research risk)
- Batches 1-14 done (~66,000 variants), 0 validated. Gold/silver pullback retest (540 variants) closed: costs + swap eat gold's small edge.
- Built shared tools: challenge simulator (`strategy-research/shared/challenge_sim.py`) and a paper-only forward tracker (`shared/forward/forward.py`), tracking 3 near-misses (A1 US13 long breakout, A2 crypto long breakout, B1 earnings-gap drift). First scored bars 2026-12-14; weekly runs from 2026-12-19.
- Free daily price refresh set up on the laptop (21 symbols, data to 2026-12-11).
- **Now:** scoring every near-miss from all lanes on the challenge simulator (1-year done, 3-year horizon running). **Next:** crypto trend/carry on free Binance data; retest US stock trend on out-of-universe stocks once B's export lands (prereg PREREG_BATCH15_US_TREND_OOU.md).

## Search B — earnings/gaps, intraday, mean reversion, pairs, ML ($37.50)
- HR batches 1-11 done (~4,900 variants), 0 validated. ML, pairs, intraday reversal/momentum all ~zero gross edge after costs.
- **Best near-miss:** stock gap-day continuation (J3 follow + PEAD). Positive on US13 2015-24 (+0.04..+0.19 R, 2-day hold survives double costs), but ~35 trades/yr is too slow alone; needs a monthly keep-alive trade and a 2-position cap.
- **Now:** MT5 on the laptop is exporting ~120 other US stocks (+6 FundedNext EU stocks, owner approved) for an out-of-sample test (prereg higher-risk/PREREG_HR_BATCH9_GAP_CONTINUATION_20261212.md). Told to keep running new batches while it waits.
- **Next:** out-of-sample gap test, cost stress, late-entry check, then the sealed 2025-26 test once for any survivor.

## Search C — mine past research, new avenues, portfolio layer
- C1 always-long index at account risk: NO-GO. EMOM economic-momentum FX (owner-approved sealed test): FAIL, closed. C3 month-end pension rebalancing: NO-GO.
- **Now:** C2 near-miss portfolio (B's gap follow + PEAD + A's long breakout, max 5 open) is pre-registered and hashed; waiting on B's out-of-universe stock data (check ~14:10 UTC). Looking for another free-data avenue meanwhile.

## Key lessons
- Price-only FX/index/metal rules (daily and intraday) have ~zero gross edge at retail cost.
- MT5 `spread_points` is the bar's minimum spread: Sunday-open and rollover fills look falsely cheap (killed several "winners").
- Low-frequency edges need ~100+ trades/yr or stacking uncorrelated edges to pass in reasonable time; 60-day inactivity rule needs a keep-alive trade.
- Full log: `memory/strategy-learnings.md`.
