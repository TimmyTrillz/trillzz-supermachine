# VIX external-signal gate verdict — 20 November 2026

**Verdict: REJECT BEFORE PERFORMANCE TEST — LOW ANNUAL OPPORTUNITY CAPACITY.** No trade P/L or FX returns were inspected, no stop model executed, no new historical exposure or profitable strategy claimed.

This is the result of the previously frozen capacity test in [registration `559cd5f`](VIX_EXTERNAL_SIGNAL_FEASIBILITY_REGISTRATION_20261120.md), committed **before** any count or FX price outcome was evaluated.

## Source and method

- Cross-asset information: daily VIX closes (public mirror of Cboe history) from [`datasets/finance-vix`](https://github.com/datasets/finance-vix/blob/main/data/vix-daily.csv). Mirror Git blob SHA-1 `c05e0d9c28ddf3b98d0531017ef5b5180df05ae1`. Exactly **1,007 trading-day closing observations** dated 2017–2020. The mirror's official upstream is [Cboe](https://www.cboe.com/tradable_products/vix/vix_historical_data). Direct official historical snapshot and actual publication instants remain unverified.
- FX quote intake: original private EV 2017–2020 AUDUSD H1 ZIP SHA-256 `89b51e8aaaeefa4155a718834fc254fb1ff48db4518d6c2b8b278fd07e84820e`; source not copied into Git. Check only next-day 00:00 UTC *entry* quotes and notional, with no future FX returns read for the economic decision.
- Source event: VIX close-to-previous **observed** daily close rise >=10% or fall <=-10%, as registered. At most one 00:00 UTC H1 opening on the following *calendar day*, excluding Friday-index events because Saturday 00:00 is outside FX trading, with no delayed Monday rescue. Existing `$1000` gross limit and 1000 AUD conditional size at the observed ask. No fees, swaps, stop fills or other market P/L simulated.

| Year | VIX shocks +/-10% | Friday excluded | Next-day 00:00 AUDUSD quote available | Valid size/spread | Eligible pre-entry anchors |
|---|---:|---:|---:|---:|---:|
| 2017 | 21 | 4 | 17 | 17 | **17** |
| 2018 | 53 | 10 | 42 (one quote unavailable) | 42 | **42** |
| 2019 | 35 | 8 | 27 | 27 | **27** |
| 2020 | 34 | 7 | 27 | 27 | **27** |

Of 143 shocks, 114 have a weekday following the report and 113 possess the correctly timed and valid AUDUSD opening. The **precommitted minimum 40 eligible entries per year fails in 2017, 2019 and 2020**. So no return backtest was performed and no USD profitability inference is possible.

At conditional USD `$0.10/pip` for 1000 AUD and *hypothetical* yearly $400 target, those 17/42/27/27 opportunities would need annual mean net returns of **$23.53/$9.52/$14.81/$14.81** per eligible close (235/95/148/148 net pips). These are arithmetic requirements, not forecasts or universal upper bounds. Same inspected 2017–20 FX prices are NOT blind data.

The owner's independently executed reproducibility package `TRZ_VIX_EXTERNAL_SIGNAL_GATE_20261120.zip` includes the compact derived event dates, a ZIP-hash-checking CSV comparer, the code, JSON evidence and this verdict; it excludes raw Cboe VIX index rows and raw private FX prices. Local tested reproduction counted **17/42/27/27** via `python trz_vix_signal_gate.py --events ... --h1 ...` and the protected branch contains the original prior preregistration.

**Disposition:** one distinct cross-asset source was acquired, tested for the fixed mechanism's economic sample capacity and rejected without looking at FX outcomes. Preserve the registered rules and threshold; do not adjust threshold, trade duration or calendar to manufacture a pass. Other uses of VIX require a **separately** registered hypothesis and data-snooping accounting. Existing approved risk limits, reserved periods and Codex branch unaffected. No spending, trades, deployment or merges.
