# Durable D1 research milestone

**Verdict:** The protected simulator is working in development. Month-end rebalancing fails the preregistered screen under the approved cap and both hypothetical caps. The macro-surprise hypothesis remains deferred.

## Accounting integrated into signal replay

`research.d1_protected` reads the SHA-pinned original D1 archive, regenerates signals from completed bars, takes the next source bar's modeled opening Bid or Ask, and sends the simulated settlement through the durable loss account. The write transaction persists equity, provider-day label, daily gross loss, pending reservation and halt. The implementation reuses the existing reservation store's SQLite transaction and account identity. It uses a separate research account table and does not reconcile broker positions or resume a replay cursor.

The shock-fade regression reuses the frozen strategy on the original input. With two pips of incremental cost and adverse daily-extreme stops, it took two trades and blocked the next **37** eligible signals after a reserve overrun on **16 March 2018**. Equity moved from $5,000 to $4,998.52, then $4,990.30, and remained at that level for every blocked signal. Realized P/L was −$9.70 and maximum closed drawdown $9.70. All three named 2020 adverse events occurred after the halt and were blocked. These results are newly generated from daily bars. The original strategy rules and historical ledgers remain available at their original commit.

A subprocess persisted a pending reservation and exited abruptly. A fresh store blocked new risk until settlement, booked a $15.53 modeled loss, and persisted the halt. A further reopen retained the halt on a later risk day. SQLite commits the settlement and halt together. The historical source date is a diagnostic risk-day label. Verified broker reset semantics and integration with live exposure reconciliation remain outside the research result.

## Distinct candidate and counterfactual sizing

The [calendar rebalancing rules](../research/calendar_d1_preregistration.json) were committed at `87eff60` before replay. The proposed mechanism is hedge and inventory rebalancing near month-end. The outgoing month's AUDUSD direction is a proxy for one-sided positioning. The study fades that proxy on the final source session. Archive dates provide the predetermined calendar; an authoritative broker session calendar and actual hedge flows are unavailable. The exercise uses development bars only and should be interpreted as a source-date diagnostic.

| Notional cap | Cost and stop case | Accepted / signals | Net USD | Expectancy USD | Profit factor | Closed drawdown USD |
|---|---|---:|---:|---:|---:|---:|
| $1,000 approved | 2 pips, threshold | 34 / 35 | −19.80 | −0.58 | 0.607 | 34.36 |
| $1,500 hypothetical | 2 pips, threshold | 34 / 35 | −27.16 | −0.80 | 0.560 | 41.72 |
| $2,000 hypothetical | 2 pips, threshold | 34 / 35 | −27.16 | −0.80 | 0.560 | 41.72 |
| All three caps, separately | 2 pips, adverse | 8 / 35 | −10.21 | −1.28 | 0.482 | 13.94 |

The same $12.50 maximum trade risk, 0.25% equity constraint, $50 daily protection, $4,850 floor, and 20-pip gap reserve apply in every case. The alternative caps allow nine threshold trades to reach 2,000 AUD at two pips cost. The $2,000 cap adds nothing beyond $1,500 because the reserve binds. At five pips of modeled cost, the approved threshold case loses $30.00 and both hypothetical threshold cases lose $38.81. The adverse case halts on 31 August 2018 in all scenarios and therefore has no 2020 sample. No case clears the preregistered gate.

The monthly schedule offers at most 12 entries a year. Reaching $400 at that frequency requires about $33.33 net per trade, or 333 net pips at the conditional 0.01-lot pip value. Even 2,000 AUD on every trade would require about 167 net pips per trade. The hypothetical sizing was available only on some trades and increased modeled losses. These arithmetic requirements and negative observed expectancy support rejection under all tested caps. No change to approved limits is proposed.

The report uses observed Bid/Ask opening, closing and daily extrema plus assumed costs, with threshold and adverse stop scenarios. D1 data cannot verify intraday fill order, gap slippage, news exposure, financing or actual holding time. These are after-modeled-cost development results, with no unseen validation or broker execution.

## Macro-surprise acquisition gate

The available archives have D1 Bid/Ask and one previously inspected month of MetaTrader ticks. They contain no time-stamped vintages of pre-release consensus forecasts or matched release-level Bid/Ask for the development years. Requests to the RBA, Federal Reserve, Investing.com calendar and Dukascopy historical data pages failed at the proxy. Official releases would help verify actual values and release times. Independently archived consensus vintages and sufficiently fine contemporaneous quotes would still be required. The acquisition status is blocked in this workspace; no macro signal proxy was constructed. [Access evidence](../evidence/macro-source-access.txt)

## Reproduce

```bash
python -B -m research.d1_protected "$EV_ZIP"
TRILLZZ_EV_D1="$EV_ZIP" TRILLZZ_AUDUSD_ORIGINAL="$ORIGINAL" python -B -m unittest discover -s tests -v
sha256sum -c evidence/d1-protected-sha256.txt
```

The [result JSON](../evidence/d1-protected-results.json) contains each settled or blocked signal, the equity trajectory, cost scenarios and separate 2018–2019 and 2020 metrics. [Test transcript](../evidence/d1-protected-tests.txt). All work is offline. Raw data, reserved evaluation years, and deployment remain outside this milestone.
