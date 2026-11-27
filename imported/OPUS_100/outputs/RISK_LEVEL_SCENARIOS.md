# Risk-level scenarios for CVM + edge #2 (DESCRIPTIVE ONLY), 2026-11-27

- **Inputs:** the sealed monthly P&L series, i.e. the CVM v5 account replay and the edge #2 locked replay.
- **Scaling:** risk is scaled ×L by scaling every position, so P&L scales ×L. Limits that would bind at higher L are ignored and listed instead.
- **Rules:** FundedNext Stellar Lite: +8% then +4%, fail at −8%.
  - **Checked monthly:** the 4% daily limit can't be checked on monthly data, so real fail rates would be **higher**.
  - **Profit:** EV uses gross profit; no profit split is on file.
- **Code and data:** `outputs/code/risk_level_scenarios.py`; numbers in `risk_level_scenarios.json`.
- **Owner's stated goal (2026-11-27):** everything combined should pass the challenge in **1–2 months at most**.

## Results ($25k; the $5k percentages are identical, and dollars ÷ 5)
| Risk | Limits broken | Period | Pass | **Fail** | **Pass within 2 months** | Median months to pass | Profit per year | EV per attempt |
|---|---|---|---|---|---|---|---|---|
| ×1 (v5) | none | 1976–2009 | 82% | 0% | **0%** | 62 | $530 | +$434 |
| ×1 | | **2010–2024** | **0%** | 2% | **0%** | — | $106 | −$3 |
| ×1.5 | v5 caps; **FundedNext funded 3% rule** (3.6%) | 1976–2009 | 85% | 4% | 0% | 41 | $795 | +$666 |
| ×1.5 | | 2010–2024 | 1% | **27%** | 0% | 49 | $158 | −$36 |
| ×2 | v5; FundedNext 3% (4.8%) | 1976–2009 | 79% | 13% | 0% | 29 | $1,060 | +$818 |
| ×2 | | 2010–2024 | 6% | **55%** | 0% | 41 | $211 | −$65 |
| ×3 | v5; FundedNext 3% (7.2%) | 1976–2009 | 67% | 28% | 0.5% | 15 | $1,590 | +$1,033 |
| ×3 | | 2010–2024 | 26% | **53%** | 0% | 21 | $317 | +$7 |

**With our own −6% stop instead of −8%,** fail shares are higher still (in the JSON).

## Plain-English answer
1. **No risk level passes within 2 months.** At every level, on both periods, the share passing within 2 months is about 0%. The best is 0.5%, at 3× risk on the old data.
2. **On recent data (2010–2024) no level is worth a challenge fee.** The expected value is negative at 1–2×, and roughly zero (+$7) at 3×. That 3× level fails more than half the time and breaks FundedNext's own 3% funded risk rule, so a funded account run that way would be cut back to 1% after its second breach.
3. **More risk makes it faster but not better.** It mostly turns slow passes into fast fails.
4. **To pass in 1–2 months with good odds, a strategy needs roughly Sharpe 3 or more at high risk** (WHAT_IT_TAKES.md). Our edges are about 0.5 historically and about 0.1–0.2 since 2010. That gap cannot be closed with settings; it needs a fundamentally stronger edge.
