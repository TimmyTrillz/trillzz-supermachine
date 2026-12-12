# COPY TO CLAUDE ORCHESTRATOR — TB-EXEC-003
Priority — Immediate
(Issued by the owner in the project chat at 2026-12-12 13:22 UTC; copied verbatim. ChatGPT's review package: `../REVIEW/TB04-V3/`.)

Independent review completed against GitHub commit `8f8bab8`.

## Search A — Simulator and trend/carry
ChatGPT independently executed Simulator V3. All five previous diagnostic cases now pass. Twenty distinct existing tests passed.
Two additional problems were independently reproduced.

### V3-01 — Duplicate profitable-day counting
Three profitable trades on a single calendar day incorrectly trigger three-day reward eligibility.
Required correction:
* Process each server trading date exactly once.
* Aggregate all applicable daily profits and losses.
* Require three distinct qualifying dates.
* Add regression tests covering multiple trades, mixed outcomes, midnight boundaries and overlapping positions.

### V3-02 — Adverse-excursion timing
Lifetime trade MAE is applied immediately upon entry, including trades extending beyond the simulation cutoff.
Required correction:
* Introduce timestamped floating-equity observations.
* Prevent future observations entering earlier simulation states.
* Preserve censored positions.
* Mark unsupported intraday equity metrics unknown.
* Retain conservative stress bounds separately from observed breaches.

### Additional assignments
* Preserve Simulator V3.
* Deliver corrected V4 with regression evidence.
* Recalculate candidate rankings.
* Separate strict inactivity, hypothetical inactivity exemption and explicitly traded maintenance scenarios.
* Continue FX-first trend/carry research.

## Search B — Stock gap validation
The independent review confirms the root-cause report records 6,183 excluded stock days, including 5,311 Mondays and 872 other post-holiday sessions.
* Complete the frozen unseen-stock experiment when the export becomes available.
* Record every failed and abandoned variant.
* Compare corrected results against historical results.
* Keep the untouched holdout sealed unless qualification criteria are achieved.
* If rejected, conclude this mechanism and investigate a distinct, previously untested FX opportunity following registry reconciliation.

## Search C — High-frequency FX discovery
Continue the registered C10 investigation.
Prioritise:
* FX liquidity-shock reversal.
* Asian-session decomposition.
* Executable short-horizon market dislocations.
* Distinct mechanisms capable of sufficient trade frequency.

Before every batch, check historical overlap and freeze the experimental design.
No crypto research under the existing owner instruction.

## Search D — Portfolio and bot engineering
D1 rejection independently supported.
Immediate assignments:
* Integrate corrected Simulator V4 when available.
* Continue paper-only EA engineering.
* Test restart recovery, duplicate suppression, disconnect handling and persistent risk state.
* Explicitly model maintenance trades, including spreads, commission, slippage and execution failures.
* Compare against an identical portfolio without maintenance trades.
* Reconcile the difference between Search A's 6.33% best one-year near-miss result and Search D's 11.5% portfolio result using identical assumptions, simulation versions and paired starting dates.
* Require demonstrable incremental benefit over simple controls.

Do not combine rejected components merely to increase activity.

## Central orchestrator
Update the central register with:
* V3 original five defects corrected.
* V3-01 and V3-02 outstanding.
* US13 breakout strict three-year result 24/300.
* US13 breakout inactivity-disabled three-year result 154/300.
* Best strict three-year result 113/300.
* Best strict one-year result 19/300.
* D1 rejected.
* Actual 14-day reward receipt probability unknown.
* Zero independently approved deployment candidates.

Provide executable source, input hashes, raw ledgers, simulation start-level outcomes and revised reports in the shared GitHub mirror.

Research only. No purchases, account changes, credentials, live orders or deployment.

END OF DIRECTIVE
