# V7 portfolio policy (pre-registered)

Frozen 2026-11-20 by claude-opus-5-5, BEFORE `src/regression_v7.py` was run. It fixes how the frozen signal files are
turned into a risk-compliant portfolio. No strategy signal or parameter is changed, and no limit is changed.

| Rule | Frozen choice |
|---|---|
| Account | $5,000, one account per strategy (as in all prior batches) |
| Lot | 0.01 per signal (frozen research size). Broker contract: >= 0.01, step 0.01, <= 100 |
| Per-trade cash risk | <= **$12.50** (unchanged), measured as stop + entry spread + entry slip + stop slip + **5.0-pip gap allowance** (assumption), at $0.10/pip, plus commission |
| Aggregate gross notional | <= **$1,000** (unchanged), using decision-time prices; released when a position closes |
| Baskets (from spec text) | ALL_OR_NONE: S003, S007, S008, S011. INDEPENDENT: S001, S002, S005, S006, S009, S010, S012, S013 |
| Allocation when simultaneous units exceed capacity | **REJECT_ALL_ON_CONFLICT** (no unit admitted, so there is no arbitrary choice). PRIORITY_LOWEST_RISK is reported only as a diagnostic of allocation sensitivity |
| Entry policy | FAIL_CLOSED (v6). Any unfillable leg cancels its ALL_OR_NONE basket |
| Equity | Bar-by-bar marks incl. unrealised; daily loss from start-of-day equity; max DD peak-to-trough |
| Costs | BASE (as all prior batches); swap reported separately with v5 SWAP_BASE |
| Holdout | Not opened |

Expected consequence, stated in advance: one 0.01-lot EURUSD (~$1,050-1,110) or GBPUSD (~$1,210-1,320) position alone
exceeds $1,000, so those legs can never be admitted. Every ALL_OR_NONE basket containing EUR or GBP is rejected whole,
and the S011 four-leg basket ($3,490-3,720) is rejected on every date.

## Source hashes (SHA256)
    14a95f3ab2dbce74e2a2ee805163874b74dcfe4c7f9cb006ee78910a69e3a369 *src/fxlab/engine_v7.py
    6953dba033121bcf949de457867037086f9787d20f3a1720b54d348e21a2b783 *src/fxlab/portfolio_policy_v7.py
    43798b3210bcb86e93753b880b38c4617bb0c5629d2328ed3377cc7e436d3b49 *src/fxlab/engine_v6.py
    6670e84d2c9944b3512d56c172a3342288907e44391bb43f69b2b33b4824c84b *tests/test_portfolio_v7.py
