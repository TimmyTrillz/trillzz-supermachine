# Gold, Nasdaq-100 and S&P 500 Phase 1 results

**27 November 2026 — the Nasdaq opening drive crossed $400 twice in distinct historical periods at $50 planned risk and a 60-day inactivity rule.** Both starts were identified retrospectively. The second run failed the stricter 30-day inactivity rule. No setup met the fixed-window repeatability criterion under stressed costs.

## Tests completed

- 18 explicitly defined intraday setups across all three markets. 60 original risk/minimum-lot setups and 240 exploratory horizon/risk cases. Both normal and stressed execution were tested for each case.
- The cache replay read 405,526,665 valid cached quote records in the modeled session windows and recorded 3,502 executable trades across the two scenarios before lot filters. The index date span was January 2023–October 2026. Gold was May 2025–October 2026, with just four covered days in May. August 2025 index archives were missing. No post-October 2026 data or trades were used.
- MetaQuotes-Demo USTEC and US500 proxy FundedNext NDX100 and SPX500. The decoder matched sampled timestamps, bids and asks against the existing reference for all three symbols. Nasdaq's cash-open timing was checked against quote activity in winter and summer. Contract multipliers were modeled with the published size of 100 for gold and 10 for indices. Minimum index volume is unverified and the tests model 0.01 and 0.10 alternatives with 0.01 increments. Gold fees assumed 0.0018% of notional on each side. Indices modeled zero explicit commission, observed spread and adverse residual slippage. Firm execution and quote behavior remain unverified.
- Phase 1 models +$400 booked, $200 maximum daily loss and the $4,600 static floor. Research thresholds were tighter at $75 daily and a $4,700 floor. All setups were tested at $12.50 and $25 risk with 180 weekdays. No path passed. Expanding to 260 and 360 weekdays at the same sizes did not produce a stressed pass. The additional $37.50 and $50 risk cases were run only after the original outcome was known.

## The two reconstructed Nasdaq passes

Nasdaq N2 is an opening-drive continuation. At **10:30 New York**, take the direction of the first cash hour when its move is larger than 1.75 times the median of the eight most recent completed 15-minute ranges, agrees with the opening gap relative to the prior session close, and has path efficiency over 60%. The stop is 1.35 times that median range with a minimum of 18 Nasdaq points. Take-profit is 2.2 times the stop distance. Any remaining position exits at 14:30 New York. The cost model used executable bid/ask prices and stressed latency and slippage.

| Fresh start | $400 first booked | Net profit | Trades | Lowest marked equity | Worst intraday P&L | Longest gap |
|---|---|---:|---:|---:|---:|---:|
| 12 Jan 2023 | 18 May 2023 | +$435.14 | 15 | $4,963.40 | −$43.38 | 29 days |
| 3 Jan 2024 | 6 Sep 2024 | +$406.90 | 18 | $4,962.43 | −$41.09 | 53 days |

The two runs start with $5,000 each and share no dates. An independent Decimal-based ledger replay matched the original dates and booked profits. Both still passed when charged an extra half Nasdaq point per trade, ending at +$419.53 and +$401.50. At one extra point, the second run reaches only +$396.10. With a 30-day inactivity rule, the first pass survives and the second expires. FundedNext publishes 60 days on its trading-objectives page and 30 days in its dedicated inactivity FAQ. Confirm the actual account rule before treating the second run as valid. [Trading objectives](https://fundednext.com/general-rules/cfds/trading-objectives) · [Inactivity FAQ](https://help.fundednext.com/en/articles/8019664-is-there-an-inactivity-period-for-my-accounts-in-fundednext-cfd)

The full N2 stressed stream earned **+$702.32 on 142 trades**, split into +$514.74 in 2023–2024 and +$187.58 in 2025–October 2026, with **+$234.81 after excluding its five biggest wins**. At $50 and 0.10 minimum, it generated only two stressed fills. Under $50 risk and the 180-weekday horizon, the stressed model passed from 116 overlapping starts and only one of five fixed non-overlapping windows. The overlapping counts cannot be interpreted as independent repeatability. The 260-weekday baseline replay passed two fixed windows, while its stressed counterpart passed one. The prospective holdout remains sealed.

## Gold and S&P

| Setup | Historical outcome |
|---|---|
| **Gold G6 — early New York overtakes the earlier opposing move** | At $50, one disjoint stressed hit. The full stream returned +$171.78 on 62 trades and −$220.86 after excluding its five biggest wins. |
| **S&P S4 — follow lagging S&P as Nasdaq leads** | At $37.50 and 0.10 modeled minimum, one disjoint stressed hit at +$430.41. Its two stressed halves were −$330.70 and +$457.93. |
| **S&P S2 — persistent cash-session trend** | At $12.50 and 0.10 modeled minimum, +$280.62 on 111 stressed trades, positive in both halves and +$163.69 after excluding the five largest wins. Highest Phase 1 gain at that setting was +$143.40. |

No market produced a setup that passed two fixed stressed windows. Nasdaq N2 is the strongest development lead. Gold and the S&P did not repeat the +$400 outcome in separate stressed runs.

## Reproduce

Run `python -B multiasset400/collect.py`, `python -B multiasset400/score.py` and `python -B multiasset400/sensitivity.py` with access to the existing MetaQuotes-Demo cache. The MT5 terminal connection timed out, so collection reads the local archives directly. The scorecard, trade ledger and independent Nasdaq audit retain the evidence for review.

[Exact setups](PROTOCOL.md) · [Original scorecard](SCORECARD.csv) · [Exploratory sensitivity](SENSITIVITY.json) · [Nasdaq repeat audit](N2-REPEAT-AUDIT.json) · [Trade ledger](TRADE-LEDGER.jsonl.gz) · [FundedNext contract sizes](https://help.fundednext.com/en/articles/8020350-what-is-the-contract-size-of-the-instruments) · [FundedNext instrument conditions](https://fundednext.com/general-rules/cfds/symbols-and-conditions)
