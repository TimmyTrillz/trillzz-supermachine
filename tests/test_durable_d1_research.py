from datetime import date
from decimal import Decimal as D
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from research.audusd_d1 import MANIFEST, read_archive
from research.d1_protected import replay
from research.durable_loss import DurableLossStore


class DurableD1Tests(unittest.TestCase):
    def test_abrupt_process_restart_retains_pending_and_then_halt(self):
        day = date(2020, 3, 13)
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / 'risk.sqlite'
            DurableLossStore.initialize(path, 'D1')
            code = """
import os, sys
from datetime import date
from decimal import Decimal as D
from research.durable_loss import DurableLossStore
with DurableLossStore(sys.argv[1], 'D1').mutation() as account:
    account.admit(date(2020, 3, 13), D('8.4761875'), D(700))
os._exit(0)
"""
            subprocess.run([sys.executable, '-B', '-c', code, str(path)], check=True)
            with DurableLossStore(path, 'D1').mutation() as account:
                with self.assertRaisesRegex(ValueError, 'unresolved'):
                    account.admit(day, D(1), D(700))
                self.assertIn('entry_trade_cap_exceeded', account.settle(D('-15.53'), day))
            with DurableLossStore(path, 'D1').mutation() as account:
                self.assertEqual(account.equity, D('4984.47'))
                self.assertEqual(account.daily_losses, D('15.53'))
                with self.assertRaisesRegex(ValueError, 'halted'):
                    account.admit(date(2020, 3, 16), D(1), D(700))

    @unittest.skipUnless(os.environ.get('TRILLZZ_EV_D1'), 'private EV archive unavailable')
    def test_generated_signals_are_blocked_after_realized_overrun(self):
        bars, _ = read_archive(os.environ['TRILLZZ_EV_D1'], json.loads(MANIFEST.read_bytes()))
        result = replay(bars, 'shock_fade', D(2), True)
        self.assertEqual(result['metrics']['trades'], 2)
        self.assertEqual(result['trades'][-1]['equity_usd'], D('4990.30'))
        self.assertEqual(len(result['blocked']), 37)
        self.assertEqual({row['reason'] for row in result['blocked']}, {'halted'})
        self.assertIn(date(2020, 3, 19), {row['session'] for row in result['blocked']})
        approved = replay(bars, 'month_end', D(2), False)
        alternative = replay(bars, 'month_end', D(2), False, D(1500))
        self.assertEqual(max(row['units_aud'] for row in approved['trades']), 1000)
        self.assertEqual(max(row['units_aud'] for row in alternative['trades']), 2000)
        self.assertLess(alternative['metrics']['net_usd'], approved['metrics']['net_usd'])
