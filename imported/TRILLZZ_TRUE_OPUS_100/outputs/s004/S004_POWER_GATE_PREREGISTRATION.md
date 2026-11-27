# S004 month-end equity-hedging: power-gate preregistration

Date: 2026-11-20. Model: claude-opus-5-5. Frozen and hashed (`outputs/s004/S004_GATE_SEAL_SHA256.txt`) **before**
any FX statistic for this gate was computed.

**This is a feasibility gate, not a test.** Only these quantities may be computed:
- counts and coverage;
- spreads;
- the root-mean-square (RMS) of fix-hour FX returns.

**No equity signal is combined with an FX return.** No signed strategy return is formed.

## Mechanism (Melvin and Prins; read in full in the Nov-2013 ECB-workshop draft)
| Element | Detail |
|---|---|
| Who trades | International equity managers re-hedge their currency exposure once a month, at the WM/Reuters 4 pm London fix on the last business day |
| When orders are placed | With their banks about an hour before the fix |
| Signal | Each country's equity-market return from the first to the second-last day of the month, demeaned against the cross-section of countries |
| Prediction | A country whose equities outperformed sees its currency **depreciate** in the hour 15:00-16:00 London |
| Reported size (panel) | −0.0142: a 10% relative equity outperformance gives 14 bps of currency depreciation. R² 0.03 |
| Sample | Apr 2004 - Dec 2012; 10 currencies; 5-minute EBS/Reuters prices; Datastream total-market indices |
| Reversal | 72% of the move reverses by noon the next day |

The published version (J. Financial Markets 22, 2015) is paywalled and was not read; it may differ from the draft.

## Event definitions (fixed)
| Element | Definition |
|---|---|
| Event day | The last weekday of each month that is not an England-and-Wales bank holiday (gov.uk calendar, hashed). For example, 28 Mar 2024, because 29 Mar 2024 is Good Friday |
| Development sample | 2023-01 .. 2024-12, 24 month-ends |
| Fix window | 15:00-16:00 London local time (UK summer time follows EU dates). The broker clock (UTC+2/+3, EU rule) maps this to **broker 17:00-18:00 in every season**. Entry is the open of the broker 17:00 bar; exit is the close of the broker 17:45 bar |
| Pairs | AUDUSD, EURUSD, GBPUSD, NZDUSD. One month-end is **one** independent event, whichever pairs trade |
| Spread | HistData bid/ask under the verified `HISTDATA_V12` convention (`outputs/v12/ticks_v12/BIDASK_M15_SAMPLE`), on the month-ends inside sampled files: half the spread at the entry-bar open plus half at the exit-bar close; median by pair |
| Slippage | 0.3 pip per side |
| Commission | $0.14 per 0.01-lot round trip = 1.4 pips (BASE). Sensitivity: $0.07, zero slippage |

## Economic ceiling (generous, from the paper)
- **Ceiling (pips):** the paper's effect for a **10% relative equity move**: 0.0014 × the pair's average 2023-24 price.
- **Why it is generous:** a typical month's relative move is a fraction of 10%, so typical expected moves are smaller.

## Gate conditions (all must pass)
| ID | Condition |
|---|---|
| Q1 independent events | ≥ 60 independent month-ends in the development sample. Pair-months are not counted as independent |
| Q2 pre-fix FX prices | Project bars exist for broker 17:00-17:45 on ≥ 95% of event-day × pair cells. HistData bid/ask is available for at least one event per pair |
| Q3 equity coverage | Free, licence-compatible **daily** closes for all five blocks (USD, EUR, GBP, AUD, NZD) at the second-last business day of every development month (from S004_EQUITY_DATA_PROVENANCE.md) |
| Q4a cost vs effect | BASE round-trip cost < ceiling for at least two pairs. If it fails, **no sample size can rescue the strategy**, and pre-2023 intraday FX is **not** worth acquiring |
| Q4b power | MDE_net + BASE cost ≤ ceiling, with MDE_net = (2.5 + 0.84) × RMS(fix-hour return) / √(independent months) |
| Q5 information (reported, not a gate) | (a) MDE with 24 months (2023-24 alone) and with 4 × 24 treated as independent (optimistic, **not** used for the gate); (b) the number of independent months needed so that MDE_net + cost ≤ ceiling, or "none" if cost ≥ ceiling |

## Decision rule
- **All pass:** freeze ONE event-study hypothesis (the paper's panel specification on our four currencies plus USD) and
  hash it before any return is observed.
- **Any fail:** STOP. No event-study returns, no strategy, no further data acquisition. Document the blocker.

These thresholds are not changed after the numbers are seen.
