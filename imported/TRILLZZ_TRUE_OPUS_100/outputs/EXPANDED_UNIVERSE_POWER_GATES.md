# Expanded-universe power gates: final results

Date: 2026-11-26. Model: claude-opus-5-5. Rules frozen in `outputs/mt5/EXPANDED_GATES_PREREGISTRATION.md`, sealed
`8134f2b8…` on 2026-11-24 before any new-symbol number was computed. The script
(`src/mt5_expanded_gates.py`) refuses to run if the hash differs. Unconditional quantities only: **the mean window
return was not computed**.

| Gate | Verdict | Needed | Allowed | Reason |
|---|---|---|---|---|
| X1 Tokyo-fix USD demand (USDJPY, 00:00-01:00 UTC, weekdays 2015-2024) | **FAIL** | 4.46 pips | 2.41 pips | Cost alone (3.28) exceeds the allowance |
| X2 Dollar-neutral G7 carry | **FAIL (data)** | historical financing series | none exists | No broker swap history; present-day swap snapshot only. Literature-Sharpe power also short (t 3.49 < 3.72) |
| X3 Safe-haven rotation | **FAIL (data)** | licensed daily equity-stress series | none found | FX-price proxies not allowed by the frozen rule |

## X1 arithmetic
- Windows: **2,586** weekdays with both the 00:00 and 00:45 UTC bars present.
- RMS of the 1-hour window return: **16.08 pips**. Allowance = 0.15 × RMS = **2.41 pips**.
- Detectable edge = 3.72 × 16.08 / √2,586 = **1.18 pips**.
- Cost = 1.0 spread + 0.6 slippage + 1.68 commission (each event's own USDJPY price) = **3.28 pips**.
- Needed = 1.18 + 3.28 = **4.46 pips**, against 2.41 allowed. Required per-trade Sharpe 0.277 > 0.15.

## Robustness (information only; the frozen verdict is not changed)
- With **zero** commission: 2.78 pips needed vs 2.41, still FAIL.
- Pilot ticks in the same window (13-17 May 2024) show a median spread of 0.9 pips, close to the frozen 1.0. A cheaper spread would not rescue the gate.

## Decision
- No expanded-universe hypothesis passes, so **nothing is frozen or backtested** and no strategy is built.
- EURJPY was planned only if a gate passed. It was **not** added.
- Together with G2 (AUD/NZD), the Tokyo-fix mechanism is now closed: it is too small relative to retail costs in a
  1-hour window.
