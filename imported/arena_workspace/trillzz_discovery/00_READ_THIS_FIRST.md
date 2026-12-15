# TRILLZZ Independent Discovery Lab — Batch D1

**Verdict: no tradeable edge established. No strategy is ready for your FundedNext challenge.**

We tested three new, fixed research ideas on the supplied historical 2023–24 development data. None qualifies for protected final-holdout testing or deployment. We did not use R01 price data or inspect 2025+ prices.

## What did we test?

| Branch | Idea | Trades | Base P&L | Stressed-cost P&L | Decision |
|---|---|---:|---:|---:|---|
| D1-B | GBPUSD-to-AUDUSD delayed response | 9 | +$2.70 | +$1.17 | **Inconclusive: far too few events** |
| D1-C | Weekend-gap reversal | 5 | +$0.71 | −$0.14 | **Inconclusive; fails stress** |
| D1-F | Friday reversal after a large earlier-week move | 38 | +$3.94 | −$1.19 | **Reject under frozen stress gate** |

Amounts are simulated USD at a fixed 0.01 lot, using assumed costs—not profits earned. Dollar amounts and risk do not establish account safety. For D1-F, base after-cost average was +$0.104 per trade with a descriptive event bootstrap 95% interval approximately **−$0.62 to +$0.83**; this range includes both losing and winning outcomes. It assumes events are independent, an assumption we have not proved. Its 2024 base result was −$1.90. For nine and five events, a profit factor or win rate would be particularly misleading; no bootstrap interval is reported for under 20.

The earlier A1 previous-day reversal lost $36.73 base and $54.76 stressed across 107 trades and is recorded in the session ledger. These results do not disprove each economic mechanism generally; they reject or leave unresolved the *fixed implementations* we tested.

## Meaning for your goal

A green result from 9 trades is not a winning bot. At roughly nine recorded opportunities in two years, even the simulated $2.70 is not evidence of a usable path to a $400 challenge target. Do not increase lot size to turn weak evidence into a larger backtest number.

The independent research shortlist is **D1-B as an idea to investigate on substantially longer development history**, not as a funded candidate. D1-C needs better opening data and also failed the cost stress. D1-F is rejected as specified. Two more new ideas are listed as blocked on missing inputs in the hypothesis register. No branch currently merits opening the protected final holdout.

## What is real and what is not

- Three standalone new specifications were written to `01_PREREGISTRATION.md` and hashed before the test. The record's SHA-256 is shown in `results.json`.
- The executable `discovery.py` was run in this environment. It loads only the clean-baseline AUDUSD and GBPUSD data, with an explicit guard against timestamps after 2024.
- Eight synthetic tests passed, including side/cost calculation, both-stop-and-target ambiguity, a missing bar, gap stop, size caps and a causal signal test. Passing tests does **not** establish that the whole simulator is correct.
- Research was run with 1.5-pip base spread and 3-pip stress spread, plus assumed slippage and commission. They are research assumptions, not observed FundedNext execution costs. Ask prices are reconstructed from bid-only bars; stops and intrabar paths remain uncertain.
- The entry bar open assumes immediate execution as soon as a completed signal bar is available; this can be optimistic. Missing forward bars censor a still-open position instead of creating a hindsight fill. Zero test signals were censored here. Missing input-history exclusions are counted in `results.json`.
- 2023–24 were already examined by the wider project, so neither year is clean confirmation for new ideas. There is no final validation result in this package.
- Only one trade per event and per branch was evaluated; this is not a combined-portfolio model. Closed-trade drawdown in `results.json` is not worst intraday equity and cannot prove FundedNext compliance. Stops can slip and do not cap guaranteed losses.
- The old $1,000 gross-notional limit and $12.50 nominal stop-risk limit are project-internal constraints, not established FundedNext rules. Their presence is not permission to trade.
- The project received no original Opus backtest engine/test suite. This code is a separate implementation, not a reproduction of the prior reports.

## Files

- `02_HYPOTHESIS_REGISTER.md`: ranked ideas, differences from earlier research, evidence needs and blocked ideas.
- `01_PREREGISTRATION.md`: fixed signals, assumptions, risk checks and rejection criteria.
- `session_trial_ledger.csv`: A1 and three D1 branches; base and stress. The original historical 108-row ledger was not supplied as a standalone file and is not silently merged.
- `D1-B_base_events.csv`, etc.: individual signals, fills and outcomes for all three ideas under both cost assumptions.
- `results.json`: year-by-year metrics, assumed-cost stress, sample count, descriptive uncertainty and skipped-input/censor counts.
- `discovery.py`, `test_discovery.py`: reproducible source and tests. Requires Python, pandas and NumPy and the supplied clean-baseline AUDUSD/GBPUSD CSVs under `/home/user/uploads`; these data files are not bundled. Run `python -m unittest -v test_discovery` then `python discovery.py` from this folder.

## What would let this research progress?

1. More **development** M15 history from a documented provider, plus timestamps/timezone and preferably executable bid/ask data. Keep any chosen final holdout sealed.
2. FundedNext-specific MT5 symbol and cost specifications, plus written permission for the proposed EA and strategy. No credentials.
3. Original complete historical trial CSVs from all branches if available, to reconcile the full number of strategies tried and identify duplicates.
4. Only after a new frozen candidate survives reliable development data, execution/rule checks and genuinely unseen chronological validation should a one-time protected holdout be considered.

Do not purchase the EA add-on or deploy any strategy as a result of this batch.
