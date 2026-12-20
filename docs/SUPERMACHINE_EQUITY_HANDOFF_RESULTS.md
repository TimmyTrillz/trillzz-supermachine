# Equity-session handoff results

**Close the equity handoff.** The requested post-release FX continuation mechanism was already closed in the [macro-release study](MACRO_RELEASE.md). That study found zero trades on 12 scheduled CPI and payroll events after restoring all dates in the ordering sensitivity. Only six release dates passed the original source-order screen. Even granting a fill at every scheduled event over 131 weekdays would mean 0.46 fills/week and $17.33 required net per fill. The six source-order dates imply 0.23 fills/week and $34.66 required per fill. There was no fresh release replay.

The [distinct fallback](SUPERMACHINE_EQUITY_HANDOFF_REGISTRATION.md) compared completed U.S. and Japanese equity proxy returns, then used USD/JPY as the sole order and valuation feed. It differs from the archived equity-reversal rule, which used a five-observation S&P 500 drawdown followed by a rebound to pick a cyclical FX side. All equity marks precede the 10:20 UTC FX decision. The same bid/ask, stop distance, latency and 15:00 UTC exit applied to the candidate, opposite-direction rule and same-time unconditional buy. The underlying asset labels are vendor proxies. U.S. and Japanese cash-calendar holidays were excluded. [HistData instruments](https://www.histdata.com/f-a-q/) · [NYSE 2022 calendar](https://www.nyse.com/publicdocs/ICE_NYSE_2022_Yearly_Trading_Calendar.pdf)

## Inventory, then stressed replay

In May–June 2022, 37 of 44 weekdays had both completed proxy windows and complete USD/JPY entry/exit coverage. All 37 could reserve the existing modeled lot under the $1,000 and $12.50 caps. The inventory allowed 4.20 windows/week and required $1.89 net per fill for $400 over 252 weekdays. Hindsight-best liquidation in the verified time windows gave an optimistic $816.90 over 252 weekdays. That cleared inventory and was never used as a strategy return.

Each active version filled 37 orders at exactly the same entry timestamps. Stressed figures use actual recorded quote sides and the fixed modeled costs.

| Strategy | Fills | Gross midpoint payoff | Friction | Net/fill | Net/week | Total net | Floating drawdown | Net without best 3 sessions |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Equity handoff | 37 | −$24.22 | $8.94 | −$0.90 | −$3.77 | −$33.16 | $36.65 | −$46.57 |
| Opposite direction | 37 | +$22.78 | $8.72 | +$0.38 | +$1.60 | +$14.06 | $19.07 | −$4.01 |
| Same-time unconditional buy | 37 | +$3.02 | $8.78 | −$0.16 | −$0.65 | −$5.76 | $20.67 | −$17.18 |
| Cash | 0 | $0.00 | $0.00 | — | $0.00 | $0.00 | $0.00 | $0.00 |

The handoff's $8.94 friction was $1.89 spread, $1.13 adverse slippage, $5.92 commission and zero financing. Its six stop gaps included a $4.39 realized loss. It peaked at $0.65 toward $400, on its first day. Neither the $50 internal pause nor equity shutdown triggered. The opposite control's positive total disappears when the best three exit sessions are removed. It remains a control.

All 111 records were independently repriced, including the stop-gap fills. All 102 offline tests passed. The weak result failed the weekly, cash, active-control and concentration gates. July–August 2022 was not opened for a second replay. January–February 2022 remains sealed. No FundedNext grid or execution evidence was available, and no orders, purchase, blend or merge occurred.

## Commands

Use Python 3.11 or later with IANA time-zone data. Point `$work` at the local archive tree with `five-year/base.json` and the original USD/JPY HistData files. Place the Generic ASCII tick ZIPs `histdata-spxusd-202205.zip`, `histdata-spxusd-202206.zip`, `histdata-jpxjpy-202205.zip` and `histdata-jpxjpy-202206.zip` in `$work/equity-handoff`. Keep the files and outputs private.

```powershell
python supermachine_equity_handoff.py "$work" > supermachine-equity-handoff-inventory.json
python supermachine_equity_handoff.py "$work" --inventory-file supermachine-equity-handoff-inventory.json > supermachine-equity-handoff-ledgers.json
python -m unittest discover -s tests
```

The `--first-block` option refuses a nonqualifying saved first-block result before loading subsequent months.
