"""Single-host SQLite ledger for offline simulations of one account."""
from contextlib import closing, contextmanager
from dataclasses import dataclass
from datetime import UTC, time
import re
from pathlib import Path
import sqlite3

from execution_offline import D, Size, require_numbers
from risk_offline import canonical_id
from research_risk import Reservation, Snapshot, reserve, validate_snapshot


@dataclass(frozen=True)
class Exposure:
    proposal_id: str
    state: str  # OPEN_ORDER, POSITION, REJECTED, CANCELLED or CLOSED.
    size: Size | None = None


@dataclass(frozen=True)
class Reconciliation:
    account_id: str
    revision: int  # Captured before collecting the account observation.
    snapshot: Snapshot
    exposures: tuple[Exposure, ...]
    positions_complete: bool
    orders_complete: bool
    outcomes_complete: bool
    reset_evidence_sha256: str
    reset_local_time: time


class ReservationStore:
    """Use the same existing database for every worker on the host."""

    def __init__(self, path, account_id):
        self.path = Path(path).resolve()
        if not isinstance(account_id, str) or not account_id.strip():
            raise ValueError("account identity required")
        self.account_id = account_id

    @classmethod
    def initialize(cls, path, account_id):
        """Explicit bootstrap after independently verifying a new, empty ledger."""
        store = cls(path, account_id)
        with store.path.open('xb'):
            pass
        with store._transaction() as db:
            db.execute("CREATE TABLE account (id TEXT PRIMARY KEY, revision INTEGER NOT NULL, observed_at TEXT)")
            db.execute("INSERT INTO account VALUES (?, 0, NULL)", (account_id,))
            db.execute("""CREATE TABLE reservations (
                id TEXT PRIMARY KEY, state TEXT NOT NULL, lots TEXT NOT NULL,
                risk TEXT NOT NULL, notional TEXT NOT NULL, margin TEXT NOT NULL
            )""")
        return store

    @contextmanager
    def _transaction(self):
        with closing(sqlite3.connect(self.path.as_uri() + '?mode=rw', uri=True)) as db, db:
            db.execute("PRAGMA synchronous = FULL")
            db.execute("BEGIN IMMEDIATE")
            yield db

    def _revision(self, db):
        row = db.execute("SELECT id, revision, observed_at FROM account").fetchone()
        if row is None or row[0] != self.account_id:
            raise ValueError("ledger account mismatch")
        return row[1], row[2]

    def _before_apply(self, db, *, proposal):
        """Check that the caller is using the store that owns the ledger."""
        if db.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'research_loss'").fetchone():
            raise ValueError("durable loss ledger requires DurableLossStore")

    def revision(self):
        with self._transaction() as db:
            return self._revision(db)[0]

    def apply(self, observation, *, now, server_zone, permissions_confirmed, proposal=None):
        """Reconcile and optionally reserve in one transaction. Return new revision."""
        with self._transaction() as db:
            revision, last_observed = self._revision(db)
            self._before_apply(db, proposal=proposal)
            if (observation.account_id != self.account_id or observation.revision != revision
                    or observation.positions_complete is not True
                    or observation.orders_complete is not True
                    or observation.outcomes_complete is not True
                    or not isinstance(observation.reset_evidence_sha256, str)
                    or not re.fullmatch(r'[0-9a-f]{64}', observation.reset_evidence_sha256)):
                raise ValueError("account observation is incomplete or superseded")
            validate = dict(now=now, server_zone=server_zone,
                            permissions_confirmed=permissions_confirmed, reset_local_time=observation.reset_local_time,
                            reset_evidence_sha256=observation.reset_evidence_sha256)
            validate_snapshot(observation.snapshot, **validate)
            observed_at = observation.snapshot.timestamp.astimezone(UTC).isoformat(timespec='microseconds')
            if last_observed is not None and observed_at <= last_observed:
                raise ValueError("account snapshot is not newer than the last committed observation")
            rows = db.execute("SELECT * FROM reservations").fetchall()
            outstanding = {row[0]: row for row in rows if row[1] in TRANSITIONS}
            seen = set()
            ledger = []
            for item in observation.exposures:
                identifier = canonical_id(item.proposal_id)
                row = outstanding.get(identifier)
                if (identifier in seen or row is None
                        or item.state not in TRANSITIONS[row[1]]):
                    raise ValueError("unknown, duplicate or incompatible exposure")
                seen.add(identifier)
                saved = Size(*(D(value) for value in row[2:]))
                require_numbers(saved.lots, saved.stop_risk, saved.notional, saved.margin,
                                positive=True)
                if item.state in TRANSITIONS:
                    if item.size != saved:
                        raise ValueError("exposure disagrees with reserved size or risk")
                    ledger.append(Reservation(identifier, saved))
                elif item.size is not None:
                    raise ValueError("terminal outcome still has exposure")
                db.execute("UPDATE reservations SET state = ? WHERE id = ?",
                           (item.state, identifier))
            if seen != outstanding.keys():
                raise ValueError("outstanding reservation has no reconciled outcome")
            if proposal is not None:
                reserve(observation.snapshot, ledger, proposal, **validate)
                identifier = canonical_id(proposal.proposal_id)
                if any(row[0] == identifier for row in rows):
                    raise ValueError("reservation ID has already been used")
                size = proposal.size
                db.execute("INSERT INTO reservations VALUES (?, 'PENDING', ?, ?, ?, ?)",
                           (identifier, str(size.lots), str(size.stop_risk),
                            str(size.notional), str(size.margin)))
            db.execute("UPDATE account SET revision = ?, observed_at = ?", (revision + 1, observed_at))
            return revision + 1


TRANSITIONS = {
    'PENDING': {'OPEN_ORDER', 'POSITION', 'REJECTED', 'CANCELLED', 'CLOSED'},
    'OPEN_ORDER': {'OPEN_ORDER', 'POSITION', 'CANCELLED', 'CLOSED'},
    'POSITION': {'POSITION', 'CLOSED'},
}
