# Development gate: is there an untested strategy fast enough for v6? (2026-11-27)

- **Status:** power-first gate, unconditional quantities only. **No strategy returns were computed.** **Nothing was sealed** because no candidate qualifies.
- **Inputs:** `V6_REQUIREMENTS.md`, `v6_power_check.json` (code: `outputs/code/v6_power_check.py`), and the shared registry (read-only).

## 1. The bar (from V6_REQUIREMENTS.md)
- **Trade rate:** at least 20 trades a month.
- **Edge:** a net edge of at least ~0.20 SD per trade.

## 2. Registry check (read-only; 56 mechanisms in the registry plus this workspace's 36 hypotheses)
| Status | Mechanisms | Fits 20+ trades/month? |
|---|---|---|
| **Closed / do not retest (37)** | almost every short-horizon idea: session momentum/breakouts, reversals (M25, M26, M28, M45, M52, M53, M58), fixes/month-end, lead-lag (all M14 tests closed), weekend gap (M27, power gate failed twice), news, trend pullbacks, seasonality, ML wrappers | not allowed |
| Open: M12 FOMC pre-announcement | about 8 events a year | **no** |
| Open: M19 carry, M38 value | monthly, already inside CVM | **no** (about 3 trades a month) |
| Open: M01 multi-week momentum | weekly/monthly | **no** |
| Open: M23 risk-off shock, M30 COT crowding | rare events (1–42 trades in tests) | **no** |
| Blocked by data (11): M06, M31, M33, M34, M36, M37, M54–M57, M60 | need paid or unavailable data (order flow, options, consensus, ticks, news) | not allowed (no paid data) |

**Result:** no open, data-ready mechanism produces 20+ trades a month.

## 3. Power check at that trade rate
- **Setup:** the 5 main pairs, 2010–2024, M = 92, K = 4.11.
- **Generosity:** N_eff is set equal to N trades, the most generous case.

| Hold | RMS (EURUSD) | Cost / RMS (5-pair average) | Power gate (MDE + cost ≤ 0.15 RMS) at 20/mo | Gross edge the account needs | Within realistic 0.15 ceiling? |
|---|---|---|---|---|---|
| 1 hour | 13 pips | 0.27 | **FAIL** (costs too large) | 0.47 RMS | no |
| 4 hours | 26 pips | 0.14 | **FAIL** | 0.34 RMS | no |
| 1 day | 63 pips | 0.055 | pass | **0.26 RMS** | **no** |
| 5 days | 140 pips | 0.025 | pass (but 20/month × 5 days = about 5 open at once, more than v6's 2.8% danger allows at 0.8% each) | 0.23 RMS | no |

- **Holds under a day:** cost alone fails the power check.
- **Holds of a day or more:** the test could detect an edge, but the account needs an edge of **0.23–0.26 RMS per trade**. That is about **1.5–1.7× the strongest edge a real market flow realistically gives** (0.15).

## Verdict
- **No candidate qualifies.**
  - No open mechanism trades often enough.
  - At any holding time, the edge needed to pass FundedNext in ≤ 6 months under v6 is above the realistic ceiling.
- **Per the prompt:** "If none can pass the power check, say so plainly and stop." Nothing is preregistered or sealed.
- **What would change it** (owner decisions or new evidence, not tweaks):
  1. **A longer goal** (for example a pass within 12–24 months): a smaller edge would then be enough. The next prompt computes this.
  2. **New, untested mechanisms** taken from published research (new IDs M61+) at daily horizons, each with its own gate.
  3. **A 1R–2R exit instead of 4R:** this raises the pass odds at any given edge. Each strategy fixes its exit in its preregistration.
