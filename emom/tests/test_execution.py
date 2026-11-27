import unittest
from datetime import date

from emom.execution import (
    ExecutionState, Position, aggregate_as_of, admit_positions, check_daily_stops,
    check_risk_limits, fill_cost, make_instruments, make_position,
    pip_cost_parameters, round_trip_costs, select_basket,
)


def position(currency, risk=25.0, notional=1_000.0, margin=10.0,
             side="long", entry=1.1, stop=1.09):
    return Position(currency=currency, symbol="EURUSD", pair_side=side,
                    score=1.0, lots=0.01, entry=entry, stop=stop,
                    stop_distance=abs(entry - stop), stop_risk_usd=risk,
                    notional_usd=notional, margin_usd=margin)


class ExecutionCostTests(unittest.TestCase):
    def setUp(self):
        self.eurusd = make_instruments()["EURUSD"]

    def test_every_fill_pays_half_round_trip_commission_and_spread(self):
        entry = fill_cost(self.eurusd, "long", 1.10, 0.01, "entry")
        exit_fill = fill_cost(self.eurusd, "long", 1.11, 0.01, "exit")
        self.assertAlmostEqual(entry["commission"] + exit_fill["commission"], 0.14)
        self.assertAlmostEqual(entry["spread"] + exit_fill["spread"], 0.10)
        self.assertAlmostEqual(entry["slippage"] + exit_fill["slippage"], 0.06)

    def test_stopped_fill_uses_one_pip_stop_slippage_and_stress_swap(self):
        costs = round_trip_costs(
            self.eurusd, "long", 1.10, 1.09, 0.01,
            roll_dates=[date(2026, 11, 25)], stopped=True, swap_multiple=2.0)
        self.assertAlmostEqual(costs["commission"], 0.14)
        self.assertAlmostEqual(costs["slippage"], 0.13)
        # Missing swap defaults to -1 pip; Wednesday is charged triple, then 2x.
        self.assertAlmostEqual(costs["swap"], 0.60)
        self.assertAlmostEqual(costs["total"], sum(
            costs[key] for key in ("commission", "spread", "slippage", "swap")))

    def test_sek_nok_pip_costs_scale_by_same_date_price_ratio(self):
        specs = make_instruments()
        params = pip_cost_parameters(specs["USDSEK"], 10.50, 1.10)
        ratio = 10.50 / 1.10
        self.assertAlmostEqual(params["spread_pips"], 3.0 * ratio)
        self.assertAlmostEqual(params["base_slippage_pips"], 0.3 * ratio)
        self.assertAlmostEqual(params["stop_slippage_pips"], 1.0 * ratio)
        self.assertAlmostEqual(params["swap_long_pips"], -1.0 * ratio)
        costs_entry = fill_cost(specs["USDSEK"], "long", 10.50, 0.01,
                                "entry", eurusd_price=1.10)
        costs_exit = fill_cost(specs["USDSEK"], "long", 10.50, 0.01,
                               "exit", eurusd_price=1.10)
        self.assertAlmostEqual(costs_entry["spread"] + costs_exit["spread"],
                               3.0 * 0.1 / 1.10)

    def test_mt5_exported_sek_swap_is_not_price_scaled(self):
        specs = make_instruments({"USDSEK": {"long": -5.4, "short": 1.2}})
        params = pip_cost_parameters(specs["USDSEK"], 10.50, 1.10)
        self.assertAlmostEqual(params["swap_long_pips"], -5.4)
        self.assertAlmostEqual(params["swap_short_pips"], 1.2)


class StopAndSizingTests(unittest.TestCase):
    def setUp(self):
        self.instruments = make_instruments()

    def test_daily_close_stop_blocks_reentry_until_next_rebalance(self):
        trailing = [0.004, -0.003, 0.002, -0.001] * 3
        trade, reason = make_position("EUR", 3.0, 1.10, trailing,
                                      self.instruments)
        self.assertIsNone(reason)
        state = ExecutionState(positions={"EUR": trade})
        events = check_daily_stops(
            state, {trade.symbol: trade.stop - 0.0002}, date(2024, 2, 7),
            self.instruments)
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["reason"], "protective_stop")
        self.assertAlmostEqual(events[0]["exit_price"], trade.stop - 0.0002)
        stopped_costs = round_trip_costs(self.instruments["EURUSD"], "long",
                                         trade.entry, events[0]["exit_price"],
                                         trade.lots, stopped=True)
        self.assertAlmostEqual(stopped_costs["slippage"], 0.13)
        self.assertIn("EUR", state.stopped_currencies)
        selected, _ = select_basket(
            {"EUR": 9, "JPY": 3, "GBP": 2, "CAD": -2, "CHF": -3, "AUD": -9},
            {currency: 25 for currency in ("EUR", "JPY", "GBP", "CAD", "CHF", "AUD")},
            blocked=state.stopped_currencies)
        self.assertNotIn(("EUR", 1), selected)
        state.begin_month_end_rebalance()
        self.assertNotIn("EUR", state.stopped_currencies)

    def test_stop_volatility_and_size_infeasible_skip(self):
        trailing = [0.05, -0.05] * 6
        trade, reason = make_position("EUR", 3.0, 1.10, trailing,
                                      self.instruments)
        self.assertIsNone(trade)
        self.assertEqual(reason, "size_infeasible")
        trade, reason = make_position("EUR", 3.0, 1.10, [0.001] * 12,
                                      self.instruments)
        self.assertIsNone(trade)
        self.assertEqual(reason, "size_infeasible")

    def test_top_three_then_two_then_weakest_absolute_score_fallback(self):
        scores = {"A": -6, "B": -5, "C": -4, "D": -3, "E": -2,
                  "F": -1, "G": 1, "H": 2, "I": 3}
        # Synthetic stress values deliberately exceed the individual cap to
        # exercise fallback ordering independently from final size admission.
        risks = {currency: 80.0 for currency in scores}
        selected, skips = select_basket(scores, risks)
        self.assertEqual(selected, [])  # Remaining >$50 positions are skipped.
        self.assertTrue(any(item == {"currency": "H", "reason": "basket_risk_fallback"}
                            for item in skips))
        self.assertTrue(all(item["reason"] == "size_infeasible"
                            for item in skips if item["reason"] != "basket_risk_fallback"))

    def test_position_risk_is_checked_including_cost_reserve(self):
        trade, reason = make_position("EUR", 1.0, 1.10, [0.004, -0.003] * 6,
                                      self.instruments)
        self.assertIsNone(reason)
        self.assertLessEqual(trade.stop_risk_usd, 50.0)


class PortfolioRiskAndCausalityTests(unittest.TestCase):
    def test_risk_caps_reject_positions_at_each_limit(self):
        first = position("EUR", risk=49, notional=19_000, margin=2_400)
        second = position("GBP", risk=20, notional=2_000, margin=101)
        admitted, skips = admit_positions([first, second], 9_800, 10_000)
        self.assertEqual(admitted, [first])
        self.assertEqual(skips[0]["reason"], "risk_limit:gross_notional,margin")
        aggregate_over = [position(f"C{i}", risk=45) for i in range(7)]
        admitted, skips = admit_positions(aggregate_over, 10_000, 10_000)
        self.assertEqual(len(admitted), 6)
        self.assertEqual(skips[0]["reason"], "risk_limit:aggregate_open_risk")
        limits = check_risk_limits(9_799, 10_000, [first])
        self.assertFalse(limits["daily_loss"])
        limits = check_risk_limits(9_399, 10_000, [first])
        self.assertFalse(limits["equity_floor"])

    def test_aggregation_at_month_end_ignores_returns_after_that_date(self):
        subweights = {"a": {"EUR": 1.0, "JPY": -1.0},
                      "b": {"EUR": -1.0, "JPY": 1.0}}
        original = {"a": [0.01, -0.01, 0.015, 0.20, -0.30],
                    "b": [0.02, -0.02, 0.025, -0.40, 0.50]}
        changed_future = {"a": [0.01, -0.01, 0.015, -99.0, 99.0],
                          "b": [0.02, -0.02, 0.025, 88.0, -88.0]}
        a = aggregate_as_of(subweights, original, as_of_index=2,
                            burn_in_days=2, decay=0.94)
        b = aggregate_as_of(subweights, changed_future, as_of_index=2,
                            burn_in_days=2, decay=0.94)
        self.assertEqual(a, b)


if __name__ == "__main__":
    unittest.main()
