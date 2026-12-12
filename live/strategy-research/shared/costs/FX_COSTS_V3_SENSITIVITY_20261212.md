# fx_costs v3: which past decisions are sensitive (TB-EXEC-004, Search A items 1-6)
2026-12-12. Code: shared/costs/fx_costs.py (v3). Archived: fx_costs_v2_20261212.py (sha 34c0ef84), fx_costs_v1_20261212.py.
Evidence files: shared/costs/sensitivity_v3/ (scripts + CSVs). Tests: 12 cost tests + 31 simulator tests = 105 pytest items, all pass.

## What changed
1. **Low-tier commission** $7 round trip -> **$14 round trip** ($7 per lot per side, as published on FundedNext's general rules
   symbols page). All three tiers now carry the same commission. Low tier = best raw spread + $14 RT, 0 slippage.
2. **Timestamp pip-value conversion.** Commission in pips and swap price now use the quote currency's USD rate at the trade time
   (prior 21:00 UTC close; table data/USD_PER_QUOTE_DAILY_2010_2024.csv built from pre-2025 MT5 M15 data; forward dates from
   data/USD_PER_QUOTE_DAILY_FORWARD.csv, written by the forward runners from the forward bars). Fixed v2 table only outside data,
   labelled `conv_source=fixed_fallback`.
3. **cost_breakdown()** returns spread / slippage / stop extra / commission / signed swap separately with source labels
   (`measured_proxy` only when tick-derived; else `estimated`). round_trip_pips() = their sum.
4. **Measurement source (item 8):** every spread number is from **MetaQuotes-Demo, a broker proxy, not FundedNext**. FundedNext
   publishes raw spreads "from 0.0" and $7/side but no averages; its live costs are not observable without an account.

## How big the conversion error was (true / v2 commission in pips, yearly mean)
v2 used USDJPY 140, USDCHF 0.90, USDCAD 1.35, GBPUSD 1.26, AUDUSD 0.67, NZDUSD 0.61 for all years.
| quote ccy | 2010-14 | 2015-21 | 2022-24 | full range |
|---|---|---|---|---|
| JPY | 0.57-0.76 | 0.76-0.86 | 0.94-1.08 | 0.54-1.15 |
| AUD | 0.65-0.75 | 0.87-0.97 | 0.97-1.02 | 0.61-1.17 |
| GBP | 0.77-0.82 | 0.83-0.99 | 0.99-1.02 | 0.73-1.18 |
| CAD | 0.73-0.82 | 0.93-0.99 | 0.96-1.02 | 0.70-1.08 |
| NZD | 0.74-0.85 | 0.86-0.94 | 0.96-1.01 | 0.69-1.10 |
| CHF | 0.99-1.16 | 1.02-1.10 | 0.98-1.06 | 0.80-1.29 |
So v2 mostly **overstated** commission for non-USD-quote pairs before 2022 (by up to ~0.9 pip on a 1.4-2.0 pip charge for yen pairs
in 2011-12). That direction can only make a past NO-GO look worse than it was, so the check that matters is whether any NO-GO flips.

## Decision-by-decision sensitivity
| Decision | Cost path used | Sensitive to | Re-checked | Verdict change |
|---|---|---|---|---|
| HR F7/F8/F10/H1/H3 FX reprice (107 variants, B's code) | B's engine; commission in USD, converted with real prices | Low tier only | Yes: exact reproduction (diff 1e-16), then +$7/lot | None at base/stress. At low, the H1 FX8 z4 follow "low flag" disappears (V -0.015 R, t -0.8). F8 USDJPY ORB low lead shrinks to D t 0.0-1.0, V t 0.0-1.7: under v3 it would **not** have qualified as a lead. Batch 19 closed it anyway (negative on unused 2010-14). |
| Batch 19 USDJPY ORB (unused 2010-14) | B's engine, real-price USD commission | Low tier only (not used in verdict) | Reasoned | None (NO-GO at base and stress) |
| Batch 17 FX cross-sectional reprice | lane A core; USDxxx commission from real price | Low tier | Reasoned: every variant was already V < 0 at $7 RT; more cost cannot flip it | None |
| Batch 18 FX CTA portfolio | own cost fraction, not fx_costs | No | n/a | None (gross ~0) |
| Lane A core engine batches 1-13 | USDxxx real price; **EURGBP fixed GBP 1.27** | Conversion, EURGBP only | Reasoned: error <= 0.4 pip on 50+ pip daily stops (< 0.01 R) | None |
| Batch 8 crosses (XFX10) | already timestamp conversion (search_b8.usd_per_quote) | No | n/a | None |
| Thread C C10-C22 shared-cost reprice | fx_costs v1 (flat 1.4 pips) | Conversion + low tier | Yes: all 12 rerun with v2 and v3, all tiers | None. Base mean R moves by at most 0.004 R; low drops 0.007-0.025 R. Best (C22 US500-lead contrarian) base 0.110 -> 0.113 R. |
| Forward tracker (AFX1, C12/C20/C22, B23/B24/B22) | fx_costs comm/swap + fixed cross sizing | Conversion | Code updated to v3 (timestamp sizing of crosses) | No forward bar scored yet, nothing to change |
| FX_COST_REVIEW_20261212 low column | v2 low | Low tier | Superseded: low RT EURUSD = 0.1 spread + 1.4 commission = 1.5 pips (was 0.8) | Text note added |
| B's FX batches fx16-fx27 | B's own engine (real-price conversion per B) | Not shared cost model | Not covered: no shared trade-level ledgers | Flag to B |

## Reopened experiments (item 6)
Only the two low-tier "leads" were materially affected, and both now read weaker; no experiment that used to fail would pass.
Nothing is reopened for re-search: reopening a closed NO-GO because costs went **up** has no justification. The F8 USDJPY lead is
recorded as "would not have qualified under v3"; batch 19's out-of-sample NO-GO stands. No holdout was touched.
