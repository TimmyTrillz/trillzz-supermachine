# $5,000 timely FX capacity and directional test

Treasury auction demand and Tokyo settlement are closed. Their earlier favorable bounds were $266.80 and $29.39. The Treasury follow-up located the first deferred executable quote at around 16:00 UTC in five paths scheduled to exit at 15:00. The other five exited near schedule but had gaps of about one to two hours during the planned hold. None of the ten qualified as a timely continuous risk path under the 60-second research definition. The router keeps a due exit pending, including stop and equity checks on subsequent eligible observations.

## Capacity map

The [map registration](SUPERMACHINE_TIMELY_CAPACITY_REGISTRATION.md) froze the market cohort, slots, costs and stresses. Both comparable blocks delivered five admissible same-day slots per week in each shared cell. At that frequency, reaching $400 in 252 weekdays requires $1.59 net per filled slot. The pair-level table and coverage flags are in the private map. At each start the optimistic selector could pick one pair and side. The figures below are 252-weekday equivalents and grant the best qualifying exit in hindsight.

| UTC start and hold | Oct–Nov 2021 base | Oct–Nov joint stress | Base capture needed | Mar–Apr 2022 base | Mar–Apr joint stress | Base capture needed |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 07:10, 45 min | $324.20 | $136.59 | 123.4% | $384.54 | $162.69 | 104.0% |
| 07:10, 120 min | $634.51 | $322.73 | 63.0% | $844.26 | $438.91 | 47.4% |
| 10:20, 45 min | $268.03 | $104.68 | 149.2% | $380.98 | $154.11 | 105.0% |
| 10:20, 120 min | $518.85 | $231.93 | 77.1% | $652.72 | $316.06 | 61.3% |
| 13:30, 45 min | $711.58 | $308.25 | 56.2% | $617.32 | $308.58 | 64.8% |
| 13:30, 120 min | $1,142.67 | $575.61 | 35.0% | $1,015.06 | $554.67 | 39.4% |

Only 13:30–15:30 cleared the single-cell hurdle in both blocks under joint stress. The capture requirement rises to 69.5% and 72.1% of the remaining favorable bound under that stress.

| 13:30–15:30 sensitivity | Oct–Nov 2021 | Mar–Apr 2022 |
| --- | ---: | ---: |
| Miss best 20% of slots | $689.32 | $655.96 |
| Add $0.25 per retained slot | $1,079.67 | $952.06 |
| Drop best three UTC sessions | $940.47 | $864.66 |
| All three stresses | $575.61 | $554.67 |
| All three with USD/MXN excluded and slots rerouted | $356.22 | $446.26 |

USD/MXN contributed 74.9% and 44.8% of the respective base ceilings. The leading months were November 2021 at 55.5% and March 2022 at 54.3%. The disjoint slots combined at the 120-minute horizon had optimistic joint-stress ceilings of $1,083.24 and $1,285.86 across the same one-position account. This union still assumes pair, direction and exit foresight. Horizons were never added together.

## Matched development replay

**NO-GO. Close distributed price-tail absorption.** The [registered rule](SUPERMACHINE_SEMIVARIANCE_REGISTRATION.md) selected 22 of 44 weekdays in May–June 2022. The latest mark on each pair, qualification and pair ranking reproduced using intraday input ending before each decision. All three variants entered on the same pair and quote on those 22 dates. The replay used actual HistData bid and ask and provisional account terms.

| Variant | Fills/week | Fills | Gross | Friction | Stressed net | Net/fill | Net/week | Worst floating drawdown | Net without best three sessions |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Price-tail absorption | 2.50 | 22 | −$7.89 | $7.38 | −$15.27 | −$0.69 | −$1.74 | $30.18 | −$30.48 |
| Same-event opposite | 2.50 | 22 | $9.71 | $7.87 | $1.84 | $0.08 | $0.21 | $19.30 | −$13.92 |
| Same-event buy | 2.50 | 22 | −$12.94 | $7.94 | −$20.88 | −$0.95 | −$2.37 | $26.55 | −$29.36 |
| Cash | 0 | 0 | $0.00 | $0.00 | $0.00 | — | $0.00 | $0.00 | $0.00 |

The candidate had no gross directional edge. It reached $2.53 of the $400 target on its first trade and ended at $4,984.73. Its observed floating peak equity was $5,003.03. Candidate friction was $3.21 of spread, $0.66 of slippage and $3.52 of commissions, with no accrued financing. Six stops closed the candidate's positions. Four stop fills crossed the stop price, with total realized P&L of −$15.78 on those four trades. The worst was −$4.54. Each replayed path met the 60-second quote-gap test and timed closes met the 30-second limit. No observed internal pause or floor breach occurred. A separate calculation repriced all 66 closed records from the recorded bid/ask, lot, fee and rollover inputs. This verifies ledger arithmetic.

The opposite control earned $0.21 a week, lost money without its best sessions, and peaked at $16.65 of realized profit. Its observed 2.5 fills per week would require $3.17 of stressed net per fill for $400 over 252 weekdays. It remains a control. The registered candidate failed cash, the opposite control, the $7.94 weekly hurdle and the positive-net test without the best three sessions. The second development block was left unopened. January–February and July–August 2022 remained sealed. Phase 2 was never started.

## Next decision

At the unchanged risk limits, the next research step is to verify 13:30–15:30 UTC capacity on an existing FundedNext account's read-only tick history. Start with USD/MXN and the five substitute pairs. Obtain exact symbol names, contract and minimum lot grid, tick size/value, stop and margin terms, trade/quote sessions and historical time offsets, and account-specific commission and swap schedules. Verify execution slippage from existing records where available. Confirm server reset and floating-equity treatment, and EA entitlement before any paper parity decision. The intake contained no broker exports at this checkpoint. Public rules specify 8% and 4% phase targets and an EA add-on. [FundedNext Stellar Lite rules](https://help.fundednext.com/en/articles/17253939-stellar-lite-account)

## Reproduction

From the checkout, use PowerShell 7 and Python 3.11 or later with IANA time-zone data. Supply the existing private quote archives and `five-year/base.json` under `$work`, and the existing auction inventory under `$private`. Both variables point outside the repository. The full quote-gap audit and ledgers belong in the private output directory.

```powershell
python supermachine_timely_capacity.py "$work" --auction-inventory "$private/supermachine-auction-demand-inventory.json" > "$private/supermachine-timely-capacity.json"
python supermachine_semivariance.py "$work" --capacity-file "$private/supermachine-timely-capacity.json" > "$private/supermachine-semivariance-ledger.json"
python -m unittest discover -s tests
```
