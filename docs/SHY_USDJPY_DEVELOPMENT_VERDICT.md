# Short-rate repricing USDJPY development verdict

**Reject both frozen candidates.** The existing SPY-to-AUDUSD candidate was independently reproduced. The new SHY-to-USDJPY candidate failed its preregistered development gate under the unchanged $5,000 account protections. All prices used for performance came from the original development archives and publicly retrieved ETF snapshot. Modeled outcomes are not live fills or independently validated returns.

## Frozen SPY-to-AUDUSD reproduction

The branch starts from exact commit `494571686d51a3aa585e3e29e885f5baa8f9c373`. Its executable and regression test blobs match the published verdict. The latest Issue #7 comment could not be retrieved because the comments API returned Forbidden. The code, tests and verdict were available in Git. The externally retrieved ETF source matches Git blob `0caa31eb4e35edf6e8cb94a71624ec94582381a9` and SHA-256 `8c671f6422042beee1bb4f2dd1aa380cb7f96b7529b482275fc37e53d826f67d`. Its use for research does not establish redistribution rights for underlying observations. [Pinned ETF source](https://github.com/manisahni/marketdata/blob/4621dfc553a5fa52a2e7d6093072f292f0ec47fa/daily_adjclose.csv)

All eight original tests passed. The real replay reproduced the reported totals, including 796 selected signals, 107 ordinary adverse closes for **−$41.69** (PF **0.69905**), and the stressed adverse **+$1.10** before the reserve-overrun halt. The all-clock unstopped diagnostic went from +$67.22 gross midpoint to −$246.52 after modeled costs. The original rejection is permanent and its code was preserved. The published owner-side ZIP was absent. Comparison with that ZIP's full ledgers was unavailable; the newly generated ledgers and a repeat run are included here. [SPY reproduction](../evidence/spy-aud-reproduced-results.json) · [Ledgers](../evidence/spy-aud-reproduced-ledgers.json.gz) · [Original eight tests](../evidence/spy-aud-reproduced-tests.txt)

## Distinct new rule and results

The new experiment was preregistered at `a1c034c` before FX return evaluation. It tests a short-rate channel. Declining short-duration US Treasury ETF prices imply higher yields in a simplified duration model. The rule buys USDJPY after a decline in SHY, and sells after a rise. Equity risk sentiment, carry, spot trend and volatility are not inputs. Risk sentiment or distribution adjustments can still confound the Treasury signal. The same-clock reversed, fixed long and fixed short controls use identical costs and risk. Research on cross-market rate and FX price discovery motivates the mechanism, without establishing an edge for this delayed proxy. [Preregistration](../research/shy_usdjpy_preregistration.json) · [Andersen et al.](https://doi.org/10.1016/j.jinteco.2007.02.004)

| Split | Rule costs / stop | Closes | Net USD | Expectancy USD | PF | Closed USD drawdown |
|---|---|---:|---:|---:|---:|---:|
| 2017–2018 | Ordinary / adverse | 13 | −10.28 | −0.791 | 0.679 | 22.46 |
| 2017–2018 | Stress / adverse | 13 | −12.68 | −0.975 | 0.618 | 22.95 |
| 2017–2018 | Ordinary / threshold | 304 | −145.54 | −0.479 | 0.663 | 155.39 |
| 2017–2018 | Stress / threshold | 174 | −145.24 | −0.835 | 0.511 | 153.81 |
| 2019–2020 | Ordinary / adverse | 2 | −10.11 | −5.053 | 0 | 10.11 |
| 2019–2020 | Stress / adverse | 2 | −10.68 | −5.338 | 0 | 10.68 |
| 2019–2020 | Ordinary / threshold | 186 | −82.75 | −0.445 | 0.556 | 84.19 |
| 2019–2020 | Stress / threshold | 186 | −135.18 | −0.727 | 0.381 | 135.18 |

Each trade was monitored for at most 12 consecutive H1 hours after the next-day opening proxy. The archived source provided 182, 170, 190 and 170 scheduled clocks before opening-quote checks. Both ordinary and stress adverse rule paths stopped on reserve overruns on 27 January 2017 and 4 January 2019. Their win rates were 38.46% and 30.77% in the first split, and zero in the later split. The halt left zero accepted trades in 2018 and 2020. Later adverse controls performed better on a per-close basis. The first-split ordinary threshold path took 304 trades and the floor reserve blocked the remainder. In the later threshold split, the 25 December 2019 08:00 missing or invalid held quote left an unresolved position. Reported P/L there is realized-only. Those paths preserved the reservation and refused subsequent trades. No exit was invented. [All 32 paths and annual ledgers](../evidence/shy-usdjpy-ledgers.json.gz)

A fixed 1,000 USD base-unit position consumes the entire assumed $1,000 cap. The 40-pip stop, 20-pip gap reserve, side-specific USD conversion, modeled slippage and commission fit the opening per-trade allowance where accepted. A worse actual modeled stop can exceed the reserve and halt the path. At 13 accepted closes, $400 would require about $30.77 net per close. The highest rule closed equity across all cases was $5,009.85. No path advanced to $5,400. This rule provides no viable evidence for the evaluation target. Approved limits were unchanged.

The ETF snapshot is retrospective, with adjusted closing marks and no publication timestamps. The assumed US close-to-next-UTC-day availability is explicit. The FX clock is source-derived and overnight financing is not verified. Hourly extrema cannot prove executable stops. The 2017–2020 years were previously inspected, the sample is not independent, and the second split is development stability. Reserved years stayed closed. No broker activity or deployment occurred.

## Reproduce

Keep raw archives private. Set `ETF` to the pinned ETF CSV, `EV_H1` to the hash-pinned original EV archive and `CALENDAR` to the source-derived calendar in the prior handoff.

```bash
python -B -m unittest research/test_sp500_aud_next_asia_v1.py -v
python -B -m research.sp500_aud_next_asia_v1 "$EV_H1" --spy-csv "$ETF" --output /tmp/spy-aud-replay
cmp /tmp/spy-aud-replay/results.json evidence/spy-aud-reproduced-results.json
set -o pipefail
python -B -m research.shy_usdjpy "$ETF" "$EV_H1" "$CALENDAR" | gzip -n | cmp - evidence/shy-usdjpy-ledgers.json.gz
sha256sum -c evidence/shy-usdjpy-sha256.txt
```
