# SUPERMACHINE cost-window results

October–December 2021 supplied 66 weekdays. The cost map used original HistData bid/ask, the existing illustrative 0.01-lot Forex grid, conservative quote-side USD conversion, actual quote/tick rounding, and modeled commissions and rollover. It was completed before [freezing the candidate rules](SUPERMACHINE_COST_WINDOW_REGISTRATION.md). The complete nine-pair map includes four clock times, medians, 90th percentiles, and fee/spread/slippage/financing components by hold. These are research estimates. No FundedNext account-specific settings were obtained.

| Pair | 07:10 same-day median | 15:10 same-day median | 15:10 one-weekday median | 15:10 three-weekday median |
| --- | ---: | ---: | ---: | ---: |
| USD/JPY | $0.23 | $0.23 | $0.39 | $1.02 |
| USD/CAD | $0.29 | $0.29 | $0.45 | $1.08 |
| AUD/USD | $0.31 | $0.30 | $0.47 | $1.10 |
| USD/MXN | $0.41 | $0.38 | $0.56 | $1.16 |
| USD/ZAR | $0.60 | $0.54 | $0.69 | $1.26 |

The two ideas were tested at the existing $1,000 notional and $12.50 planned loss limits through the same audited one-position router. Entry, stop, pending timed close, and mark-to-liquidation equity were evaluated using recorded bid and ask. For each filled position, gross movement runs from entry midpoint to exit midpoint and uses the ledger's exit conversion. Spread is both half-spreads combined. Slippage measures fill price relative to the executable quote. Financing and commissions use the registered schedules. The reconciled net is gross less those four costs.

## Outcomes

**NO-GO.** The [weekday inventory cycle](SUPERMACHINE_WEEKDAY_CYCLE_REGISTRATION.md) was the next test after the two primary candidates failed. All three were tested on the same 66 development weekdays. The price and cost columns are USD totals at stressed fills.

| Candidate | Fills | Fills/week | Net/fill | Gross | Spread | Slippage | Fees | Financing | Stressed net | Floating drawdown |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Trend pullback | 11 | 0.83 | +$1.61 | +$25.87 | $1.52 | $0.27 | $1.76 | $4.64 | +$17.69 | $19.76 |
| Weekday inventory cycle | 24 | 1.82 | +$0.40 | +$19.54 | $0.99 | $0.85 | $3.84 | $4.16 | +$9.69 | $8.43 |
| Quiet-close overnight fade | 14 | 1.06 | −$1.50 | −$16.77 | $1.55 | $0.45 | $2.24 | $0.00 | −$21.01 | $21.59 |

The pullback beat cash, but earned only $1.34 per week and missed the minimum fill count. Its favorable capacity was $133.49 over 252 weekdays. It reached its $17.69 realized peak on December 22, 70 days after its first fill. The inventory cycle earned $0.73 per week. Execution and financing absorbed about half its gross movement, and its favorable capacity was $99.57. Its $13.99 realized peak came after 58.5 days. The overnight fade lacked a gross edge in development. Its favorable capacity was $82.76 and its realized equity never exceeded starting balance.

The replay recorded four pullback and six fade stop fills beyond the trigger. The worst realized loss among them was $6.00. The weekday cycle recorded no stop gaps. No internal daily pause, observed provider daily breach, or equity shutdown occurred. An independent arithmetic check repriced all 49 fills and verified time-of-trade notional. All 94 offline tests passed.

No screen advanced. The January–February 2022 comparison remained sealed. No new comparison against the weekend benchmark, blend, or Phase 2 was scored. No FundedNext qualification is implied.

## Commands

Use Python 3.11 or later with IANA time zone data. Point `$work` to the local quote archive tree with `five-year/base.json` and original HistData monthly ZIP files. Keep outputs private.

```powershell
python supermachine_costs.py "$work" > supermachine-effective-costs.json
python supermachine_cost_window.py "$work" > supermachine-cost-window-screen.json
python supermachine_cost_window.py "$work" --cycle > supermachine-weekday-cycle-screen.json
python -m unittest discover -s tests
```

An independently qualified phase still requires FundedNext data and account evidence. A historical comparison only runs after the matching development screen passes, using `--screen-file` and also `--cycle` for the fallback. A failed screen is rejected before loading January–February 2022.
