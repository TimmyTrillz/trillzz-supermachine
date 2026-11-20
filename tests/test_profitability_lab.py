from dataclasses import replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal as D
from pathlib import Path
import re
import unittest

from research.h1_local_hours import Bar, HOUR
from research.profitability_lab import Signal, etf_relative, replay, weekend_inventory


def quote(stamp, price):
    return Bar(stamp, price, price, price, price + D('.0001'),
               price + D('.0001'), price + D('.0001'))


class ProfitabilityLabTests(unittest.TestCase):
    def test_ratio_direction_delayed_entry_and_weekend_skip(self):
        raw = b'Date,HYG,LQD\n2016-12-30,3,1\n2017-01-04,1,1\n2017-01-05,2,1\n2017-01-06,1,1\n2021-01-04,500,1\n'
        signal, = etf_relative(raw, 'HYG', 'LQD', 'USDCHF', 1)
        self.assertEqual(signal.entry, datetime(2017, 1, 6, tzinfo=UTC))
        self.assertEqual(signal.side, 1)
        self.assertLess(signal.observed_at, signal.entry)

    def test_weekend_signal_waits_until_observable_open(self):
        monday = datetime(2017, 1, 9, tzinfo=UTC)
        friday = monday - timedelta(days=2, hours=4)
        signal, = weekend_inventory({monday: quote(monday, D('.702')),
                                     friday: quote(friday, D('.700'))})
        self.assertEqual((signal.observed_at, signal.entry, signal.side), (monday, monday+HOUR, -1))

    def test_realized_breach_blocks_next_entry(self):
        ts = datetime(2017, 1, 9, tzinfo=UTC)
        later = ts + timedelta(days=1)
        signals = [Signal(t-HOUR, t, 'AUDUSD', 1, 6, D(1)) for t in (ts, later)]
        adverse = replace(quote(ts, D('.70')), bid_low=D('.69'))
        result = replay({'AUDUSD': {ts: adverse}}, signals, (2017, 2018), 'rule',
                        stress=False, adverse=True)
        row, = result['ledger']
        self.assertEqual(row['pnl_usd'], D('-10.40'))
        self.assertEqual(result['rejected_counts'], {'halted': 1})

    def test_missing_exposure_hour_does_not_settle(self):
        ts = datetime(2017, 1, 9, tzinfo=UTC)
        result = replay({'AUDUSD': {ts: quote(ts, D('.70'))}},
                        [Signal(ts-HOUR, ts, 'AUDUSD', 1, 6, D(1))],
                        (2017, 2018), 'rule', stress=True, adverse=True)
        self.assertFalse(result['ledger'])
        self.assertEqual(result['unresolved']['hour'], ts + HOUR)

    def test_paper_expert_source_has_no_order_api(self):
        source = (Path(__file__).resolve().parents[1] / 'mt5' / 'TrillzzPaperReplay.mq5').read_text()
        self.assertIn('input bool EnablePaperReplay = false;', source)
        self.assertIn('!MQLInfoInteger(MQL_TESTER)', source)
        self.assertIsNone(re.search(r'\b(?:OrderSend(?:Async)?|CTrade|MqlTradeRequest|PositionOpen|PositionClose|WebRequest)\b', source))
