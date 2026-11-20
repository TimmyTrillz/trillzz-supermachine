# Frozen H1 local-hours development verdict

**Reject under the supplied provisional costs and account model.** All eight scenarios from the native repository runner at `4b4d2da` match the independent handoff. The rule and limits were preserved. No tuning, new strategy replay or reserved-year examination took place.

EV Trading Labs supplied the 2017–2020 AUDUSD, USDJPY and USDCHF H1 Bid/Ask aggregates. The original archive SHA-256 is `89b51e8aaaeefa4155a718834fc254fb1ff48db4518d6c2b8b278fd07e84820e`. The handoff ZIP SHA-256 is `01eefe58d3c7a93e7e255c2dbee5b14b3487edac7b39e368db402e0af18897f3`. All seven internal handoff checksums verified. The twelve EV member hashes and counts match both the supplied source audit and the independent implementation. The native loader checked strict hourly ordering, declared years, positive OHLC and the source hour inventory. A separate pass checked positive opening and closing spreads in all **74,764** rows. [EV Trading Labs attribution](https://evtradelabs.com/data)

## Native replay

| Costs | Stop case | Direction | Trades | Net USD | Expectancy USD | PF | Win rate | Closed drawdown USD |
|---|---|---|---:|---:|---:|---:|---:|---:|
| Ordinary | Threshold | Rule | 370 | −144.60 | −0.391 | 0.579 | 40.81% | 149.19 |
| Ordinary | Threshold | Reverse | 280 | −146.66 | −0.524 | 0.435 | 38.57% | 146.66 |
| Ordinary | Adverse | Rule | 283 | −107.54 | −0.380 | 0.558 | 41.34% | 112.14 |
| Ordinary | Adverse | Reverse | 278 | −145.35 | −0.523 | 0.439 | 38.49% | 145.35 |
| Stress | Threshold | Rule | 216 | −146.39 | −0.678 | 0.329 | 33.33% | 149.80 |
| Stress | Threshold | Reverse | 155 | −145.46 | −0.938 | 0.193 | 23.23% | 145.46 |
| Stress | Adverse | Rule | 214 | −146.25 | −0.683 | 0.329 | 33.64% | 149.66 |
| Stress | Adverse | Reverse | 154 | −146.32 | −0.950 | 0.195 | 24.03% | 146.32 |

Only timestamp separators differed between ledgers. After parsing timestamps, all **1,950** entry and exit records matched field for field, including direction, observed entry spread, execution reason, reserve, P/L, equity and breach flags. Annual metrics shared by both runners and all rejection counts matched. A separate pass checked no overlap or same-time risk reuse, the notional and admission caps against original opening quotes, and gross daily losses at admission. The supplied independent Python program also regenerated its JSON byte for byte. The native ledgers can be regenerated privately and are identified by SHA-256 in the aggregate evidence. [Reconciliation JSON](../evidence/h1-frozen-reconciliation.json) · [Independent replay transcript](../evidence/h1-independent-replay.txt)

The ordinary adverse rule closed at $4,892.46. The final AUDUSD short settled at 02:00 UTC on 18 July 2017 with a $7.69 modeled loss on a $6.20 reserve, triggering the halt. Its 283 closes were 142 AUDUSD and 141 USDCHF. It blocked 142 overlapping signals and rejected another 2,691 after the halt. No USDJPY trade was accepted in either original-direction adverse run. The stressed adverse rule closed at $4,853.75 on 30 May 2017. It recorded zero protection breaches, but its remaining $3.75 floor cushion was too small for subsequent reservations. Across all eight scenarios, there were no 2018–2020 trades and neither the $5,400 target nor a realized floor breach occurred. The highest closed equity across scenarios was $5,004.60. All paths failed to approach the target.

## Costs and limits of interpretation

The provisional model uses 1,000 base units, one concurrent position, $100 margin, a fixed 17:00 UTC reset, and one or two pips of slippage **per side**. Commission is $0.10 round trip ordinary and $0.20 stress. The ordinary and stressed adverse paths charged $28.30 and $42.80 respectively in modeled commission, plus the observed spread and slippage embedded in trade P/L. The $1,000 notional, $12.50/0.25% trade budget, $50 daily loss budget and $4,850 floor remain unchanged. The source-derived hourly calendar confirms the file's own timestamps and cannot independently prove session timings. Neither clock semantics nor costs, fill timing, rollover or account terms are authenticated FundedNext evidence. Hourly OHLC provides no intrabar sequence or bounds on executable slippage. The ordinary and stressed paths are separate equity trajectories, so their net USD differences also reflect differing trade counts and protection outcomes. No historical path supports a profitability claim.

## Reproduce

Unpack the verified handoff into a private directory named by `HANDOFF`. Set `H1_ZIP` to the separate private EV ZIP.

```bash
(cd "$HANDOFF" && sha256sum -c SHA256SUMS.txt)
python -B -m research.h1_local_hours "$H1_ZIP" \
  89b51e8aaaeefa4155a718834fc254fb1ff48db4518d6c2b8b278fd07e84820e \
  "$HANDOFF/h1_source_derived_calendar_DEV_ONLY.json" \
  e787e7ab3b032ebb3b06a39f8b4b080c4d1088095e11fef2da529f2afe9de778 \
  "$HANDOFF/h1_terms_PROVISIONAL_NOT_BROKER.json" \
  9ce102cc5b5f7b2e9d82e06f828756da61d32cce2dcb4b8df0f3c68488abf2e3 > "$HANDOFF/native.json"
python -B -m research.h1_reconciliation "$H1_ZIP" "$HANDOFF" "$HANDOFF/native.json"
sha256sum -c evidence/h1-frozen-sha256.txt
```

## Next distinct direction

Screen **cross-sectional, forward-implied FX carry** as a risk-premium hypothesis. The signal would come from point-in-time forward differentials, rather than a clock pattern or spot-price rule. Before preregistration, require independently dated forwards or forward points, actual long and short financing schedules, and matching verified Bid/Ask. Reject at intake if net carry and spot movement under adverse scenarios cannot cover costs, if broker holding rules disallow the implementation, or if risk-eligible opportunities cannot support the $400 arithmetic screen. The current H1 export does not contain those inputs and no carry replay was performed.
