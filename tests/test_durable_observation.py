"""Verify that protective states block allocation while permitting reconciliation."""
from dataclasses import replace
from datetime import timedelta
import sqlite3

from execution_offline import Size
from reservation_store import Exposure, Reconciliation, ReservationStore
from research.durable_loss import DurableLossStore
from research_risk import Reservation, Snapshot
from test_audit_durable_d1 import D, DAY, NOW, StoreCase, time


class DurableObservationTests(StoreCase):
    def observation(self, seconds=0, exposures=()):
        now = NOW + timedelta(seconds=seconds)
        snapshot = Snapshot(now, D(5000), D(5000), D(0), D(200), D(100), True,
                            NOW.replace(hour=0), D(5000), D(0))
        return Reconciliation('D1', self.store.revision(), snapshot, exposures,
                              True, True, True, 'a' * 64, time(0))

    def apply(self, observation, proposal=None, store=None):
        return (store or DurableLossStore(self.path, 'D1')).apply(
            observation, now=observation.snapshot.timestamp, server_zone='UTC',
            permissions_confirmed=True, proposal=proposal)

    def state_of_reservation(self):
        with sqlite3.connect(self.path) as db:
            return db.execute('SELECT state FROM reservations WHERE id = ?', ('existing',)).fetchone()[0]

    def exercise_protection(self, *, halted):
        size = Size(D('.01'), D(5), D(700), D(10))
        self.apply(self.observation(), Reservation('existing', size))
        if halted:
            self.overrun()
        else:
            with self.store.mutation() as account:
                account.admit(DAY, D(5), D(700))

        position = Exposure('existing', 'POSITION', size)
        observation = self.observation(1, (position,))
        proposal = Reservation('additional', size)
        self.assertRaisesRegex(ValueError, 'halted or has an unresolved position',
                               self.apply, observation, proposal)
        self.assertEqual(self.store.revision(), observation.revision)
        self.assertEqual(self.state_of_reservation(), 'PENDING')
        self.assertRaisesRegex(ValueError, 'incomplete',
                               self.apply, replace(observation, positions_complete=False))
        self.assertRaisesRegex(ValueError, 'disagrees', self.apply,
                               replace(observation, exposures=(replace(position, size=replace(size, margin=D(11))),)))
        self.assertEqual(self.state_of_reservation(), 'PENDING')
        self.assertEqual(self.apply(observation), observation.revision + 1)
        self.assertEqual(self.state_of_reservation(), 'POSITION')
        close = Exposure('existing', 'CLOSED')
        self.apply(self.observation(2, (close,)))
        self.assertEqual(self.state_of_reservation(), 'CLOSED')
        _, _, is_halted, pending = self.state()
        self.assertEqual(is_halted, halted)
        self.assertEqual(pending is None, halted)
        self.assertRaisesRegex(ValueError, 'halted or has an unresolved position',
                               self.apply, self.observation(3), proposal)

    def test_halted_store_can_reconcile_existing_exposure(self):
        self.exercise_protection(halted=True)

    def test_pending_loss_can_reconcile_existing_exposure(self):
        self.exercise_protection(halted=False)

    def test_corruption_blocks_even_observation_only(self):
        self.raw_state(halted='false')
        observation = self.observation()
        self.assertRaisesRegex(ValueError, 'corrupt', self.apply, observation)
        self.assertEqual(self.store.revision(), observation.revision)

    def test_base_store_cannot_bypass_durable_admission_hook(self):
        self.overrun()
        proposal = Reservation('additional', Size(D('.01'), D(5), D(700), D(10)))
        self.assertRaisesRegex(ValueError, 'requires DurableLossStore', self.apply,
                               self.observation(), proposal, ReservationStore(self.path, 'D1'))
