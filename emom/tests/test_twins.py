import unittest

from emom.twins import generate_direction_twins


def synthetic_trades():
    return [
        {"trade_id": "m01-EUR", "entry_date": "2020-01-31",
         "exit_date": "2020-02-28", "lots": 0.01, "risk_usd": 25,
         "notional_usd": 1_100, "margin_usd": 11,
         "gross_long_usd": 8.0,
         "daily_gross_long_by_date": {"2020-01-31": 0.0,
                                      "2020-02-28": 8.0},
         "stressed_costs_by_side": {"long": 2.0, "short": 2.4},
         "observed_side": "long"},
        {"trade_id": "m01-JPY", "entry_date": "2020-01-31",
         "exit_date": "2020-02-28", "lots": 0.01, "risk_usd": 24,
         "notional_usd": 1_000, "margin_usd": 10,
         "gross_long_usd": -4.0,
         "daily_gross_long_by_date": {"2020-01-31": 0.0,
                                      "2020-02-28": -4.0},
         "stressed_costs_by_side": {"long": 1.8, "short": 2.1},
         "observed_side": "short"},
        {"trade_id": "m02-EUR", "entry_date": "2020-02-28",
         "exit_date": "2020-03-31", "lots": 0.01, "risk_usd": 25,
         "notional_usd": 1_100, "margin_usd": 11,
         "gross_long_usd": 5.0,
         "daily_gross_long_by_date": {"2020-02-28": 0.0,
                                      "2020-03-31": 5.0},
         "stressed_costs_by_side": {"long": 2.0, "short": 2.5},
         "observed_side": "short"},
    ]


class DirectionTwinTests(unittest.TestCase):
    def test_requires_at_least_ten_thousand_twins(self):
        with self.assertRaises(ValueError):
            generate_direction_twins(synthetic_trades(), observed_net=0,
                                     n_twins=9_999)

    def test_twins_keep_schedule_sizing_cost_model_and_risk_limits(self):
        trades = synthetic_trades()
        result = generate_direction_twins(trades, observed_net=1.0,
                                           n_twins=10_000, seed=712)
        self.assertEqual(result["n_twins"], 10_000)
        self.assertEqual(result["trade_count"], len(trades))
        self.assertEqual(result["entry_dates"], [row["entry_date"] for row in trades])
        self.assertEqual(result["exit_dates"], [row["exit_date"] for row in trades])
        self.assertEqual(result["lots"], [row["lots"] for row in trades])
        self.assertEqual(result["risk_usd"], [row["risk_usd"] for row in trades])
        self.assertEqual(result["notional_usd"], [row["notional_usd"] for row in trades])
        self.assertEqual(result["margin_usd"], [row["margin_usd"] for row in trades])
        self.assertEqual(result["fixed_exposure_breaches"], [])
        self.assertEqual(len(result["net_distribution"]), 10_000)
        self.assertEqual(len(result["stress_cost_total_distribution"]), 10_000)
        self.assertTrue(any("long" in twin.values() and "short" in twin.values()
                            for twin in result["direction_examples"]))
        self.assertGreaterEqual(result["one_sided_p"], 1 / 10_001)
        self.assertLessEqual(result["one_sided_p"], 1.0)

    def test_fixed_seed_reproduces_the_distribution(self):
        trades = synthetic_trades()
        first = generate_direction_twins(trades, observed_net=0.5,
                                          n_twins=10_000, seed=99)
        second = generate_direction_twins(trades, observed_net=0.5,
                                           n_twins=10_000, seed=99)
        self.assertEqual(first["net_distribution"], second["net_distribution"])
        self.assertEqual(first["one_sided_p"], second["one_sided_p"])

    def test_risk_breaches_are_counted_under_the_same_limits(self):
        trades = synthetic_trades()
        trades[0]["risk_usd"] = 51.0
        result = generate_direction_twins(trades, observed_net=-999,
                                          n_twins=10_000, seed=5)
        self.assertEqual(result["fixed_exposure_breaches"], ["per_position"])
        self.assertEqual(result["trade_count"], 3)

    def test_daily_floating_and_closed_loss_limits_are_evaluated(self):
        trade = synthetic_trades()[0]
        trade["gross_long_usd"] = -700.0
        trade["daily_gross_long_by_date"] = {
            "2020-01-31": 0.0, "2020-02-10": -250.0,
            "2020-02-28": -700.0,
        }
        result = generate_direction_twins([trade], observed_net=-999,
                                          n_twins=10_000, seed=51)
        self.assertGreater(result["daily_loss_breach_twins"], 0)
        self.assertGreater(result["equity_floor_breach_twins"], 0)


if __name__ == "__main__":
    unittest.main()
