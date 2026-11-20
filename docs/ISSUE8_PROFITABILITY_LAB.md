# Issue #8 profitability lab delivery

**NO-GO for funded execution.** Each of the three new frozen development rules failed. This milestone implements the deliverables stated in the task message. The Issue #8 API returned Forbidden and the browser URL returned 404, so exact conformance to the inaccessible issue and its references is unverified. The repository architecture, platform adapter, validation gates, provider snapshot and independent capacity audit were reviewed before implementation. [Issue #8](https://github.com/TimmyTrillz/trillzz-supermachine/issues/8) · [Independent capacity audit](https://github.com/TimmyTrillz/trillzz-supermachine/blob/6c4347d1119154508e7a63cff7f09b6bcfc33c3a/audit/5K_PROFITABILITY_CAPACITY_20261120.md)

## Why the floor and trade sizing both matter

The **$1,000 gross cap** limits the amount of currency held. At an assumed 100,000 AUD standard lot, 0.01 lot is 1,000 AUD and consumes $700 at an illustrative AUDUSD rate of 0.70. A USD-base 1,000 unit position consumes all $1,000. The **$12.50 or 0.25% equity cap** limits planned dollars lost if a position is stopped, after risk reserves and modeled costs. A modest stop can pass the loss cap even while a second lot fails notional. The reverse is possible with a wider stop or higher costs.

At 0.01-lot AUDUSD and $0.10 per pip, an illustrative 40-pip stop, 20-pip buffer, one pip exit slippage and $0.10 round-trip fee reserve $6.20. Two increments would reserve $12.40, and the equity-based cap would require $4,960 or more. In stress the same two increments reserve $12.80 and breach the hard cap even if an exposure cap could accommodate them. These are hypothetical arithmetic comparisons. Approved settings never changed.

The $400 target is 40% of the gross cap, with only $150 opening equity cushion to the floor. At 100 completed trades it requires $4 net per trade. One minimum AUD lot would need 40 net pips per close at that frequency. Existing studies show the problem is also weak edge before costs. The prior SPY clock diagnostic measured +$67.22 gross midpoint and −$246.52 after ordinary friction across the same 796 windows. Looking across more signals cannot compensate for negative expectancy. Adverse realized reserve overruns further restrict the number of executable closes. [SPY study](SP500_AUD_NEXT_ASIA_V1_VERDICT.md)

## New performance evidence

The [preregistration](../research/issue8_preregistration.json) was committed at `24e2288` before measuring returns. It froze three mechanisms: corporate credit-risk repricing via HYG/LQD and USDCHF; inflation compensation via TIP/IEF and USDJPY; and AUDUSD weekend inventory normalization. The credit regime relates to earlier risk transmission work, and the inflation proxy shares the term-rate family but targets the nominal-versus-inflation-linked differential. The weekend rule tests reopening inventory, with a different trigger from the earlier D1 shock fade. All share inspected 2017–2020 data. None is independent out-of-sample evidence.

| Candidate | Development slice | Ordinary adverse closes | Net USD | Expectancy per trade | PF | Closed drawdown |
|---|---|---:|---:|---:|---:|---:|
| Credit funding | 2017–18 | 119 | −60.02 | −0.504 | 0.632 | 78.82 |
| Credit funding | 2019–20 | 73 | −46.36 | −0.635 | 0.411 | 46.36 |
| Inflation compensation | 2017–18 | 13 | −0.54 | −0.042 | 0.980 | 10.04 |
| Inflation compensation | 2019–20 | 197 | −67.41 | −0.342 | 0.652 | 67.41 |
| Weekend inventory | 2017–18 | 24 | −7.74 | −0.323 | 0.566 | 10.96 |
| Weekend inventory | 2019–20 | 15 | −42.12 | −2.808 | 0.118 | 42.15 |

All six primary cases also lost under stress. No rule case reached $5,400. Credit and inflation adverse paths halted on an overrun in the first split and encountered unresolved held data in the second. Weekend inventory's later adverse path halted on 9 March 2020. An unresolved position retains its reservation, and reported P/L is realized only. Threshold, adverse, ordinary, stressed, fixed long, fixed short and reverse results remain separately recorded across **96 paths**, with **10,073 modeled closes** and rejected-signal rows. The ledgers include modeled entry and exit, USD conversion references, commission, reserve, equity, and annual metrics. Raw prices and ETF input files remain private. [Full compressed evidence](../evidence/issue8-ledgers.json.gz)

## Reusable lab and MT5 foundation

The lab accepts SHA-pinned EV H1, calendar and ETF inputs, restricts data to development years, uses explicit observed and entry timestamps, checks quote sides and overlapping risk, and books full settlement before latching protection. It runs the same execution and budget logic for every strategy and comparator. The USD risk day and market availability are provisional. Adjusted ETF closes do not establish historical publication timing. Relative ETF returns do not isolate credit spreads or breakeven inflation exactly. H1 extrema cannot establish tick fills.

The [MT5 paper replay foundation](../mt5/TrillzzPaperReplay.mq5) reads frozen signal rows and calculates virtual tick-side fills, stop exits, reserve overruns and realized daily loss. It has no order API and requires both the Strategy Tester and explicit enablement. Static regressions check its isolation. No MetaEditor executable is available here, so native compilation and parity are unverified. [Tester instructions](../mt5/README.md)

## Reproduce

Use the original private EV H1 ZIP and the source-derived calendar extracted from the prior handoff. The ETF snapshot is available by the pinned URL already used for the SHY run. Use the exact hashes in the preregistration.

```bash
set -o pipefail
python -B -m research.profitability_lab "$EV_H1" "$CALENDAR" "$ETF" \
  | gzip -n | cmp - evidence/issue8-ledgers.json.gz
TRILLZZ_EV_D1="$EV_D1" TRILLZZ_AUDUSD_ORIGINAL="$OCT_ZIP" python -B -m unittest discover -s tests -v
sha256sum -c evidence/issue8-sha256.txt
```

Next engineering priority is native MT5 tester verification and independently timestamped, matched tick and broker-cost evidence for any future candidate. Do not promote the three rejects, open reserved periods or run the tester on a live account.
