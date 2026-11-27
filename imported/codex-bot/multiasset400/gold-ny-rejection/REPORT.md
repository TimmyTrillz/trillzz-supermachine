# Gold prior-day rejection and the frozen Nasdaq filter

The gold candidate buys rejection of the prior session low and sells rejection of its high during New York morning. The level covers the previous full 18:00–17:00 New York gold session. A completed 15-minute candle must sweep the level and close back inside with a directional body. The stop goes beyond the wick with a volatility buffer. Exit is at 2.2R, the stop, or 14:30 New York. The setup has no dependence on the time since the previous trade. The saved Nasdaq drive/fade fills and settings are reused unchanged. [Frozen rules](PROTOCOL.md)

## Commission and execution

The Claude research identified two FundedNext descriptions. The account-specific Symbols & Conditions page lists 0.0018% per side for Stellar Lite metals and 1:25 challenge leverage for gold and indices. FundedNext's broader help article gives a 0.0016% opening-notional example. I used the account-specific rate for qualification and the opening-notional formula as a sensitivity. In both versions, HistData or Dukascopy bid and ask are used directly, with a one-second delay, adverse slippage of the greater of $0.05/oz and 70% of the entry spread, and the existing spread rejection and news gate. Trades close intraday, so neither version incurs swap. XAUUSD is 100 ounces per lot. The simulated broker minimum and step are 0.01 lots, with a separate 0.10 minimum run. Actual costs, spreads and volume specs depend on the account. [Stellar Lite symbol terms](https://fundednext.com/general-rules/cfds/symbols-and-conditions) · [Alternate commission formula](https://help.fundednext.com/en/articles/10701368-what-are-the-commission-charges-for-stellar-challenges-and-fundednext-accounts) · [Contract sizes](https://help.fundednext.com/en/articles/8020350-what-is-the-contract-size-of-the-instruments)

Both instruments share the $5,000 balance, a $50 planned-risk cap, $75 daily internal guard, $4,700 internal floor, $200 firm daily cap, and $4,600 firm floor. The earlier entry keeps the single position slot. The user-specified strict inactivity gate is 30 calendar days. FundedNext's published pages disagree on 30 versus 60 days, so the requested 30-day cutoff was used throughout. Full-window net is scored through all observable data, even if a strict account would have expired along the way. [Inactivity help article](https://help.fundednext.com/en/articles/8019664-is-there-an-inactivity-period-for-my-accounts-in-fundednext-cfd) · [General trading objectives](https://fundednext.com/general-rules/cfds/trading-objectives)

## Initial HistData replay

| Gold bid/ask dates | Gold net, per-side fee | Gold net, opening fee | Combined net, per-side fee | Longest gap, Nasdaq → combined |
|---|---:|---:|---:|---:|
| Oct–Dec 2016 | −$36.60 | −$36.09 | +$107.81 | 31 → 21 days |
| Oct–Dec 2017 | $0.00, no fills | $0.00, no fills | +$12.35 | 32 → 32 days |

November 18 and 29, 2016, produced two fills inside the known Nasdaq gap. One other 2016 signal and the only observable 2017 signal were news-blocked. The primary feed missed 26 of 62 valid prior levels in each quarter, all before the end of US daylight saving. It generally reopened around 19:01 New York during those sessions, causing either a late first quote or an hour-long gap after an isolated 18:00 print. Two prior 2016 sessions had other interior gaps as well. Both HistData results are incomplete-coverage diagnostics. [HistData timestamp and feed description](https://www.histdata.com/f-a-q/)

## Dukascopy coverage check

The second replay used Dukascopy for the whole gold path, from prior-session levels through liquidation. It preserved the same dated windows, Nasdaq ledger, fee arms, risk limits, and signal. It combines no gold quotes across venues. The broker's historical archive uses UTC millisecond offsets and separate bid and ask fields. [Dukascopy gold market hours](https://www.dukascopy.com/wiki/en/page/preview/?url=%2Fdevelopment%2Fdata-export%2Ftrading-sessions) · [Archive format](https://wiki.dukascopy.com/en/development/data-export)

| Gold quote dates | Observed sessions | Gold net (fills) | Combined net | Longest gap, Nasdaq → combined | Gold net with 0.0016% opening fee |
|---|---:|---:|---:|---:|---:|
| Oct–Dec 2016 | 62/62 | −$59.46 (4) | −$6.02 | 31 → 21 days | −$58.46 |
| Oct–Dec 2017 | 48/62 | −$71.43 (2) | −$59.09 | 32 → 31 days | −$70.38 |

- **2016.** November 18 (−$42.76) and November 29 (+$9.71) split the known Nasdaq gap into 7, 11, and 13 days. The full quarter's longest remaining gap was 21 days. On October 5, the earlier gold entry lost $40.19 and kept the only slot occupied during the Nasdaq fill that made $90.98 on its own. The more permissive commission formula improved combined P&L to −$5.03. At 0.10 minimum lots, gold lost $28.98 and combined net was +$115.43, with a 24-day maximum gap. One gold trade filled inside the original gap at this minimum.
- **2017.** The October 27 gold trade lost $42.35 and advanced the clock by one day. The gold signal path was observed throughout the original October 26–November 27 gap, and the combined account would have expired on November 26. The lighter fee improved observed combined net to −$58.03. Fourteen later gold signal sessions remained unscorable after the archive returned HTTP 429 on 16 December files, including two non-session files expected in the tape request. A retry still returned 429. The partial-window P&L is a diagnostic. The known Nasdaq comparison also has incomplete signal bars on six dates. Both volume minimums produce the same observed fills in this quarter.
- **Limits and decision.** At the 0.01 minimum and per-side fee, the combined marked equity lows were $4,928.09 and $4,909.23, with worst modeled daily marks of −$43.52 and −$45.14. The 2016 gold loss on complete screening data is sufficient to reject the setup. The observed 2017 stream separately failed the 30-day gate. Neither fixed $400 window was opened. The four existing exit-path regression tests passed, including cases when data disappears after a closed position.

The dated JSON files contain quote hashes, signal timestamps, fees, actual fills, skipped positions, and both sizing sensitivities. The download error list records the missing files in the second-source check.
