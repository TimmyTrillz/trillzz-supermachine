"""Regression cases for quote gaps before and after an actual exit."""
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from collect import execute


class ExitPathTest(unittest.TestCase):
    cutoff = 1_000_000

    def quotes(self, exit_move):
        times = np.arange(0, self.cutoff + 2000, 1000, dtype=np.int64)
        bid = np.full(len(times), 5000.)
        bid[4:] += exit_move
        return times, bid, bid + .1

    def fill(self, quotes, side=1, mode="stress"):
        return execute("US500", quotes, 0, self.cutoff, side, 2., mode)

    def test_completed_exits_survive_outage_and_missing_cutoff(self):
        for move, reason in ((10., "target"), (-5., "stop")):
            for side in (1, -1):
                for mode in ("base", "stress"):
                    with self.subTest(reason=reason, side=side, mode=mode):
                        q = self.quotes(move * side)
                        expected = self.fill(q, side, mode)
                        self.assertEqual(reason, expected["reason"])
                        self.assertEqual(expected, self.fill(tuple(part[:10] for part in q), side, mode))
                        mask = (q[0] < 10_000) | (q[0] > 300_000)
                        self.assertEqual(expected, self.fill(tuple(part[mask] for part in q), side, mode))

    def test_gap_during_position_cannot_create_a_bracket_fill(self):
        q = self.quotes(10.)
        mask = (q[0] <= 2000) | (q[0] >= 300_000)
        self.assertIsNone(self.fill(tuple(part[mask] for part in q)))

    def test_stop_trigger_without_delayed_quote_remains_unresolved(self):
        q = self.quotes(-5.)
        self.assertIsNone(self.fill(tuple(part[:5] for part in q)))

    def test_open_trade_needs_timely_cutoff_quotes(self):
        q = self.quotes(0.)
        self.assertEqual(self.fill(q)["reason"], "time")
        self.assertIsNone(self.fill(tuple(part[:-2] for part in q)))
        times = q[0].copy()
        times[-1] += 35_000
        self.assertIsNone(self.fill((times, q[1], q[2])))


if __name__ == "__main__":
    unittest.main()
