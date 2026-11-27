# Realistic-edge timeline under ACCOUNT_C v6, $5k (2026-11-27)

- **Status:** maths only. **No market data and no strategy returns** were used.
- **Code:** `outputs/code/v6_requirements.py` part 3 (10,000 runs per cell, fixed seed). **Data:** `v6_requirements.json` → `realistic`.
- **Setup:**
  - **Net edge:** in standard deviations (SD) per trade, after costs.
  - **Exits:** each trade wins the take-profit or loses 1R.
  - **Phases:** +8% then +4%.
  - **Fail line:** v6's own 6% stop.
  - **Risk sizes:** 0.8% (the v6 maximum) and 0.4% (allowed, since v6 sets maximums, not minimums).

## Key rows (pass / fail by that month)
| Risk/trade | Net edge (SD) | Trades/mo | Exit | 6 months | 12 months | 24 months |
|---|---|---|---|---|---|---|
| 0.8% | 0.03 | 4 | 4R | 13% / 42% | 25% / 62% | 30% / **69% fail** |
| 0.8% | 0.05 | 8 | 1R | 6% / 17% | 25% / 33% | 44% / 46% |
| 0.8% | 0.10 | 20 | 1R | 51% / 23% | 70% / 28% | 72% / 28% |
| 0.4% | 0.05 | 20 | 1R | 3% / 7% | 19% / 15% | 51% / 26% |
| 0.4% | 0.08 | 20 | 1R | 5% / 4% | 33% / 8% | **72% / 14%** |
| **0.4%** | **0.10** | **20** | **1R** | 8% / 3% | 45% / 6% | **83% / 9%** ← best |
| 0.4% | 0.10 | 20 | 2R | 30% / 10% | 67% / 17% | 80% / 19% |

## What it says
1. **Small edges:** with a realistic small edge (0.03–0.05 SD) and few trades (4–8 a month), the account fails **as often as or more often than it passes**, even over 2 years. A 4R exit makes this worse.
2. **The best realistic recipe:**
   - about 20 trades a month;
   - a net edge of about 0.08–0.10 SD;
   - **0.4% risk per trade** and a **1R take-profit**.
   - **Result:** about **72–83% pass within 24 months**, with a 9–14% fail risk. The typical pass comes in **12–24 months**, not 1–2.
3. **Half risk beats full risk** at realistic edges. It is slower, but it fails far less often, and FundedNext Stellar Lite has no time limit.
4. **Fair comparison:** CVM is about 0.03–0.05 SD at about 3 trades a month, which is why its median time to pass is years.
