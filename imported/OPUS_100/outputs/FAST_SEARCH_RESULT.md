# Final fast-strategy search: GATE RESULT (2026-11-27). Both ideas FAIL; nothing is tested

- **Rules:** gate-first, unconditional quantities only. Data: MT5 M15 for 2010–2014 and 2023–2024. **2015–2022 was not read** (asserted in code).
- **M = 129, so K = 4.20.**
- **Code and numbers:** `outputs/code/fast_gate.py`, `fast_gate_results.json`.

## Which ideas qualified
The registry's open, short-horizon, data-available mechanisms that could give 20+ trades a month:
- **M14:** a move in one USD pair catches up in a correlated pair.
- **M27:** the weekend gap partly reverses.

**M12 (FOMC days)** is open but has only about 8 events a year, so it was dropped. Everything else is closed or blocked by missing data.

## Citations actually read this session (abstract pages)
- **M14:** Basnarkov, Stojkoski, Utkovski & Kocarev (2019), *Lead-lag Relationships in Foreign Exchange Markets* (arXiv:1906.10388; Physica A 2020). On one-minute data, "for most pairs of exchange rates lagged effects are absent". Stock indices lead; no cost or tradability analysis. **Weak support for currency-to-currency lead-lag.**
- **M27:** Dao, McGroarty & Urquhart (2016), *Weekend overreaction (and subsequent reversal) in spot FX rates*, J. Multinational Financial Management 37–38. Large Friday-close to Monday-open gaps reverse during the following week, "robust to transaction costs and interest rates", and the result holds out of sample. The threshold, holding period and sample size are not in the abstract; the full text is paywalled.

## Gate numbers
| | M14 lead-lag (hold 1 hour) | M27 weekend gap (top-quartile gaps, Monday open → Tuesday close) |
|---|---|---|
| Events per month, all pairs | **102.7** ✓ | **8.7** ✗ (needs ≥ 20) |
| Typical move over the hold (RMS) | 12–24 pips | 67–124 pips |
| FundedNext cost (C14 + spread + 0.6 slippage) as a share of the move | **median 0.21** (up to 0.29) | 0.04 |
| Required per-trade Sharpe (K / √N_eff) | 0.064 | 0.236 |
| **Required + cost (must be ≤ 0.15)** | **0.27: FAIL** | **0.27: FAIL** |
| Gross edge needed per trade for a 2-month pass (≥ 0.1 R net) | about 0.31 R before costs; the paper says the effect is mostly absent | not reachable: too few trades |

**Disclosed assumptions:**
- M14's breadth is assumed to halve for same-bar events across pairs.
- M27's breadth uses m_eff 3.5, measured on same-weekend moves.
- Costs use the C14 pip equivalent for every pair.

## Verdict
**FAIL (both), recorded as closed for these horizons.**
- **M14:** cost eats about a fifth of a 1-hour move, and the literature says the effect between currencies is mostly absent.
- **M27:** its costs are fine and the paper is positive, but large gaps are too rare: about 9 a month across 8 pairs. That is too few to prove it, and far too few for a 2-month pass.

**No pre-registration was written; no test was run.**

## What this means for the 2-month goal
- **The search found nothing:** no open, data-available fast mechanism in the four projects' registry can meet the 2-month bar on this account under FundedNext's costs.
- **What remains needs data we don't have:** the open fast ideas are blocked by missing data (order flow, options, news sentiment, tick spreads), and those are mostly paid sources.
- **Honest conclusion:** **a 1–2-month pass is not achievable with an honest, evidence-based bot here.** The realistic path is the slow edges, CVM live on demo plus edge #2 as an override result, and a long time horizon. A fast pass would need either a much stronger edge from data we don't have, or luck.
