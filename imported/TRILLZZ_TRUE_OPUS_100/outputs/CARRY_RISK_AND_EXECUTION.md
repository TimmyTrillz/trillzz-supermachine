# Carry risk and execution (P0 / P1, research only)

> **SUPERSEDED-v12:** SUPERSEDED (account-dollar figures only). This page's dollar figures (+$119/yr textbook carry, -$414 worst month, and other amounts scaled from equal-dollar % returns) applied equal-dollar returns to a fixed-lot book and are WRONG for a 0.01-lot account. Corrected fixed-lot figures (2000-2022, unstopped, NOT risk-compliant): theoretical +$75.04/yr; S1 +$24.58/yr; S3 -$66.09/yr; worst position -$511.79 (opened 30 Sep 2008, closed 31 Oct 2008). See CARRY_FINANCING_ERRATA_v2.md. The equal-dollar research % results, the gates and the classification S019 = RESEARCH ONLY are unchanged. Actual broker swaps remain UNKNOWN. Original bytes: outputs/archive_superseded_v12/.

**Sources:** `outputs/v10/carry_results.json` (`account_scaling_P1_4x0.01`, `stop_feasibility_pretest`,
`crash_episodes_cum_pct`). P1 is not approved for live use.

## 1. Can the frozen carry book be held at all?
| Policy | 4-leg basket at 0.01 lot (≈ $3,463 notional) | Verdict |
|---|---|---|
| P0 $1,000 | Exceeds the ceiling. Holding only AUD or NZD would mean **selecting currencies**, which the register forbids (and those are exactly the previously exposed pairs) | **Not executable** |
| P1 $5,000 | Fits the notional. Margin $115 at 1:30. Planned stop risk must be ≤ $25 for the basket, so about 55 pips per leg | Executable only with tight stops (next row) |

## 2. The risk budget would turn carry into a different strategy
Carry is a month-long exposure; the stop budget allows only small adverse moves. On the 2000-2022 daily-close paths:
- **55-pip stops** (4-leg basket within $25): **70%** of leg-months would be stopped out.
- **113-pip stops** (single leg at $12.50): **56%** would be stopped out.

Daily closes understate intraday hits, so the true shares are higher. A stopped carry book is no longer the tested
strategy. Its returns would be a different, untested, stop-driven pattern. **The diagnostic results therefore do not
describe anything executable under the internal risk policy.**

## 3. Stress (theoretical total return A+B, scaled to the P1 book of ≈ $3,463)
| Event | Book return | $ on P1 book | vs $50 daily / $150 overall / $400 firm max |
|---|---|---|---|
| Worst month (Sep 2008, all four long foreign currencies) | −11.9% | **−$414** | breaches all three |
| GFC carry crash, Aug 2008-Feb 2009 | −15.3% | **−$529** | breaches all three |
| Maximum drawdown 2000-2022 | −26.8% | −$929 | breaches all three |
| Aug-Sep 2011 risk-off | −2.1% | −$73 | breaches the daily stop |
| Feb-Mar 2020 (carry then long USD) | +5.5% | +$191 | - |
| Worst weekend / open gap seen in 2023-24 (0.78%) on the full book | - | −$27 | within |

- **Skew** of monthly carry returns is −0.74: crash risk, as the literature warns.
- **Adverse swap change:** moving from the S0 proxy (broker pays the full differential) to S3 (0.5 pip/night charge)
  costs about **$10 a month** on the P1 book. That turns the expected gain negative (§4).
- **Rollover:** the model trades at month-end fixings, away from the 23:00-01:00 broker rollover, where spreads double
  in the cost model.
- **Weekends:** a monthly hold carries about 4 weekends. Triple-Wednesday swaps make 7 charges a week under S3.

## 4. Frequency and progress toward $400 (conditional; no executable positive expectancy was shown)
- **Frequency:** 12 rebalances a year × 4 legs = at most 48 position-months a year. On average 3.88 of the 4 legs were
  active; a currency is inactive in months when its rate equals the US rate.
- **Theoretical expectancy on the P1 book** (pre-test averages; not forecasts):
  - A+B: **$119/yr**.
  - S1 markup, after costs: $76/yr (not significant, p = 0.11).
  - S3 conservative: **−$13/yr**.
- **Arithmetic only:**
  - Even at the theoretical $119/yr, reaching $400 takes about 3.4 years, with expected drawdowns far beyond the
    internal stops.
  - In the 2023-24 development data, carry returned −0.5%/yr theoretically and −3.9%/yr under S3.
- **Conclusion:** carry offers **no demonstrable executable positive expectancy** under the risk policy, so no
  target-progress claim is made.
