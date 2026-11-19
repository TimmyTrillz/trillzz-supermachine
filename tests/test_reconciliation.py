"""Synthetic observations only, including competing independent connections."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import UTC, datetime, time, timedelta
import hashlib
import multiprocessing
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier
import unittest
from zoneinfo import ZoneInfo

from execution_offline import D, Size
from research_risk import Reservation, Snapshot
from reservation_store import Exposure, Reconciliation, ReservationStore


NOW = datetime(2026, 11, 19, 12, tzinfo=UTC)


class ReconciliationTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.path = Path(temporary.name) / 'risk.sqlite3'
        self.store = ReservationStore.initialize(self.path, 'paper')
        self.snapshot = Snapshot(NOW, D('5000'), D('5000'), D('0'), D('200'),
                                 D('100'), True, NOW.replace(hour=0), D('5000'), D('0'))
        self.proposal = Reservation('one', Size(D('.01'), D('10'), D('600'), D('10')))

    def observe(self, revision=0, exposures=(), seconds=0):
        snapshot = replace(self.snapshot, timestamp=self.snapshot.timestamp + timedelta(seconds=seconds))
        return Reconciliation('paper', revision, snapshot, exposures, True, True, True,
                              hashlib.sha256(b'synthetic midnight reset fixture').hexdigest(), time(0))

    def apply(self, observation, proposal=None, store=None, now=None, zone='UTC'):
        return (store or self.store).apply(
            observation, now=now or observation.snapshot.timestamp, server_zone=zone,
            permissions_confirmed=True, proposal=proposal)

    def test_concurrent_workers_cannot_spend_the_same_budget(self):
        barrier = Barrier(2)

        def worker(identifier):
            connection = ReservationStore(self.path, 'paper')
            barrier.wait()
            try:
                self.apply(self.observe(), replace(self.proposal, proposal_id=identifier), connection)
                return identifier
            except ValueError as error:
                self.assertIn('superseded', str(error))
                return None

        with ThreadPoolExecutor(max_workers=2) as pool:
            winners = [value for value in pool.map(worker, ('one', 'two')) if value]
        self.assertEqual(len(winners), 1)
        self.assertEqual(self.store.revision(), 1)
        live = Exposure(winners[0], 'OPEN_ORDER', self.proposal.size)
        with self.assertRaisesRegex(ValueError, 'budget'):
            self.apply(self.observe(1, (live,), 1), replace(self.proposal, proposal_id='three'))
        self.assertEqual(self.store.revision(), 1)

    def test_restart_keeps_unresolved_pending_and_rejection_is_durable(self):
        self.apply(self.observe(), self.proposal)
        restarted = ReservationStore(self.path, 'paper')
        self.assertEqual(restarted.revision(), 1)
        with self.assertRaisesRegex(ValueError, 'no reconciled outcome'):
            self.apply(self.observe(1, seconds=1), store=restarted)
        rejection = Exposure('one', 'REJECTED')
        with self.assertRaisesRegex(ValueError, 'already been used'):
            self.apply(self.observe(1, (rejection,), 1), self.proposal, restarted)
        self.assertEqual(restarted.revision(), 1)
        self.apply(self.observe(1, (rejection,), 1), store=restarted)
        self.apply(self.observe(2, seconds=2), replace(self.proposal, proposal_id='two'), restarted)
        self.assertEqual(restarted.revision(), 3)

    def test_committed_reservation_survives_abrupt_worker_exit(self):
        context = multiprocessing.get_context('fork')

        def worker():
            self.apply(self.observe(), self.proposal)
            os._exit(0)

        process = context.Process(target=worker)
        process.start()
        process.join(5)
        if process.is_alive():
            process.terminate()
            process.join()
            self.fail("worker did not exit")
        self.assertEqual(process.exitcode, 0)
        restarted = ReservationStore(self.path, 'paper')
        with self.assertRaisesRegex(ValueError, 'no reconciled outcome'):
            self.apply(self.observe(1, seconds=1), store=restarted)

    def test_unknown_positions_orders_and_bad_snapshots_block(self):
        observation = self.observe()
        for changed in (
            replace(observation, positions_complete=False),
            replace(observation, orders_complete=None),
            replace(observation, outcomes_complete=False),
            replace(observation, account_id='other'),
            replace(observation, snapshot=None),
            replace(observation, reset_evidence_sha256=None),
            replace(observation, reset_local_time=None),
            replace(observation, exposures=(Exposure('foreign', 'POSITION', self.proposal.size),)),
            replace(observation, exposures=(Exposure('foreign', 'OPEN_ORDER', self.proposal.size),)),
            replace(observation, snapshot=replace(self.snapshot, floating_losses=None)),
        ):
            with self.subTest(changed=changed), self.assertRaises(ValueError):
                self.apply(changed, self.proposal, now=NOW)
        with self.assertRaisesRegex(ValueError, 'snapshot'):
            self.apply(observation, self.proposal, now=NOW + timedelta(seconds=3))
        self.assertEqual(self.store.revision(), 0)

    def test_size_mismatch_and_reused_observation_block(self):
        self.apply(self.observe(), self.proposal)
        live = Exposure('one', 'POSITION', replace(self.proposal.size, notional=D('601')))
        with self.assertRaisesRegex(ValueError, 'disagrees'):
            self.apply(self.observe(1, (live,), 1))
        with self.assertRaisesRegex(ValueError, 'not newer'):
            self.apply(self.observe(1, (replace(live, size=self.proposal.size),)))
        self.assertEqual(self.store.revision(), 1)

    def test_midnight_rollover_keeps_existing_position_reserved(self):
        zone = ZoneInfo('Europe/London')
        before = datetime(2026, 7, 1, 23, 59, 59, tzinfo=zone)
        after = before + timedelta(seconds=1)
        self.snapshot = replace(self.snapshot, timestamp=before,
                                day_open_timestamp=before.replace(hour=0, minute=0, second=0))
        self.apply(self.observe(), self.proposal, zone=zone.key)
        live = Exposure('one', 'POSITION', self.proposal.size)
        observation = self.observe(1, (live,), 1)
        with self.assertRaisesRegex(ValueError, 'rollover'):
            self.apply(observation, zone=zone.key)
        reconciled = replace(observation, snapshot=replace(observation.snapshot, day_open_timestamp=after))
        with self.assertRaisesRegex(ValueError, 'budget'):
            self.apply(reconciled, replace(self.proposal, proposal_id='two'), zone=zone.key)
        self.assertEqual(self.apply(reconciled, zone=zone.key), 2)

    def test_sourced_non_midnight_reset(self):
        observation = replace(self.observe(), reset_local_time=time(17))
        with self.assertRaisesRegex(ValueError, 'rollover'):
            self.apply(observation)
        prior_reset = (NOW - timedelta(days=1)).replace(hour=17)
        snapshot = replace(observation.snapshot, day_open_timestamp=prior_reset)
        self.assertEqual(self.apply(replace(observation, snapshot=snapshot)), 1)

    def test_missing_database_is_not_recreated(self):
        missing = self.path.with_name('missing.sqlite3')
        import sqlite3
        with self.assertRaises(sqlite3.OperationalError):
            ReservationStore(missing, 'paper').revision()
        self.assertFalse(missing.exists())
