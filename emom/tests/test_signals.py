import unittest
from datetime import date

from emom.signals import build_scores


def monthly(values):
    return {"frequency": "monthly", "values": values}


def quarterly(values):
    return {"frequency": "quarterly", "values": values}


def country_series(ip, retail=None, unemp=None, cpi=None, ppi=None):
    return {"IP": ip, "RETAIL": retail, "UNEMP": unemp,
            "CPI": cpi, "PPI": ppi}


class SignalTests(unittest.TestCase):
    def test_monthly_observation_after_lag_does_not_affect_signal(self):
        ends = [date(2010, 1, 31), date(2010, 2, 28)]
        a = {date(2009, 7, 31): 100, date(2009, 10, 31): 120,
             date(2009, 11, 30): 10000}
        b = {date(2009, 7, 31): 100, date(2009, 10, 31): 100,
             date(2009, 11, 30): 1}
        data = {"A": country_series(monthly(a)), "B": country_series(monthly(b))}
        scores = build_scores(data, ends)
        # November observations are not available at either Jan/Feb signal date.
        self.assertGreater(scores[ends[0]]["activity_1"]["A"],
                           scores[ends[0]]["activity_1"]["B"])

    def test_quarterly_value_waits_until_quarter_end_plus_three_months(self):
        ends = [date(2010, 6, 30), date(2010, 7, 31)]
        base_a = {date(2008, 12, 31): 100, date(2009, 3, 31): 100}
        base_b = {date(2008, 12, 31): 100, date(2009, 3, 31): 100}
        late_a = {**base_a, date(2009, 6, 30): 10000}
        late_b = {**base_b, date(2009, 6, 30): 1}
        data_before = {"A": country_series(quarterly(base_a)),
                       "B": country_series(quarterly(base_b))}
        data_with_late = {"A": country_series(quarterly(late_a)),
                          "B": country_series(quarterly(late_b))}
        before_scores = build_scores(data_before, ends)
        late_scores = build_scores(data_with_late, ends)
        # June-quarter observations are unavailable in June and July because
        # their conservative release date is September 30.
        self.assertEqual(before_scores[ends[0]]["activity_1"],
                         late_scores[ends[0]]["activity_1"])
        self.assertEqual(before_scores[ends[1]]["activity_1"],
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
        }
        scores = build_scores(data, ends)[ends[0]]
        self.assertIn("A", scores["activity_1"])
        self.assertNotIn("D", scores["activity_1"])
        self.assertNotIn("D", scores["inflation_1"])
        self.assertEqual(set(scores["activity_1"]), {"A", "B", "C"})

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


if __name__ == "__main__":
    unittest.main()
