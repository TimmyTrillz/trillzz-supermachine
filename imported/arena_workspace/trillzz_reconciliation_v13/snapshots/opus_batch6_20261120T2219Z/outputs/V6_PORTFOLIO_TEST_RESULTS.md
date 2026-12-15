# Portfolio test results (engines v6 and v7)

Command: `python -m pytest -q tests -p no:cacheprovider -rxX`. Result: **59 passed, 2 xfailed (strict)**. A
machine-readable list of every test is in `outputs/V6_ACCOUNT_EQUITY_TESTS.csv` (from `outputs/v7/junit_all_tests.xml`).

**Strict xfail** means the test asserts the correct property, is run against v6, and is *required to fail*. If v6
ever passed it, the suite would error. This keeps the known v6 failures visible instead of deleting them.

| Requirement | Test (tests/test_portfolio_v7.py) | Engine | Result | Hand-calculated expectation |
|---|---|---|---|---|
| All-or-none basket | test_v7_four_leg_basket_rejected_whole_under_1000_cap | v7 | PASS | $650+1,100+1,270+600 = $3,620 > $1,000, so all 4 legs rejected |
| (same property) | test_v6_four_leg_basket_rejected_whole_under_1000_cap | v6 | **XFAIL (defect)** | v6 admits AUDUSD only |
| Label/order invariance | test_v7_allocation_invariant_to_symbol_labels | v7 | PASS | relabelled pairs, same (empty) admitted set |
| (same property) | test_v6_allocation_invariant_to_symbol_labels | v6 | **XFAIL (defect)** | admitted price level changes 0.65 to 0.60 with labels |
| Order invariance | test_v7_order_invariance_basket_and_independent | v7 | PASS | 5 random permutations give identical outcomes |
| Independent signals | test_v7_independent_signals_execute_independently | v7 | PASS | two non-overlapping $650 trades both admitted |
| Deterministic allocation | test_v7_simultaneous_conflict_rejects_all_deterministically | v7 | PASS | $650+$600 > $1,000 simultaneous, so both rejected, in either order |
| Pre-registered alternative | test_v7_priority_rule_is_order_invariant_and_documented | v7 | PASS | lower cash risk (NZD) admitted in either order |
| Minimum lot / contract | test_lot_constraints | v7 | PASS | 0.005 and 0.015 rejected; 0.01, 0.02 accepted; >100 rejected |
| Cash risk incl. costs and gaps | test_cash_risk_includes_costs_and_gap_allowance | v7 vs v6 | PASS | 110-pip stop = $11.71; 118-pip stop = $12.51 > $12.50 rejected (v6 admitted at $11.80) |
| Basket leg risk | test_basket_leg_risk_failure_rejects_whole_basket | v7 | PASS | one $13.71 leg rejects the basket |
| Unfilled basket leg | test_basket_with_unfillable_leg_is_cancelled_entirely | v7 | PASS | missing NZD fill bar cancels both legs |
| Rejected vs open in equity | test_rejected_orders_never_enter_equity_and_open_positions_do | v7 | PASS | open AUD +16.9 pips = $1.69 - $0.07 = **$1.62 unrealised**, equity $5,001.62; rejected EUR contributes 0 |
| Daily and max drawdown | test_equity_daily_and_max_drawdown_hand_calc | v7 | PASS | SELL into +1 pip/bar for 6 bars gives realised -$0.68 = max DD = max daily loss |
| Currency concentration | test_currency_concentration_report | v7 | PASS | one AUD BUY: AUD +$650, USD -$650 |

Earlier suites (v1-v6, batch 3) remain and pass unchanged: 5 + 13 + 5 + 12 + 3 + 8 = 46.

**Known limitation:** the 5-pip gap allowance is an assumption. The observed maximum stop-gap overshoot in the
development data was 22.7 pips (S001 EURUSD), so the allowance does not bound worst-case gap risk. It is reported, not
silently changed.
