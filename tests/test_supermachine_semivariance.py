"""Check the registered tail rules and the selection tie break."""
from datetime import UTC, datetime, timedelta
from decimal import Decimal as D
from unittest import TestCase

from supermachine_semivariance import absorption, pick


class SemivarianceTests(TestCase):
    def setUp(self):
        self.returns = [D('.001')] * 4 + [D('-.0005')] * 8

    def test_distributed_tail_selects_opposite_direction(self):
        self.assertEqual(absorption(self.returns), (D(2) / 3, 'sell'))
        self.assertEqual(absorption([-move for move in self.returns]), (D(2) / 3, 'buy'))

    def test_single_shock_cannot_substitute_for_distributed_tail(self):
        returns = [D('.004'), D('.0001'), D('.0001')] + [D('-.00045')] * 9
        self.assertIsNone(absorption(returns))

    def test_tie_is_alphabetical_and_missing_completed_mark_excludes_pair(self):
        start = datetime(2022, 5, 2, 12, 30, tzinfo=UTC)
        cuts = [start + timedelta(minutes=5 * i) for i in range(13)]
        midpoint = D(1)
        marks = {cuts[0]: (b'initial', midpoint - D('.00001'), midpoint + D('.00001'))}
        for cut, move in zip(cuts[1:], self.returns):
            midpoint *= 1 + move
            marks[cut] = (b'next', midpoint - D('.00001'), midpoint + D('.00001'))
        incomplete = marks.copy()
        del incomplete[cuts[-1]]
        ranking, complete = pick(cuts, {'USDCHF': marks, 'USDCAD': marks, 'AUDUSD': incomplete})
        self.assertEqual([entry[1] for entry in ranking], ['USDCAD', 'USDCHF'])
        self.assertEqual(complete, ['USDCAD', 'USDCHF'])
