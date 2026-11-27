# M67 dollar carry: power-first gate (2026-11-27)

- **Result: GATE FAIL.** No returns computed; nothing sealed. Code: `outputs/code/m67_power.py` (unconditional quantities only). Data: `m67_power.json`.
- **Registry check:**
  - **No dollar-carry entry.**
  - **Related but different:**
    - M19, cross-sectional carry (open; already inside CVM);
    - M20, rate-differential *change* drift (closed);
    - M48, USD-basket momentum (closed);
    - M58, weekly USD reversal (closed).
  - **ID:** M67 was claimed in LANES.md before use.
- **Mechanism** (Lustig, Roussanov & Verdelhan 2014, *Countercyclical currency risk premia*; **not read in full this session**):
  - **Signal:** when US short rates are below the average foreign rate, investors are paid a premium for holding foreign currencies against the USD.
  - **Why:** the dollar is a safe asset, and its risk premium rises when the US cuts rates in bad times.
  - **Trade:** one bet on the whole USD basket per month.

## Power and cost (M = 129, K = 4.20; basket of the 7 CVM currencies vs USD, monthly)
| Sample | Months | Basket RMS | Avg leg correlation | MDE | Cost / RMS | MDE + cost | Ceiling 0.15 | Published effect (Sharpe about 0.8 ⇒ 0.23 a month) |
|---|---|---|---|---|---|---|---|---|
| 1976–2024 | 588 | 2.13% | 0.46 | 0.173 | 0.003 | **0.177** | **FAIL** | 0.23 ≥ 0.177 (passes) |
| 2010–2024 | 180 | 2.12% | 0.53 | 0.313 | 0.003 | **0.317** | **FAIL** | 0.23 < 0.317 (fails) |

## Verdict
- **FAIL on power.** It is one dollar bet a month, so even 49 years (588 bets) can't separate a realistic edge from luck. MDE + cost is 0.177, above the 0.15 ceiling.
- **Costs are not the problem.** Cost/RMS is 0.003, but the strategy has too few independent bets.
- **Closed at this horizon. No rescue variants:** weekly rebalancing doesn't add information, because the rate signal changes slowly.
