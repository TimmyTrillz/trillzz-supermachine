---
name: trillzz-costs
description: Single source of truth for TRILLZZ FX trading costs and clocks - commission (C14), spreads, slippage, swaps, triple-swap day, pip values, the MetaQuotes-Demo / HistData server clock and DST conventions. Use whenever a TRILLZZ backtest, gate, power calculation or P&L number needs a cost or a timestamp conversion, or when results from different projects are compared.
---

# TRILLZZ costs and clocks

Use these numbers. If a script hard-codes something different, flag it; never quietly pick the cheaper one.

## Commission
- **C14 (default): $7 per 1.00 lot per side = $0.14 per 0.01-lot round trip.** FundedNext Stellar Lite forex
  (official "per side" page + 2026 rate table). Evidence: `TRILLZZ_SHARED_REGISTRY/BROKER_COMMISSION_EVIDENCE.md`.
- C10 ($0.10 RT) = 1-Step / 2-Step accounts. C07 ($0.07 RT) is the OLD understated engine default
  (`src/fxlab/engine.py` `commission_usd_rt=0.07`): results using it are ~0.7 pip/trade too optimistic.
- The MT5 demo shows no commission (no deals): "commission UNKNOWN" on the demo, use C14 for research.
- In pips at 0.01 lot: USD-quote pairs 1 pip = $0.10, so C14 = 1.4 pips. USDJPY: convert at each event's own
  historical price (1 pip = 10 JPY = 10/P USD).

## Spread (conservative, `config/broker_specs_v2/E_conservative_assumptions.csv`)
| Pair | Typical | Rollover (x2) |
|---|---|---|
| EURUSD | 1.0 | 2.0 |
| AUDUSD | 1.2 | 2.4 |
| GBPUSD | 1.4 | 2.8 |
| NZDUSD | 1.6 | 3.2 |
| USDJPY | 1.0 (no authorised bid/ask source) | 2.0 |
- **Never use the bar `spread`/`spread_points` field** (MqlRates.spread is often 0). Zero spread is not zero cost.
- Research view = most adverse of the available categories (`src/fxlab/broker_spec_v2.py`, view `research`).

## Slippage
Base 0.3 pip per side (0.6 round trip); stops 1.0 pip in stress. Stress scenario also uses rollover spread x3.

## Swaps (owner demo, MetaQuotes-Demo, screenshots 2026-11-21; units = POINTS, 10 points = 1 pip)
| Pair | Long | Short |
|---|---|---|
| AUDUSD | +6.3 | -14.8 |
| EURUSD | -0.7 | -1.0 |
| GBPUSD | -0.2 | -2.2 |
| NZDUSD | +2.8 | -6.7 |
Source: `config/broker_specs_v2/C_owner_demo_screenshots_20261121.csv`. Demo swaps change over time; re-export with
`trillzz-mt5` SpecExport before relying on them.
Triple swap on **Wednesday** (Mon1 Tue1 Wed3 Thu1 Fri1). FundedNext publishes no swap history: any multi-week hold
needs swaps modelled explicitly and stressed.

## Typical round-trip all-in (0.01 lot, USD-quote): about 3.1 pips base / 4.8 pips stress.

## Clocks
- **MetaQuotes-Demo server = UTC+2 winter / UTC+3 summer on EU DST dates, verified 2015-2024.** 2010-2014 is
  unverified: no time-of-day work before 2015. Convert with `src/fxlab/tz.py` (`to_utc`, `broker_offset_hours`).
- Project `DATA/` candles are byte-identical to MetaQuotes-Demo M15.
- HistData: 2010-2018 files are **New York local (US DST)**, not the stated fixed EST; 2019-2024 follow EU DST dates
  (convention `HISTDATA_V12` in `src/fxlab/ticks.py`). Verify the clock per file before any intraday use.
- HistData 2011-13 spreads are synthetic/fixed; 2015-17 floating.

## Horizon rule of thumb (batch 7)
Cost is 23-39% of an hourly move's RMS but 1-3% of a weekly move. Prefer daily-to-monthly holds; anything intraday
must clear the `trillzz-gate` ceiling with C14 before it is worth a look.

## Cross-project comparability
Sonnet base results had no commission (its stress added $0.07): at C14 they are 0.7-1.4 pips/trade worse.
True Opus S001-S019 and Arena engine runs used C07 (0.7 pip/trade too cheap); True Opus G1-G3 and X1E used C14. Sonnet also ignored the
P0 notional cap. Never rank strategies across projects on net P&L without recomputing at C14.

## Gold (XAUUSD): two cost views (added 2026-11-27)
- **Sealed project view** (S-MT2, S-MT3 and M66 use it; keep it for consistency in sealed tests):
  - spread **2.92** (larger of the conservative assumption and a demo snapshot);
  - slippage 0.25 x spread per side;
  - $7 per lot per side;
  - so about **$4.52 per oz** round trip.
  - Very likely too pessimistic.
- **FundedNext view: UNVERIFIED.** The owner pasted a web/AI summary on 2026-11-27; it is not FundedNext's own page:
  - raw spread about 6-20 points ($0.06-0.20) in liquid hours, spiking to 38-50+ points around rollover and news;
  - commission **0.0016% of notional per side** (Stellar 1-Step/2-Step), **0.0018%** (Stellar Lite);
  - that is about $0.12-0.13 per oz round trip at a $3,650 price;
  - all-in about **$0.20-0.35 per oz** round trip in liquid hours, before slippage;
  - a swap-free account option is reportedly available.
- **Status:**
  - verify on the actual FundedNext MT5 symbol spec (Specification window) before using it for a sealed decision;
  - new gold gates should preregister BOTH views and state in advance which one decides.
- **Units:** 1 point = $0.01, contract 100 oz per lot, so 0.01 lot = 1 oz.
- **Second owner paste (2026-11-27), Stellar Lite 2-Step $5k Phase 1:** web/AI summary, still not FundedNext's page.
  - All-in XAUUSD about **$0.14-0.15 per oz** round trip in liquid hours (spread $0.006-0.02 + commission 0.0018%
    per side).
  - **Commodity leverage 1:25:** about 0.34 lots maximum on $5k.
  - **Rules:** target 8% ($400), daily loss 4% ($200) static, max loss 8% ($400) static, min 2 trading days per phase.
  - It agrees with the first paste.
- **Decision rule for gold gates until verified:**
  - use a **conservative realistic $0.35/oz** round trip (above both pastes, below the sealed $0.69 / $4.52);
  - report $0.15 and $0.69 as sensitivity.
