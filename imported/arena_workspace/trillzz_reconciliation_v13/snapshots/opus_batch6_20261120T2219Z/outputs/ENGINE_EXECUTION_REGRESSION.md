# Engine execution-cost regression (frozen strategies, diagnostic only)

**Run:** `python -I src/execution_regression_v11.py` → `outputs/v11/EXECUTION_REGRESSION.csv`, `execution_regression.json`.

**Setup:**
- Engine v6 trade paths, unconstrained, 0.01 lot, development data 2023-24, frozen signal files.
- **No engine, strategy or frozen file was changed.** The new cost models are subclasses in the script.
- **These results select nothing and promote nothing.** Every strategy keeps its status.

## Totals across the 12 frozen strategies (S008's invalid file excluded)
| Variant | Total realised $ | vs BASE |
|---|---|---|
| BASE (frozen: assumed spreads, max with recorded, rollover ×2, slip 0.1/0.3, $0.07 commission) | −2,030.55 | - |
| BASE spreads, **commission $7 per lot per side ($0.14 per 0.01 RT)** | −2,690.37 | **−659.82** |
| **OBS_MEDIAN** spreads (HistData 2023-24 by pair and broker hour), slip 0.1/0.3, $0.14 | −2,222.03 | −191.48 |
| OBS_P90 spreads, slip 0.1/0.3, $0.14 | −2,446.90 | −416.35 |
| OBS_MEDIAN, zero slippage, $0.14 | −2,095.33 | −64.78 |
| OBS_MEDIAN, slippage 0.5/1.5, $0.14 | −2,764.53 | −733.98 |
| STRESS (frozen) | −3,368.50 | −1,337.95 |
| ZERO cost (gross) | **+9.66** | +2,040.21 |
| BASE with the FIRST_AVAILABLE missing-bar policy (v4-style late fill) | −2,030.55 | 0.00 (no delayed entries occur in these files) |

## What this shows
1. **Before costs, the frozen strategies have essentially zero edge in total** (+$9.66 gross). Costs alone account for
   the losses. That confirms the earlier rejections; no edge is being hidden by pessimistic cost assumptions.
2. **Observed spreads are slightly cheaper than the BASE spread assumption.** Replacing BASE spreads with observed
   medians, at the same $0.14 commission, improves the total by $468 (−2,690 → −2,222).
3. **The commission basis is the largest single uncertainty.** Moving from $0.07 to $0.14 per round trip costs about
   $660 over two years across these trades.
4. **Slippage matters as much as spread.** Zero versus 0.5/1.5-pip slippage moves the total by $669.
5. **Missing-bar handling has no effect on these frozen files.** The fail-closed and late-fill policies give identical
   results; the clock-exit effects were already quantified in the v4 and v6 regressions.

## Per-strategy notes (EXECUTION_REGRESSION.csv)
- **S011 (RESEARCH ONLY):** $122.60 (BASE) → $117-121 under the observed-spread variants. Its status and the earlier
  findings (basket not executable under P0, mostly blocked under P1) are unchanged.
- **S008:** INVALID frozen file. Shown only for completeness.
- **All rejected strategies stay negative** under every realistic variant.
