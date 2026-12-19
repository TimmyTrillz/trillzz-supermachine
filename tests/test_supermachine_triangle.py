"""Protect the distinction between a movement ceiling and the causal cross signal."""
from datetime import UTC, datetime
import unittest

from execution_offline import D
from supermachine_ceiling import Envelope, summarize
from supermachine_triangle import audit_marks, choose
from test_audited_replay import MARKETS


def sides(bid, ask):
    return b'', D(bid), D(ask)


class CeilingAndTriangleTests(unittest.TestCase):
    def test_ceiling_uses_ordered_quotes_and_deducts_spread_and_stress(self):
        tape = Envelope()
        for stamp, bid, ask in (
            (b'20211105 021001000', b'.94500', b'.94510'),
            (b'20211105 021002000', b'.93000', b'.93010'),
            (b'20211105 021003000', b'.93300', b'.93310'),
        ):
            tape.observe(stamp, bid, ask)
        result = summarize('USDCHF', tape, MARKETS['USDCHF'], 20)
        self.assertEqual(result['status'], 'certified')
        self.assertEqual(result['witness']['side'], 'sell')
        self.assertLess(result['witness']['entry']['time'], result['witness']['exit']['time'])
        self.assertLessEqual(result['witness']['stressed_net'], result['upper_net'])
        self.assertLessEqual(result['planned_risk_bound'], D('12.50'))

    def test_direct_cross_uses_executable_sides_and_selects_only_the_slow_leg(self):
        current = {'CADJPY': sides('100.00', '100.01'), 'USDCAD': sides('1.2500', '1.2501'),
                   'USDJPY': sides('124.90', '124.91')}
        before = {**current, 'USDCAD': sides('1.2400', '1.2401')}
        order, separation = choose(before, current)
        self.assertEqual(order[:2], ('USDJPY', 'buy'))
        self.assertGreater(separation, D('.0002'))

    def test_cross_marks_use_two_seconds_strictly_before_decision(self):
        cut = datetime(2022, 3, 1, 10, 10, tzinfo=UTC)
        rows = (b'20220301 050957999,100.10,100.11,0\n'
                b'20220301 050958000,100.20,100.21,0\n'
                b'20220301 050959999,100.30,100.31,0\n'
                b'20220301 051000000,100.40,100.41,0\n')
        self.assertEqual(audit_marks(rows, {cut})[cut][1], D('100.30'))
