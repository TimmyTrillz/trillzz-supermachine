# Close offline liquidity withdrawal

**NO-GO.** The frozen liquidity-withdrawal rule received zero orders. No after-cost strategy return was scored, and there was no measured progress toward $400. The original October same-clock drift rule remains closed. Broker-gated sign-transition and the sealed periods were left alone.

## October payoff diagnosis

Repriced only the 48 saved October entry-to-exit paths. The median gross move at each path's best modeled net liquidation was $0.67, below the $0.73 net required at observed frequency before deducting any friction. Median spread was $0.085, adverse slippage $0.040, commission $0.16 and financing zero. Median total friction was $0.29 and median favorable net was $0.40. Eleven paths had zero positive after-cost liquidation opportunity. The best three accounted for $10.24 of the $32.31 total stop-aware bound, about 32%. That total amounted to $7.34/week over 22 weekdays. The earlier $4.39/week was the product of observed fill frequency and the median favorable move. The bound and median proxy measure different things.

## New dated test

Use the [original rule](SUPERMACHINE_LIQUIDITY_WITHDRAWAL_REGISTRATION.md) and the [preregistered data fallback](SUPERMACHINE_LIQUIDITY_WITHDRAWAL_DATA_FALLBACK.md). December could not be acquired. The separate September 2021 sample contained 21 weekdays and 315 complete pair-slot panels. The source contained 31,738 one-sided withdrawals meeting the adjacency check. None met the frozen two-basis-point widening trigger from an eligible pre-withdrawal quote. Removing the activity filter still yielded no signals. Required net per fill cannot be computed at zero fills. Neither variant has a per-trade cost or payoff distribution. The aggregate on their empty ledgers is $0.

For context after the zero-fill finding, a separate descriptive account selected the cheapest decision-time relative spread and bought USD at each of the same clocks. It used the same router, costs and stops without either signal filter. It filled 62 slots, of which 57 had timely paths. Five paths are excluded from the timely bound, including one timed exit more than 30 seconds late. The 57 timely paths amounted to 13.57 per week and required $0.59 net each at the $7.94 hurdle. Their favorable median was $0.47 and their stop-aware total was $39.29 across the block, or $9.35/week. The timely distribution had P10 $0.00, P25 $0.07, P75 $1.02, P90 $1.61, P95 $2.44 and maximum $3.77. Median costs at those best exits were $0.027 spread, $0.036 modeled slippage, $0.16 commission and zero financing. Full distributions, endpoint observations, gap flags and costs stay in the private evidence. This account supplies evidence of underlying movement and does not validate a direction rule.

Close the quote-withdrawal mechanism at its frozen settings. A future test can start with directly observable midpoint activity as a movement screen, with a separate registered directional hypothesis. The rare spread-widening event blocked all entries in this test. Do not lower its threshold on September to manufacture sample size. November, the sealed months and the independent confirmation block were not opened.

## Reproduce

Place the five original September 2021 HistData bid/ask ZIPs in `$work/liquidity-withdrawal` with the fixed illustrative model under `$work/five-year/base.json`. Run from the offline branch with Python 3.11 or later and IANA time-zone data. [HistData archive](https://www.histdata.com/download-free-forex-historical-data/)

```powershell
python supermachine_liquidity_withdrawal.py "$work" --fallback --context > "$private/supermachine-liquidity-withdrawal-audited.json"
python -m unittest discover -s tests
```
