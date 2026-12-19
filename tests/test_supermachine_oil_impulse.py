"""Check frozen oil direction, causal marks, and matched-date scoring."""
from datetime import UTC, datetime
import unittest

from execution_offline import D
from supermachine_oil_impulse import NAMES, matched_summary, observed_cuts, oil_direction


class OilImpulseTests(unittest.TestCase):
    def test_positive_oil_impulse_sells_usdcad_and_flat_oil_abstains(self):
        prior = b'', D(100), D(100)
        self.assertEqual(oil_direction(prior, (b'', D('100.51'), D('100.51'))), 'sell')
        self.assertEqual(oil_direction(prior, (b'', D('99.49'), D('99.49'))), 'buy')
        self.assertIsNone(oil_direction(prior, (b'', D('100.49'), D('100.49'))))

    def test_quote_at_cutoff_cannot_influence_the_completed_mark(self):
        cut = datetime(2022, 3, 1, 12, 10, tzinfo=UTC)
        tape = (b'20220301 070959999,100.00,100.05,0\n'
                b'20220301 071000000,120.00,120.05,0\n')
        self.assertEqual(observed_cuts(tape, {cut})[cut][1], D(100))

    def test_unmatched_trade_cannot_make_a_predictor_beat_both_controls(self):
        def trade(day, net):
            totals = dict.fromkeys(('spread', 'slippage', 'commission', 'financing'), D(0))
            return dict(signal={'time': datetime(2022, 3, day, 12, tzinfo=UTC)},
                        attribution={**totals, 'gross_movement': D(net), 'net': D(net)})

        def status(rows):
            return {'stress': {'trades': rows, 'measured_net_per_week': D(20)}}

        result = matched_summary({'runs': dict(zip(NAMES, (
            status([trade(1, '0'), trade(2, '100')]),
            status([trade(1, '1')]), status([trade(1, '-1')]),
        )))})
        self.assertEqual(result['matched_dates'], ['2022-03-01'])
        self.assertFalse(result['beats_both'])
        self.assertFalse(result['pass_screen'])
