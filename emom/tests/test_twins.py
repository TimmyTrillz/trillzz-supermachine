import unittest
from datetime import date

from emom.execution import InstrumentSpec, make_instruments
from emom.twins import generate_direction_twins, simulate_position_path


def synthetic_trades():
    return [
        {"trade_id": "jan-EUR", "currency": "EUR", "symbol": "EURUSD",
         "entry_date": "2020-01-31", "entry_price": 1.10, "actual_side": "long",
         "lots": 0.01, "stop_distance": 0.01, "month_end_date": "2020-02-28",
         "daily_closes": {"2020-02-03": 1.08, "2020-02-04": 1.12,
                           "2020-02-28": 1.10},
         "swap_roll_dates": []},
        {"trade_id": "feb-JPY", "currency": "JPY", "symbol": "USDJPY",
         "entry_date": "2020-02-28", "entry_price": 150.0, "actual_side": "short",
         "lots": 0.01, "stop_distance": 1.0, "month_end_date": "2020-03-31",
         "daily_closes": {"2020-03-02": 149.5, "2020-03-31": 149.0},
         "swap_roll_dates": [date(2020, 3, 4)]},
    ]


class PathConsistentTwinTests(unittest.TestCase):
    def setUp(self):
        self.instruments = make_instruments()

    def test_flipped_twin_stops_on_its_own_side_and_a_different_day(self):
        trade = synthetic_trades()[0]
        actual = simulate_position_path(trade, "long", self.instruments)
        flipped = simulate_position_path(trade, "short", self.instruments)
        self.assertEqual(actual["exit_reason"], "protective_stop")
        self.assertEqual(actual["exit_date"], date(2020, 2, 3))
        self.assertEqual(flipped["exit_reason"], "protective_stop")
        self.assertEqual(flipped["exit_date"], date(2020, 2, 4))
        self.assertNotEqual(actual["exit_date"], flipped["exit_date"])

    def test_twins_preserve_actual_open_positions_but_replay_own_stops(self):
        trades = synthetic_trades()
        result = generate_direction_twins(trades, self.instruments,
                                           n_twins=10_000, seed=20261127)
        self.assertEqual(result["n_twins"], 10_000)
        self.assertEqual(result["seed"], 20261127)
        self.assertEqual(result["trade_count_per_twin"], len(trades))
        self.assertEqual(result["entry_dates"], [row["entry_date"] for row in trades])
        self.assertEqual(result["symbols"], [row["symbol"] for row in trades])
        self.assertEqual(result["lots"], [0.01, 0.01])
        self.assertEqual(result["entry_prices"], [1.10, 150.0])
        self.assertEqual(result["stop_distances"], [0.01, 1.0])
        self.assertEqual(len(result["twin_net_distribution"]), 10_000)
        self.assertEqual(set(result["twin_percentiles"]), {5, 25, 50, 75, 95})
        self.assertGreaterEqual(result["one_sided_p"], 1 / 10_001)
        self.assertLessEqual(result["one_sided_p"], 1.0)
        self.assertEqual(result["flagged_twins"], 0)
        self.assertTrue(any(
            twin["jan-EUR"]["side"] == "short"
            and twin["jan-EUR"]["exit_date"] == "2020-02-04"
            for twin in result["direction_examples"]))

    def test_twin_generator_randomizes_even_when_given_actual_run_rows(self):
        opened_rows = [simulate_position_path(trade, trade["actual_side"],
                                              self.instruments)
                       for trade in synthetic_trades()]
        self.assertEqual(opened_rows[0]["side"], "long")
        self.assertEqual(opened_rows[0]["actual_side"], "long")
        result = generate_direction_twins(
            opened_rows, self.instruments, n_twins=10_000, seed=20261127)
        self.assertTrue(any(twin["jan-EUR"]["side"] == "short"
                            for twin in result["direction_examples"]))

    def test_requires_at_least_ten_thousand_twins(self):
        with self.assertRaises(ValueError):
            generate_direction_twins(synthetic_trades(), self.instruments,
                                      n_twins=9_999)

    def test_over_fifty_twin_position_is_held_and_flagged(self):
        instrument = InstrumentSpec(
            symbol="EURUSD", currency="EUR", usd_is_base=False,
            pip_size=0.0001, spread_pips=1.0,
            swap_long_pips=-100.0, swap_short_pips=1.0,
            swap_source="synthetic asymmetric swap",
        )
        trade = {"trade_id": "carry-sensitive", "currency": "EUR",
                 "symbol": "EURUSD", "entry_date": "2020-01-31",
                 "entry_price": 1.10, "actual_side": "short", "lots": 0.01,
                 "stop_distance": 0.004, "month_end_date": "2020-02-28",
                 "daily_closes": {"2020-02-03": 1.10,
                                   "2020-02-28": 1.10},
                 "swap_roll_dates": []}
        result = generate_direction_twins(
            [trade], {"EURUSD": instrument}, n_twins=10_000, seed=20261127)
        self.assertGreater(result["flagged_twins_share"], 0.4)
        self.assertLess(result["flagged_twins_share"], 0.6)
        self.assertGreater(result["flagged_positions_share"], 0.4)


if __name__ == "__main__":
    unittest.main()
