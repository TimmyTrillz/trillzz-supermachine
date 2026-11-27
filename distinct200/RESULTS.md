# Results for 200 different FX strategies

**Decision on 27 November 2026 — zero reached +$400 after costs.** All 200 entry rules generated a nonempty historical trade stream, and all 200 aggregate stressed signal streams were distinct. There was no matched date/direction duplicate among nonempty sleeves using the same instrument and execution profile. The rules include related concepts grouped into ten families.

## Test scope

- 160 rules were tested individually on AUDUSD, EURUSD, GBPUSD and NZDUSD. Forty rules read simultaneous signals from three pairs. Each of those rules was tested with each of EURUSD, GBPUSD and NZDUSD as its execution instrument. This produced 760 strategy and market combinations.
- The offline bid/ask replay read 95,159,342 source quote rows in 63 monthly archives. It modeled 28,105 trades across both execution-cost models. Some trades share the same quotes and dates.
- I used 180-weekday challenge windows with $12.50 planned risk and tested the two phases on fresh balances. Each cost model had 85,280 overlapping paths across all sleeves. No route passed Phase 1 or both phases. A 60-day inactivity sensitivity produced the same decision.
- I separately removed the 180-weekday cutoff and started from every weekday in each continuous dataset segment of at least 35 weekdays. That produced 247,600 overlapping Phase 1 starts per cost model. No route reached +$400 with the longer window and 60-day inactivity either. These overlapping paths are descriptive counts.

## Closest results

| Rule and instrument | What it achieved | Why it did not advance |
|---|---|---|
| GBPUSD bid/ask updates disagree (126) | Highest Phase 1 gain of **+$101.60 base / +$89.60 stressed** | **−$173.65 base / −$256.30 stressed** over its full test |
| EURUSD skew-pressure contraction (62) | **+$50.20 base / +$21.85 stressed** across **45 trades**. The two stressed chronological blocks made **+$20.65** and **+$1.20**. | Too few trades, did not clear the multiple-testing gate, and best stressed Phase 1 gain was **+$14.00** |
| AUDUSD fitted-trend flattening fade (17) | Least negative stressed result among adequately sampled sleeves, with **108 trades** | **−$9.99 base / −$50.46 stressed** |

698 market combinations generated trades in both models. Only 21 met the minimum sample gate, covering 10 distinct entry rules. Twenty-eight were positive in both chronological blocks and cost models. None met both the sample gate and the positive-performance gate. No sleeve cleared the full promotion criteria. The highest pooled stressed result was +$34.65 on only 17 GBPUSD trades, with a losing second block.

## Reproduction and limits

Run `python -B distinct200/data.py` followed by `python -B distinct200/score.py` from the workspace. The first step builds causal market windows from the existing archives. The second evaluates the catalog and writes the result and ledger. I reconciled each sleeve's trade counts, chronological net P&L and challenge results against the compressed ledger.

I corrected zero-opportunity rules using only feature and quote-coverage counts before reading P&L. The final expressions were frozen for scoring. The periods were already used elsewhere in the project, and failure to clear the multiple-testing gate further limits the positive pockets. The prospective 1 November 2026 onward data stayed sealed. Coverage filtering uses the observed quote path retrospectively. Commission models the published forex rate. GBP-, NZD- and AUD-specific news and actual FundedNext venue execution remain unverified. All results are simulations.

[Exact 200-rule catalog](CATALOG.txt) · [Scope and gates](PROTOCOL.md) · [760-row scorecard](SCORECARD.csv) · [Full metrics](RESULTS.json) · [Trade ledger](TRADES.csv.gz) · [Uncapped Phase 1 replay](UNCAPPED-PHASE1.json) · [FundedNext targets](https://fundednext.com/general-rules/cfds/trading-objectives) · [FundedNext forex commission basis](https://fundednext.com/general-rules/cfds/symbols-and-conditions)
