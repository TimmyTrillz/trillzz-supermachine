# SUPERMACHINE eligible-pair results

This study starts at `97d53cd`. It uses the same repaired one-position router. The losing channel strategy was excluded. The [rotation rules and priority](SUPERMACHINE_ELIGIBLE_PAIRS_REGISTRATION.md) and the [weekend fallback](SUPERMACHINE_WEEKEND_PREMIUM_REGISTRATION.md) were committed before screening.

## Minimum lot map

FundedNext publishes a 100,000-unit Forex contract and lists these ten pairs as CFD instruments. The target account's minimum lot, step, tick value, margin, fees and available hours remain unverified. Under the illustrative 0.01 lot grid:

| Pairs | USD exposure at illustrative minimum | Cap result |
| --- | ---: | --- |
| USD/CAD, USD/CHF, USD/JPY, USD/MXN, USD/NOK, USD/SGD, USD/ZAR | $1,000 | Fits the notional test |
| AUD/USD | $724.77–$753.70 | Fits on the observed conversion quotes |
| NZD/USD | $690.53–$719.90 | Fits on the observed conversion quotes |
| EUR/USD | $1,153.45–$1,167.19 | Fails on the observed conversion quotes |

Non-USD bases use the ask for USD conversion. Their ranges come from the October 2021 decision-minute sample. Passing notional is only one entry condition. [FundedNext contract size](https://help.fundednext.com/en/articles/8020350-what-is-the-contract-size-of-the-instruments) · [FundedNext instrument list](https://help.fundednext.com/en/articles/8224087-fundednext-tradable-assets-what-can-i-trade-on-fundednext-cfd-accounts)

## Measured development results

The October–November 2021 stress screen ran on original HistData bid/ask, with modeled fees, slippage, and rollover. Results use 43 weekdays. Opportunity counts use actual closed positions after sizing and slot constraints. Favorable net per fill means the most favorable observed after-cost liquidation inside each executed trade's holding interval, floored at zero before averaging. The 252-weekday extrapolation is a screen, not an expected return. The router preserved the $1,000 cap and all existing risk ceilings.

| Stress rank | Strategy | Trades | Fills/week | Favorable net/fill | Favorable 252-weekday capacity | Stress net | Worst floating drawdown | Risk breaches | Peak toward $400 |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Weekend USD premium | 9 | 1.05 | $6.86 | $361.80 | +$23.76 | $16.32 | 0 | $26.73 |
| 2 | Flat cash | 0 | 0.00 | — | — | $0.00 | $0.00 | 0 | $0.00 |
| 3 | Leader transmission | 10 | 1.16 | $4.21 | $246.94 | −$7.31 | $21.89 | 0 | $0.00 |
| 4 | Confirmed shock retracement | 5 | 0.58 | $4.21 | $123.27 | −$17.69 | $28.68 | 0 | $0.00 |

**NO-GO.** Leader transmission had the highest measured frequency, but its favorable after-cost net per fill was too small. Confirmed shock retracement missed both the trade-count and movement requirements. The next distinct test was the weekend premium. It beat cash on the development quotes and peaked at $26.73 on November 22, 52 calendar days after the first entry. Its favorable capacity still fell short of $400. No candidate advanced to January–February 2022, no blend was scored and July–September 2026 was excluded.

There were four observed stop fills beyond the trigger in leader transmission, three in retracement, and two in the weekend test. The worst realized loss among these fills was $6.39. No modeled daily pause or equity shutdown fired. The quote-prefix audit reproduced the frozen input marks. Independent arithmetic checks repriced all 24 filled trades and checked the notional cap. All 86 offline tests passed. FundedNext validation remains blocked and there was no Phase 2, order, purchase, or merge.

## Reproduction commands

Use PowerShell 7 and Python 3.11 or later with IANA time-zone data. Point `$work` to the existing local work tree containing the HistData monthly ZIPs and `five-year/base.json`. Keep all resulting JSON files private.

```powershell
python supermachine_rotation.py "$work" lots > supermachine-rotation-lots.json
python supermachine_rotation.py "$work" screen > supermachine-rotation-screen.json
python supermachine_rotation.py "$work" weekend-screen > supermachine-weekend-screen.json
python -m unittest discover -s tests
```

An out-of-design comparison requires a passing saved development screen. Invoke `compare --screen-file supermachine-rotation-screen.json` for the two rotation candidates and `weekend-compare --screen-file supermachine-weekend-screen.json` for the standalone fallback. The runner refuses comparisons if every candidate in the requested set failed.
