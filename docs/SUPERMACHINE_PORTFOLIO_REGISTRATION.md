# SUPERMACHINE single-slot portfolio research

This registration covers only the $5,000 SUPERMACHINE account. All signals use USD/CHF, USD/JPY and USD/CAD HistData bid/ask quotes. HistData is a research feed. FundedNext specs, execution and financing remain unverified.

## Frozen hypotheses

Use the last positive-spread midpoint in the minute strictly before 12:00 UTC and 15:10 UTC on each weekday. Reject feature quotes with a spread greater than three basis points of midpoint. Require both marks on every pair. Compute the proportional midpoint move for each pair.

1. **Broad USD continuation.** All three moves must be at least ten basis points in the same direction. Trade with the largest absolute move.
2. **Isolated USD dislocation.** A pair's move must differ from the median move of all three by at least 25 basis points and its own move must have the same sign as that difference. Fade the largest absolute difference. This rule targets relative overshoots, including those during a broader USD move.

Break pair ties alphabetically. A standalone strategy gets one position. In the combined simulation, the continuation order has priority if both strategies signal at 15:10 UTC. The existing position, if any, retains the slot. A lower-priority signal does not replace a rejected higher-priority signal. Queue a timed close at 19:00 UTC. Use 100 ms latency and a 30-second entry window. Round the stop away from the decision ask for a buy or bid for a sell by 35 basis points of decision midpoint, on the configured tick grid. Keep the timed close pending and allow a valid stop to act first.

## Cost, evidence and decision rules

Use the existing illustrative USD-base FX contracts, each 100,000 units per lot, with the illustrative 0.01-lot minimum and step. At 0.01 lot each trade uses exactly $1,000 USD base exposure. Keep $5,000 starting equity, $1,000 total notional, one position, the $12.50 planned cost-inclusive trade ceiling, the $50 daily pause and the $4,850 shutdown. Baseline uses historical spread, $4 per lot per side, one adverse tick per side and $8 per lot per overnight unit. Stress doubles commission, slippage and financing. Use the existing 20-tick planned gap allowance, and allow actual gap losses to exceed it. For planned same-day trades the model reserves any scheduled pre-exit rollover. Any unexpectedly accrued rollover still affects settlement. A feed ending with an unpriced position invalidates that replay.

Development is October 2021. Before running later dates, require at least five raw signals and an optimistic, after-spread and stress-friction movement estimate that projects to $400 over 252 weekdays at the observed signal rate. This estimate grants the full modeled lot, best admissible prices, favorable ordering and optional omission of losses. It is a rejection screen. The fixed comparison is July–September 2026, excluded from rule design and screening, but present in previous unrelated studies. It is retrospective, not a prospective holdout. Run at most one baseline and one stressed replay for each passing standalone and the frozen combination of passing strategies. Run the combination only when two strategies pass. Flat account is the lower benchmark. Rank by stressed net; admit a second strategy to the portfolio only if it improves stressed net or reduces marked drawdown without reducing stressed net or target progress.

Recheck decisions using quote prefixes strictly before the two mark cutoffs. Report actual executed trade count, stressed net, observed floating drawdown, breaches, peak realized progress toward $400 and stressed P&L excluding the top three UTC exit days. A Phase 1 pass requires at least two server trading days on entries, sufficient after-cost realized equity, no risk or provider breach, and positive stressed net after removing the three best sessions. A research result must also earn $400 in a newly frozen untouched broker holdout and reproduce independently before eligibility for an MT5 demo candidate. Phase 2 starts on a fresh $5,000 account only after a valid Phase 1 pass and its server-day reset.

## Standing multi-session reversal

Keep the separately registered reversal rules. Revisit only its 15 frozen development signals. Use the eight preserved monthly archives and the fixed illustrative 0.01 lot grid to compute the optimistic movement available after spread and stressed trading friction. Give favorable quotes, optional skips, and no financing debit in the capacity bound, since actual historical charges or credits are unknown. Report the resulting $400 budget comparison separately. An illustrative pass keeps the hypothesis pending until the same check clears with the verified FundedNext lot grid and applicable financing.
