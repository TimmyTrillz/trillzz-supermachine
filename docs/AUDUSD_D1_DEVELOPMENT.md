# AUDUSD D1 development milestone

**Verdict: reject the frozen monthly configuration at the risk screen. Reject both new D1 candidates in development.** These results use EV Trading Labs AUDUSD daily Bid/Ask data, attributed per the supplied archive manifest. [EV Trading Labs](https://evtradelabs.com/data)

## Archive and frozen rule

The ZIP matched SHA-256 `7c0629e0ffd16c4556ab04b4440d12719f7eef26534d3a93b7551dd1f207d371`. The four members contained 312, 313, 312, and 314 records for 2017–2020, respectively. Day keys were ordered, unique and aligned to midnight as Unix timestamps. There were 207 weekend-labeled rows. That observation does not verify when the broker session opened or closed. All OHLC records had positive, internally ordered prices and positive open and close spreads. The manifest supplies vendor and attribution terms. Underlying quote provenance, session definitions and open/close sampling are still unverified.

The frozen monthly function was reused without parameter changes. The audit used archive dates as the provisional calendar and averaged Bid and Ask extrema to estimate midpoint high and low. Averages of extrema on unsynchronized sides need not be actual midpoint extrema and can overstate midpoint ranges. The point-in-time ATR and prior month-end checks ran on completed D1 history. 2017 served as warm-up, and the final month was excluded because its next entry day is outside the archive. No independent session or executable fill claim follows from this screen.

| Frozen monthly screen at $5,000 and 0.01 lot | Passes |
|---|---:|
| Three ATR within 125 pips before costs | 10 / 35 |
| Three ATR plus illustrative 2 pips in costs and 20 pips for gaps within 125 pips | 3 / 35 |

This reproduces the supplied feasibility counts. The remaining 3 pass only this opening-equity arithmetic screen. The full risk and order gates may reduce it further. With such sparse feasibility on the supplied D1 proxy, the configuration is rejected before tick replay. No subsequent retuning was performed.

## Two alternative hypotheses

[Preregistered rules](../research/audusd_d1_preregistration.json) were committed at `9017164` before the first replay. The **20-session close breakout** tests continuation after a range break. The **daily shock fade** tests short-horizon reversal after a one-day displacement large relative to prior volatility. Both use causal daily signals, the next source bar's observed opening side, and its opposite closing side or protective stop. The study keeps one position, uses a conditional 1,000 AUD position, and preserves the existing notional, per-trade, daily and floor limits. A candidate is denied if its opening risk reserve cannot fit. The study uses 2018–2019 as primary development and 2020 as a later development slice. It uses no reserved evaluation years.

| Candidate and fill scenario | Trades | Net USD | Expectancy USD/trade | Profit factor | Closed drawdown USD |
|---|---:|---:|---:|---:|---:|
| Breakout, two pips and stop at threshold | 213 | −90.23 | −0.42 | 0.704 | 128.93 |
| Breakout, two pips and adverse extreme | 114 | −145.11 | −1.27 | 0.308 | 145.11 |
| Shock fade, two pips and stop at threshold | 39 | −30.52 | −0.78 | 0.621 | 37.95 |
| Shock fade, two pips and adverse extreme | 39 | −96.92 | −2.49 | 0.341 | 96.92 |

Both failed the primary development screen and stayed negative overall at five pips of modeled incremental cost. The breakout had positive 2020 expectancy only in the two-pip threshold scenario, while its adverse scenario had no 2020 entries after the floor reserve made further entries infeasible. The fade was negative in both slices. All eight ledgers, risk rejection counts, and date-slice results are in [audusd-d1-results.json](../evidence/audusd-d1-results.json).

The stop threshold scenario can understate losses during intraday gaps. The opposite-side daily extreme is a more adverse sampled-price scenario. Neither reconstructs the trigger or fill sequence, nor bounds broker slippage beyond the recorded extreme. Costs are the observed side-to-side spread plus two or five pips in assumed round-trip charges. Open-to-close on one source bar does not prove the position misses the broker rollover or news window. Ticks, session and clock evidence, and archived fees remain necessary for any execution or FundedNext conclusion.

## Reproduce

Use the original EV ZIP as `EV_ZIP` and the private October ZIP as `ORIGINAL`. The latter is used solely by the existing archive regression.

```bash
python -B -m research.audusd_d1 "$EV_ZIP"
TRILLZZ_EV_D1="$EV_ZIP" TRILLZZ_AUDUSD_ORIGINAL="$ORIGINAL" python -B -m unittest discover -s tests -v
sha256sum -c evidence/audusd-d1-sha256.txt
```

Raw data remains outside Git. The two rejected rules remain frozen. A future candidate should preregister a separate structural mechanism and pass the D1 risk and cost screens before any authorized tick work. No trades, deployment or merge occurred.
