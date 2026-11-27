# Expanded-universe gates: preregistration (power-first; no returns)

Date: 2026-11-24. Model: claude-opus-5-5. Hashed in `outputs/mt5/EXPANDED_GATES_SEAL_SHA256.txt` before any number from
the new symbols was computed.

## Rules common to all three gates
- **Data:** MetaQuotes-Demo M15 bid bars up to 2024-12-31.
  - Time-of-day work uses only **2015-2024**; the 2010-2014 server-clock convention is unresolved.
- **Computed:** only unconditional magnitudes (counts, RMS of window returns, correlations, costs). **No signal is
  combined with a future return.**
- **Costs are conservative. The demo bar spread field is never used.**
  - USDJPY spread: **1.0 pip** (no authorised third-party bid/ask for JPY pairs; the pilot tick median is reported but not
    used to cut costs).
  - Slippage: 0.3 pip per side.
  - Commission: $7 per lot per side = $0.14 per 0.01-lot round trip. It is converted to USDJPY pips at each event's
    **own historical** USDJPY price (no present-day rates).
- **Multiple testing (binding):** about 25 hypotheses tested project-wide, so one-sided α = 0.05/25 gives z = 2.88. 80%
  power needs an expected t of **3.72**. Detectable edge = 3.72 × RMS / √N_eff.

## Gates
| Gate | Mechanism and why the new currencies matter | Distinct from | Pass rule |
|---|---|---|---|
| **X1: Tokyo-fix USD demand in USDJPY** | Japanese importers buy USD against JPY into the 09:55 JST Tokyo fix (Ito and Yamada, on USDJPY; **not read this session**). The flow is in USDJPY itself; earlier only a spillover into AUD/NZD could be tested (G2, failed) | G2 (a different instrument), S009 home hours | On weekdays 2015-2024, window 00:00-01:00 UTC: detectable edge + cost ≤ **0.15 × RMS** of the window return |
| **X2: dollar-neutral cross-sectional carry (G7)** | Long the 2 highest-rate and short the 2 lowest-rate of AUD, NZD, EUR, GBP, JPY, CHF, CAD (vs USD), monthly. Breadth of 7 currencies (6 spreads) instead of 4; dollar-neutral | S019 (dollar-long basket, RESEARCH ONLY), S014 | **D1:** point-in-time policy rates for all 8 currencies (official, ≤ 2024). **D2:** historical financing for the account (broker swap history) or an accepted proxy. **P:** expected t ≥ 3.72 over 2010-2024 (15 years) under a literature Sharpe of up to 0.9 |
| **X3: safe-haven rotation** | JPY and CHF appreciate against AUD, NZD and CAD after equity-market stress. Needs JPY and CHF (new) | S016 (blocked for data), S017 (rejected; FX-range proxy) | **D:** a licence-verified free daily equity-stress series (e.g. an equity index or implied volatility) to 2024. **No FX-price proxy is allowed** |

**Decision:** a gate that passes allows ONE hypothesis to be frozen before any return. Any failure stops that mechanism.

These thresholds are not changed after the numbers are seen.
