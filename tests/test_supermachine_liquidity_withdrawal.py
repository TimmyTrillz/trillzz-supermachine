"""Check causal episode boundaries and observed stops in movement pricing."""
from collections import Counter
from datetime import UTC, datetime
from unittest import TestCase
from unittest.mock import patch

from execution_offline import D
from supermachine_liquidity_withdrawal import episode
from supermachine_portfolio import at
from supermachine_routed_movement import path_summary, reprice
from test_audited_replay import MARKETS


class LiquidityWithdrawalTests(TestCase):
    cut = datetime(2021, 9, 1, 7, 10, tzinfo=UTC)

    def test_spread_must_recover_without_full_retracement(self):
        rows = [(b'20210901 020800000', D('.99995'), D('1.00005')),
                (b'20210901 020800500', D('.99995'), D('1.00035'))]
        recovered = (b'20210901 020959999', D('1.00008'), D('1.00012'))
        flat = (b'20210901 020959999', D('.99998'), D('1.00002'))
        funnel = Counter()
        self.assertEqual(episode(rows, self.cut, recovered, funnel)[2], 'sell')
        self.assertEqual(funnel['retained_displacement'], 1)
        self.assertIsNone(episode(rows, self.cut, flat))

    def test_late_or_two_sided_events_do_not_select(self):
        old = (b'20210901 020859000', D('.99995'), D('1.00005'))
        decision = (b'20210901 020959999', D('1.00008'), D('1.00012'))
        late = (b'20210901 020900000', D('.99995'), D('1.00035'))
        two_sided = (b'20210901 020859500', D('.99996'), D('1.00035'))
        self.assertIsNone(episode([old, late], self.cut, decision))
        self.assertIsNone(episode([old, two_sided], self.cut, decision))

    def test_later_favorable_quotes_after_stop_never_enter_bound(self):
        begin = b'20210901 021000100'
        exit_stamp = b'20210901 021500000'
        source = begin + b',0.90000,0.90010,0\n' + exit_stamp + b',0.89500,0.89510,0\n'
        source += exit_stamp + b',0.97000,0.97010,0\n20210901 021600000,0.98000,0.98010,0\n'

        class Source:
            def read(self, symbol, month):
                return source

        position = dict(signal={'symbol': 'USDCHF', 'action': 'buy'},
                        entry_quote=dict(time=at(begin), bid=D('.90000'), ask=D('.90010')),
                        exit_quote=dict(time=at(exit_stamp), bid=D('.89500'), ask=D('.89510')))
        with patch('supermachine_routed_movement.settings', return_value=MARKETS):
            result = reprice(Source(), {}, [position])
        self.assertEqual(path_summary(result)['total'], D(0))
        self.assertLess(result[0]['midpoint_excursion'], D(10))
