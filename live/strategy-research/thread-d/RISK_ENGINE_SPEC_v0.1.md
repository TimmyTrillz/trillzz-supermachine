# Search D -> Search A: risk engine spec v0.1 (2026-12-12). Every value is a setting.
Evidence: thread-d/results/D1_scores.csv, D2_sizing.csv; preregs thread-d/PREREG_D1/D2.

1. Risk per trade: fixed $, default $37.50 (research). D2 (12 sizing rules, A's guard limits): breach ~0% in every rule, so
   the guard works; pass odds are limited by edge x frequency, not sizing. No live size: owner's decision.
   Allowed modifiers: drawdown brake (halve risk after 3 consecutive losses until a win); Phase 2 risk/2 option.
   Forbidden (TB-EXEC-002): any increase after losses, martingale, averaging down, artificial escalation.
2. Max open = floor($150 / risk) (4 at $37.50). Total open risk <= $150 from day one (funded 3% rule).
   One position per symbol across all components. Per-component slot cap (default 2 for components holding > 5 days):
   D1 found 20-day trend holds crowd out high-frequency components.
3. Allocation: equal $ risk. Same-bar ties follow component priority list (setting); otherwise first come first served.
   Skipped signals are logged, never queued.
4. Keep-alive (switch, default OFF in research reports, both reported): no entry for 45 days -> min-lot trade on the
   cheapest-spread instrument (EURUSD 0.01), hold >= 2 min (Quick Strike), close same session, log cost (~$0.10-0.30).
   Not assumed acceptable to FundedNext.
5. Regime switch: none for now.
6. Buffers: daily realized + all open at stop + new <= $160; floor guard $4,650; kill switch at $180 day loss or equity <= $4,610.
7. Duplicate-order prevention / restarts: signal id = component|symbol|signal-bar-time. Persist engine state (day-start
   balance, open ids, trading days, last trade time, acted-on ids) to file after every change. On start, reconcile with
   broker positions (magic number + comment) before any new entry; never re-send an acted-on id; on mismatch block entries
   and alert. D will test disconnect/restart cases against your reference engine.
