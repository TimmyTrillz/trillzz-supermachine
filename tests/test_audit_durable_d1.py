"""Claude independent red-team of the durable D1 risk store (audit of 40d3184).

Synthetic fixtures only: no market data, no broker, no orders. Each test states
the required fail-closed property. Tests prefixed `test_defect_` FAILED on
Codex commit 40d31842a0ca3dc45f21d23013d294de413a2a77 when this file was added;
the audit branch's follow-up commit fixes the store defects. The calendar
causality test documents an unresolved strategy-level assumption.
"""
from datetime import UTC, date, datetime, time
from decimal import Decimal as D
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
import threading
import unittest

from execution_offline import Size
from research.audusd_d1 import Bar
from research.d1_protected import replay
from research.durable_loss import DurableLossStore, encode
from research.loss_accounting import LossAccount
from research.monthly_momentum import ClosedSession
from research_risk import Reservation, Snapshot
from reservation_store import Reconciliation

ROOT = Path(__file__).resolve().parents[1]
DAY = date(2020, 1, 2)
NOW = datetime(2026, 11, 19, 12, tzinfo=UTC)


class StoreCase(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.path = Path(self.tmp.name) / 'risk.sqlite'
        self.store = DurableLossStore.initialize(self.path, 'D1')

    def tearDown(self):
        self.tmp.cleanup()

    def raw_state(self, **changes):
        db = sqlite3.connect(self.path)
        state = json.loads(db.execute('SELECT state FROM research_loss').fetchone()[0])
        state.update(changes)
        db.execute('UPDATE research_loss SET state = ?', (json.dumps(state),))
        db.commit()
        db.close()

    def state(self):
        with DurableLossStore(self.path, 'D1').mutation() as account:
            return account.equity, account.daily_losses, account.halted, account.pending

    def overrun(self, day=DAY):
        with self.store.mutation() as account:
            account.admit(day, D('1'), D(700))
            return account.settle(D('-5'), day)


class PersistencePasses(StoreCase):
    """Properties that hold on 40d3184 (executed)."""

    def test_exception_inside_mutation_rolls_back_admission_and_loss(self):
        with self.assertRaises(RuntimeError):
            with self.store.mutation() as account:
                account.admit(DAY, D('5'), D(700))
                account.settle(D('-40'), DAY)
                raise RuntimeError('worker failed before commit')
        self.assertEqual(self.state(), (D('5000'), D('0'), False, None))

    def test_sigkill_inside_transaction_leaves_previous_committed_state(self):
        code = (
            "import os, sys\n"
            f"sys.path.insert(0, {str(ROOT)!r})\n"
            "from datetime import date\nfrom decimal import Decimal as D\n"
            "from research.durable_loss import DurableLossStore\n"
            "with DurableLossStore(sys.argv[1], 'D1').mutation() as a:\n"
            "    a.admit(date(2020, 1, 2), D('5'), D(700))\n"
            "    a.settle(D('-30'), date(2020, 1, 2))\n"
            "    os.kill(os.getpid(), 9)\n")
        result = subprocess.run([sys.executable, '-B', '-c', code, str(self.path)])
        self.assertEqual(result.returncode, -9)
        self.assertEqual(self.state(), (D('5000'), D('0'), False, None))

    def test_committed_halt_survives_restart_and_blocks(self):
        self.assertIn('reserved_loss_exceeded', self.overrun())
        with DurableLossStore(self.path, 'D1').mutation() as account:
            self.assertTrue(account.halted)
            with self.assertRaisesRegex(ValueError, 'halted'):
                account.admit(date(2020, 1, 3), D('1'), D(700))

    def test_competing_workers_admit_exactly_one_position(self):
        outcomes = []

        def worker():
            try:
                with DurableLossStore(self.path, 'D1').mutation() as account:
                    account.admit(DAY, D('5'), D(700))
                outcomes.append('admitted')
            except ValueError:
                outcomes.append('blocked')
        threads = [threading.Thread(target=worker) for _ in range(8)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(sorted(outcomes), ['admitted'] + ['blocked'] * 7)

    def test_settlement_cannot_be_counted_twice(self):
        with self.store.mutation() as account:
            account.admit(DAY, D('5'), D(700))
            account.settle(D('-4'), DAY)
            with self.assertRaisesRegex(ValueError, 'unknown settlement'):
                account.settle(D('-4'), DAY)
        self.assertEqual(self.state()[:2], (D('4996'), D('4')))

    def test_profits_do_not_erase_same_day_gross_losses(self):
        with self.store.mutation() as account:
            account.admit(DAY, D('12'), D(700))
            account.settle(D('-12'), DAY)
            account.admit(DAY, D('12'), D(700))
            account.settle(D('30'), DAY)
        self.assertEqual(self.state()[:2], (D('5018'), D('12')))

    def test_backward_provider_day_is_rejected(self):
        with self.store.mutation() as account:
            account.admit(date(2020, 1, 3), D('1'), D(700))
            account.settle(D('0'), date(2020, 1, 3))
            with self.assertRaisesRegex(ValueError, 'out of order'):
                account.admit(DAY, D('1'), D(700))


class StoreDefects(StoreCase):
    """Each FAILED on 40d3184 (executed)."""

    def test_defect_negative_stored_daily_losses_must_not_widen_daily_cap(self):
        self.raw_state(losses='-1000', day=DAY.isoformat())
        with self.assertRaises(ValueError):
            for _ in range(6):   # six $12 losses = $72 > $50 daily protection
                with DurableLossStore(self.path, 'D1').mutation() as account:
                    account.admit(DAY, D('12'), D(700))
                    account.settle(D('-12'), DAY)

    def test_defect_non_finite_equity_is_rejected_on_load(self):
        for value in ('Infinity', 'NaN', '-5'):
            with self.subTest(equity=value):
                self.raw_state(equity=value, halted=False)
                with self.assertRaises(ValueError):
                    with DurableLossStore(self.path, 'D1').mutation() as account:
                        account.admit(DAY, D('1'), D(700))

    def test_defect_non_boolean_or_missing_fields_are_rejected(self):
        self.raw_state(halted='no', extra='x')
        with self.assertRaises(ValueError):
            with DurableLossStore(self.path, 'D1').mutation():
                pass

    def test_defect_duplicate_state_rows_cannot_erase_a_halt(self):
        self.overrun()
        db = sqlite3.connect(self.path)
        halted, = db.execute('SELECT state FROM research_loss').fetchone()
        db.execute('DELETE FROM research_loss')
        db.execute('INSERT INTO research_loss VALUES (?)', (encode(LossAccount()),))
        db.execute('INSERT INTO research_loss VALUES (?)', (halted,))
        db.commit()
        db.close()
        with self.assertRaises(ValueError):
            with DurableLossStore(self.path, 'D1').mutation() as account:
                account.admit(date(2020, 1, 3), D('1'), D(700))

    def test_defect_reservation_api_must_not_admit_exposure_after_research_halt(self):
        self.overrun()
        snapshot = Snapshot(NOW, D('5000'), D('5000'), D('0'), D('200'), D('100'), True,
                            NOW.replace(hour=0), D('5000'), D('0'))
        observation = Reconciliation('D1', self.store.revision(), snapshot, (), True, True, True,
                                     'a' * 64, time(0))
        proposal = Reservation('after-halt', Size(D('.01'), D('10'), D('700'), D('10')))
        with self.assertRaises(ValueError):
            self.store.apply(observation, now=NOW, server_zone='UTC',
                             permissions_confirmed=True, proposal=proposal)

    def test_defect_loss_settlement_supersedes_earlier_observations(self):
        before = self.store.revision()
        self.overrun()
        self.assertGreater(self.store.revision(), before)


def synthetic_bars():
    """Synthetic, flat fixtures purely to test scheduling causality (not market data)."""
    days, current = [], date(2018, 1, 1)
    while current <= date(2018, 3, 5):
        if current.weekday() < 5:
            days.append(current)
        current = date.fromordinal(current.toordinal() + 1)
    bars = []
    for index, day in enumerate(days):
        mid = D('0.7000') + D(index % 7) / 10000   # gentle deterministic oscillation
        bars.append(Bar(day, ClosedSession(day, mid + D('.0040'), mid - D('.0040'), mid),
                        mid - D('.00005'), mid + D('.00005'), mid - D('.0039'), mid + D('.0039'),
                        mid - D('.00005'), mid + D('.00005')))
    return bars


class CalendarCausality(unittest.TestCase):
    @unittest.expectedFailure  # UNRESOLVED: needs an independently sourced session calendar
    def test_entry_decision_must_not_depend_on_later_bar_dates(self):
        """Replay decides 'final session of month' from the NEXT bar's date label.

        At the open of 28 Feb 2018 a live system cannot see that the following
        bar is dated 1 March. Truncating the series at that bar must not change
        whether that bar is traded. FAILS on 40d3184: calendar lookahead.
        Resolution needs an independently sourced, pre-supplied session calendar.
        """
        bars = synthetic_bars()
        cut = next(i for i, bar in enumerate(bars) if bar.session == date(2018, 2, 28))
        full = {row['session'] for row in replay(bars, 'month_end', D(2), False)['trades']}
        truncated = {row['session'] for row in replay(bars[:cut + 1], 'month_end', D(2), False)['trades']}
        self.assertEqual(date(2018, 2, 28) in full, date(2018, 2, 28) in truncated)

    def test_direction_uses_only_closed_prices(self):
        """Changing the entry bar's prices must not change its decision (executed, PASS)."""
        bars = synthetic_bars()
        cut = next(i for i, bar in enumerate(bars) if bar.session == date(2018, 2, 28))
        changed = list(bars)
        b = changed[cut]
        changed[cut] = Bar(b.session, ClosedSession(b.session, b.mid.high_mid + D('.05'),
                                                    b.mid.low_mid - D('.05'), b.mid.close_mid + D('.03')),
                           b.bid_open, b.ask_open, b.bid_low - D('.05'), b.ask_high + D('.05'),
                           b.bid_close + D('.03'), b.ask_close + D('.03'))
        sessions = lambda r: [row['session'] for row in r['trades']] + [row['session'] for row in r['blocked']]
        self.assertEqual(sessions(replay(bars, 'month_end', D(2), False)),
                         sessions(replay(changed, 'month_end', D(2), False)))


if __name__ == '__main__':
    unittest.main()
