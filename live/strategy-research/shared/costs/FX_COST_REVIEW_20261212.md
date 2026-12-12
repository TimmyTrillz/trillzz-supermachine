> **v3 correction (2026-12-12, TB-EXEC-004):** the 'low' tier in this review used $7 per lot round trip. The published Stellar Lite
> charge is $7 per side = $14 round trip, so low is now best spread + $14 RT (EURUSD 1.5 pips, not 0.8). Every 'low' column below
> is optimistic by ~0.7 pip (EURUSD) per trade. Effect on verdicts and the leads: FX_COSTS_V3_SENSITIVITY_20261212.md. Base and
> stress figures are unchanged apart from timestamp pip-value conversion (<= 0.004 R in the checks run).

# FX cost review: are 3-4 pip costs too high for FundedNext majors? (Search A, 2026-12-12)

## Evidence
- FundedNext Stellar Lite: raw spreads "from 0.0 pips", commission $7 on Forex, "charged per side" (fundednext.com general rules,
  symbols and conditions). No published average spreads. So commission = $14 per lot round trip = 1.4 pips on EURUSD (it is
  1.4 pips round trip, not 0.7; 0.7 is one side). On USDJPY it is ~2.1 pips, USDCAD ~1.9 (pip value below $10).
- Measured raw/ECN spreads (compareforexbrokers.com, 12 brokers, six-major average, H1 sampling): 0.22-0.94 pip.
- MetaQuotes-Demo M15 2022-24 bar-minimum spreads: ~0 on majors in normal hours (useless as a level); rollover 21-22 UTC and
  week open widen by +0.7 (EURUSD) to +4 pips (GBPNZD).

## Best-estimate table (shared/costs/fx_costs.py v2, FX_COST_TABLE_V2.csv), round trip in pips, 4-hour London trade, no swap
| Pair | Low RT (London) | Base RT (London) | Stress RT (London, = old table) | Base RT entering at rollover |
|---|---|---|---|---|
| EURUSD | 0.8 | 1.9 | 3.35 | 2.25 |
| GBPUSD | 1.0 | 2.2 | 3.75 | 2.95 |
| AUDUSD | 0.9 | 2.1 | 3.9 | 2.7 |
| NZDUSD | 1.1 | 2.4 | 4.15 | 3.0 |
| USDJPY | 1.18 | 2.56 | 3.96 | 3.26 |
| USDCAD | 1.25 | 2.69 | 4.19 | 3.24 |
| USDCHF | 0.93 | 2.06 | 4.46 | 3.31 |
| EURGBP | 0.86 | 1.91 | 4.21 | 2.61 |
| EURJPY | 1.48 | 2.96 | 5.16 | 3.96 |
| GBPJPY | 1.78 | 3.36 | 5.96 | 5.51 |
| AUDJPY | 1.48 | 3.06 | 5.91 | 4.01 |
| EURAUD | 1.64 | 3.29 | 7.19 | 4.89 |
| EURCHF | 1.13 | 2.36 | 4.36 | 3.61 |
| CADJPY | 1.73 | 3.41 | 5.06 | 4.46 |
| AUDNZD | 1.85 | 3.7 | 7.0 | 4.95 |
| GBPAUD | 1.94 | 3.69 | 7.79 | 5.74 |
| GBPCAD | 1.92 | 3.57 | 6.54 | 5.49 |
| GBPNZD | 2.75 | 5.0 | 10.15 | 7.25 |

Base = mid raw spread + $7/side + 0.1 pip/side slippage. Low = best raw level + $7 round trip + no slippage. Stress = old project table.
So the old 3-4 pip assumption was the STRESS case; the best estimate for EURUSD is ~1.9 pips, and ~0.8 pips is the floor.
Swap (new): signed, rate-based, per 21:00 UTC rollover, x3 Wednesday, markup 0.5/1.0/2.0% (low/base/stress).

## Reprice of every FX near-miss available with trade-level code
Method: Search B's own HR code re-run with costs patched to each tier (search/reprice_hr_fx.py; B's files untouched). The stress
tier reproduces B's original ledgers exactly (107/107 variants within 0.01 R), so the harness is validated.
Near-miss = old-cost D and V mean R > -0.06 R, n D >= 60; plus ALL 1,152 F8 FX variants (tight stops, where costs matter most).

Family | Variants | Median V mean R old / base / low | Revived at base? | Revived at low?
---|---|---|---|---
F7 time of day (FX) | 78 | -0.052 / -0.032 / -0.010 | 0 | 0 (best D t 1.6)
F8 opening-range breakout (all FX) | 1,152 | -0.298 / -0.240 / -0.176 | 0 | 0 (no D t >= 2)
F10 Sunday-gap fade | 13 | +0.060 / +0.083 / +0.108 | excluded: week-open spread ARTEFACT (bar-minimum spread; delayed entry = 0) | excluded
H1 hourly overreaction (FX8, XFX10) | 4 | -0.056 / -0.024 / +0.006 | 0 | 1 (FX8 follow hold2: D t 2.3 but V +0.004 R, t 0.2 = zero)
H3 prior-close breakout (XFX10) | 5 | -0.056 / -0.047 / -0.035 | 0 | 0
Lane A batch 17 weekly FX factors | 30 | V -0.056..-0.027 / -0.037..-0.015 / -0.030..-0.008 | 0 | 0
Search C C10-C22 (C's own reprice) | | +0.01..+0.03 R | 0 | 0

Verdict: realistic costs are ~40-75% lower than what lanes assumed, and they lift intraday results by +0.01..+0.06 R, but
NO FX near-miss turns into a candidate: the gross edges are about zero, not +0.5..1.5 pips. Lead only (not a pass): F8 USDJPY
long opening-range breakouts are positive in both periods at the low tier (V +0.06..+0.10 R, t 1.9-2.6) but D t < 2 and base V t
<= 1.35; USDJPY rose strongly in 2022-24 (drift risk).
Not covered here (no trade-level ledgers in the shared folder): B's FX batches 8 (J1/J2/J4) and fx16-fx23; B can re-cost
them with fx_costs or reprice_hr_fx.py. Holdout untouched (all data <= 2024-12-31).
