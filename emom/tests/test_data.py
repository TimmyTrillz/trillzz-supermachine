import unittest
from datetime import date

from emom.data import common_spot_calendar


class CompleteQuoteAlignmentTests(unittest.TestCase):
    def test_drops_union_dates_missing_from_any_currency_without_forward_fill(self):
        day1, day2, day3 = date(2020, 1, 2), date(2020, 1, 3), date(2020, 1, 6)
        source = {
            "EUR": {day1: 1.1, day2: 1.2},
            "JPY": {day1: 0.006, day3: 0.007},
        }
        dates, dropped_count, aligned = common_spot_calendar(source)
        self.assertEqual(dates, [day1])
        self.assertEqual(dropped_count, 2)
        self.assertEqual(set(aligned["EUR"]), {day1})
        self.assertEqual(set(aligned["JPY"]), {day1})
        self.assertEqual(aligned["EUR"][day1], 1.1)


if __name__ == "__main__":
    unittest.main()
