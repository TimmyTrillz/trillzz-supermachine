"""Check complete-session timing and the exact planned-risk admission."""
from datetime import UTC, date, datetime
from types import SimpleNamespace
import unittest

from execution_offline import D, Quote
from supermachine_equity_handoff import FX, JP, US, allowed, completed_signals
from test_audited_replay import ACCOUNT, MARKETS


class EquityHandoffTests(unittest.TestCase):
    def test_signal_uses_previous_us_day_and_crosses_source_midnight(self):
        # USD and Japanese proxies are deliberately different in this fixture.
        samples = {
            (US, '202205'): (b'20220531 085959000,100,100.01,0\n'
                             b'20220531 135959000,102,102.01,0\n'),
            (US, '202206'): b'',
            (JP, '202205'): b'20220531 192959000,100,100.01,0\n',
            (JP, '202206'): b'20220601 002959000,101,101.01,0\n',
            (FX, '202205'): b'',
            (FX, '202206'): b'20220601 051959000,110,110.01,0\n',
        }
        archives = SimpleNamespace(read=lambda symbol, month: samples[symbol, month])
        _, paired, selected = completed_signals(archives, ('202205', '202206'))
        self.assertEqual(paired, 1)
        self.assertEqual(selected[date(2022, 6, 1)]['side'], 'buy')
        self.assertEqual(selected[date(2022, 6, 1)]['quote_times'][2], '20220531 192959000')

    def test_inventory_cannot_admit_an_already_triggered_stop(self):
        at = datetime(2022, 6, 1, 10, 20, 1, tzinfo=UTC)
        mark = dict(bid=D('.93463'), ask=D('.93474'))
        market = MARKETS['USDCHF']
        self.assertTrue(allowed('buy', Quote(at, D('.93463'), D('.93474')), mark, market, ACCOUNT))
        self.assertFalse(allowed('buy', Quote(at, D('.92900'), D('.92910')), mark, market, ACCOUNT))
