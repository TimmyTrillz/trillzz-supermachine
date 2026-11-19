# D1 adverse loss accounting and research gate

**Verdict:** The monthly configuration, the D1 breakout and the D1 shock fade remain rejected. No new candidate cleared the data and economic gate.

## Observed defects and adverse-price risk

The audit re-read all eight original scenario ledgers and recomputed every equity balance and terminal P/L. The frozen results and strategy code are preserved. The original replay reserved stop distance plus costs and 20 gap pips. It booked the actual modeled P/L, but never compared realized loss with the reservation or effective entry cap. Its $50 test used the single closing loss. That happened to cover the one-position, one-close-per-source-day D1 rules, but the implementation did not support gross-loss aggregation across multiple trades. As a result it could keep admitting exposure after a reserve or trade-cap breach.

| Shock fade, two-pip adverse scenario | Entry reserve | Effective entry cap | Modeled loss | Over reserve |
|---|---:|---:|---:|---:|
| 13 March 2020 | $8.4762 | $12.4520 | $15.53 | $7.0538 |
| 19 March 2020 | $11.1552 | $12.4132 | $28.84 | $17.6848 |
| 2 June 2020 | $7.3589 | $12.3411 | $14.13 | $6.7711 |

These closes were on separate source days. Each exceeded its reserve and entry cap. None alone exceeded the $50 daily cap or breached the equity floor. The adverse daily extreme is a modeled stress price. The D1 records cannot establish that the stop would have slipped by that amount, that a gap occurred, or that these fills were unavoidable. A real stop can lose more than a fixed gap reserve. The remedy is to account for overshoots and block further risk while investigating, while also requiring a sourced adverse-fill model before admitting risk. No stop-price guarantee is implied.

The new offline account component admits only against the existing $1,000 notional, $12.50/0.25% trade risk, $50 daily gross-loss and $4,850 floor budgets. Settlement records full P/L before classifying an overrun. Profits do not replenish gross daily loss capacity. Any reserve, entry cap, daily cap or floor breach latches a halt for the life of the account object. The component requires an explicit risk-day label. It is exercised in governed ledger replay. Actual provider-day reconciliation and persistence of a halt across restarts remain prerequisites for integration with a broker or the durable reservation store.

In the two-pip adverse shock-fade trace, a reserve overrun already occurred on 16 March 2018. The governed replay ends after two closes at $4,990.30. The remaining 37 historical rows, including the three named 2020 cases, are forensic evidence of what the old path allowed. They are replayed individually in the regression suite to verify that every overshoot is booked and triggers a halt. [Eight-scenario audit](../evidence/d1-loss-audit.json)

## Pre-backtest research gate

The next mechanism worth screening is slow repricing after major scheduled macro surprises, with entry after the restricted news window and after spreads recover. The falsifiable claim is that a prespecified surprise direction predicts subsequent executable price movement after ordinary and stressed costs. A same-clock unsigned control and sign reversal help distinguish information from generic session drift. Reject it before a strategy replay if the lower estimate of directional movement cannot cover costs or if too few opportunities remain after news, overlap, notional and stop-risk filters. This is a research lead, with no frozen trading parameters or performance results.

Under the conditional $0.10/pip minimum lot the target costs 4,000 net pips. Over a declared research horizon, 50 independent risk-eligible opportunities require 80 net pips each, 100 require 40, and 200 require 20. The implemented arithmetic gate uses independently supported opportunity counts and a conservative net-pip estimate. Passing indicates arithmetic capacity and leaves target-before-floor probability open. Pooling AUD and USD events cannot count overlapping risk as separate capacity.

The workspace has daily development bars and one previously inspected October tick archive. There is no point-in-time surprise/consensus history, verified matching session clock, independent multi-period bid/ask ticks, broker fill evidence or verified spread-recovery sample. Those inputs block even the mechanistic screen. The research intake should cover calm, stressed, and different rate regimes in authorized development years. Only after feasibility should the rules, execution assumptions, and chronological validation plan be frozen. Reserved years stay closed.

## Reproduce

GitHub returned HTTP 403 for the Issue #6 comments API and 404 for the web endpoint. The exact audit comment remains unavailable. The calculations above are independently reproducible from the preserved ledgers.

```bash
python -B -m research.d1_loss_audit
TRILLZZ_EV_D1="$EV_ZIP" TRILLZZ_AUDUSD_ORIGINAL="$ORIGINAL" python -B -m unittest discover -s tests -v
sha256sum -c evidence/d1-loss-sha256.txt
```
