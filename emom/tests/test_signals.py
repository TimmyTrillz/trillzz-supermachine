import unittest
from datetime import date

from emom.signals import aggregate_scores, build_scores


def monthly(values):
    return {"frequency": "monthly", "values": values}


def quarterly(values):
    return {"frequency": "quarterly", "values": values}


def country_series(ip, retail=None, unemp=None, cpi=None, ppi=None):
    return {"IP": ip, "RETAIL": retail, "UNEMP": unemp,
            "CPI": cpi, "PPI": ppi}


class SignalTests(unittest.TestCase):
    def test_fred_month_start_observations_use_three_month_lag(self):
        decision = date(2010, 1, 31)
        # October (t-3) is available on January 1; November (t-2) is not
        # available until February 1 and must not affect the January signal.
        a = {date(2009, 9, 1): 100, date(2009, 10, 1): 120,
             date(2009, 11, 1): 10000}
        b = {date(2009, 9, 1): 100, date(2009, 10, 1): 100,
             date(2009, 11, 1): 1}
        baseline_a = {k: v for k, v in a.items() if k != date(2009, 11, 1)}
        baseline_b = {k: v for k, v in b.items() if k != date(2009, 11, 1)}
        with_late = {"A": country_series(monthly(a)), "B": country_series(monthly(b))}
        without_late = {"A": country_series(monthly(baseline_a)),
                        "B": country_series(monthly(baseline_b))}
        scores = build_scores(with_late, [decision])[decision]
        baseline = build_scores(without_late, [decision])[decision]
        self.assertEqual(scores["activity_1"], baseline["activity_1"])
        self.assertGreater(scores["activity_1"]["A"], scores["activity_1"]["B"])

    def test_quarterly_value_waits_until_quarter_end_plus_three_months(self):
        ends = [date(2023, 11, 30), date(2023, 12, 31)]
        base_a = {date(2023, 1, 1): 100, date(2023, 4, 1): 100}
        base_b = {date(2023, 1, 1): 100, date(2023, 4, 1): 100}
        late_a = {**base_a, date(2023, 7, 1): 200}
        late_b = {**base_b, date(2023, 7, 1): 50}
        data_before = {"A": country_series(quarterly(base_a)),
                       "B": country_series(quarterly(base_b))}
        data_with_late = {"A": country_series(quarterly(late_a)),
                          "B": country_series(quarterly(late_b))}
        before_scores = build_scores(data_before, ends)
        late_scores = build_scores(data_with_late, ends)
        # FRED's Q3 start date (July 1) maps to December 31 availability.
        self.assertEqual(before_scores[ends[0]]["activity_1"],
                         late_scores[ends[0]]["activity_1"])
        self.assertNotEqual(before_scores[ends[1]]["activity_1"],
                            late_scores[ends[1]]["activity_1"])

    def test_missing_component_is_dropped_and_empty_index_excludes_country(self):
        ends = [date(2010, 1, 31)]
        base = {date(2009, 7, 31): 100, date(2009, 10, 31): 110}
        data = {
            "A": country_series(monthly(base)),
            "B": country_series(monthly({date(2009, 7, 31): 100,
                                          date(2009, 10, 31): 100})),
            "C": country_series(monthly({date(2009, 7, 31): 100,
                                          date(2009, 10, 31): 90})),
            "D": country_series(None),
            "US": country_series(monthly(base)),
        }
        scores = build_scores(data, ends)[ends[0]]
        self.assertIn("A", scores["activity_1"])
        self.assertNotIn("D", scores["activity_1"])
        self.assertNotIn("D", scores["inflation_1"])
        self.assertEqual(set(scores["activity_1"]), {"A", "B", "C"})
        self.assertNotIn("US", scores["activity_1"])

    def test_rank_weights_are_dollar_neutral_and_ordered(self):
        ends = [date(2010, 1, 31)]
        data = {}
        for country, end_value in (("A", 130), ("B", 100), ("C", 70)):
            values = {date(2009, 7, 31): 100, date(2009, 10, 31): end_value}
            data[country] = country_series(monthly(values))
        weights = build_scores(data, ends)[ends[0]]["activity_1"]
        self.assertAlmostEqual(sum(w for w in weights.values() if w > 0), 1.0)
        self.assertAlmostEqual(sum(w for w in weights.values() if w < 0), -1.0)
        self.assertGreater(weights["A"], weights["B"])
        self.assertGreater(weights["B"], weights["C"])


class AggregationTests(unittest.TestCase):
    def setUp(self):
        self.positions = {
            "low_vol": {"A": 1.0, "B": -1.0},
            "high_vol": {"A": -1.0, "B": 1.0},
        }

    def test_equal_weight_during_three_year_burn_in(self):
        daily = {"low_vol": [0.01, -0.01], "high_vol": [0.02, -0.02]}
        weights, score = aggregate_scores(self.positions, daily, burn_in_days=3)
        self.assertEqual(weights, {"high_vol": 0.5, "low_vol": 0.5})
        self.assertAlmostEqual(score["A"], 0.0)
        self.assertAlmostEqual(score["B"], 0.0)

    def test_inverse_ewma_vol_after_burn_in_and_score_c(self):
        daily = {"low_vol": [0.01, -0.01, 0.01, 0.01],
                 "high_vol": [0.02, -0.02, 0.04, 0.04]}
        weights, score = aggregate_scores(self.positions, daily, burn_in_days=2,
                                          decay=0.94)
        self.assertGreater(weights["low_vol"], weights["high_vol"])
        self.assertAlmostEqual(sum(weights.values()), 1.0)
        self.assertAlmostEqual(score["A"], weights["low_vol"] - weights["high_vol"])
        self.assertAlmostEqual(score["B"], -score["A"])

    def test_aggregation_rejects_unaligned_inputs(self):
        with self.assertRaises(ValueError):
            aggregate_scores(self.positions,
                             {"low_vol": [0.1], "high_vol": [0.1, 0.2]},
                             burn_in_days=1)

    def test_late_starter_seeds_from_first_active_return_without_zero_padding(self):
        weights = {
            "established": {"A": 1.0, "B": -1.0},
            "late": {"A": -1.0, "B": 1.0},
            "no_signal": {"A": 0.0, "B": 0.0},
        }
        returns = {
            "established": [0.01] * 757,
            "late": [None] * 756 + [0.01],
            "no_signal": [0.001] * 757,
        }
        aggregation, _ = aggregate_scores(weights, returns, burn_in_days=756)
        self.assertAlmostEqual(aggregation["late"], aggregation["established"])
        self.assertNotIn("no_signal", aggregation)


if __name__ == "__main__":
    unittest.main()
