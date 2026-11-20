"""Persist offline LossAccount state using the reservation store write lock."""
from contextlib import contextmanager
from datetime import date
from decimal import Decimal as D
import json

from reservation_store import ReservationStore
from research.loss_accounting import Admission, LossAccount


class DurableLossStore(ReservationStore):
    @classmethod
    def initialize(cls, path, account_id):
        store = super().initialize(path, account_id)
        with store._transaction() as db:
            db.execute('CREATE TABLE research_loss (state TEXT NOT NULL)')
            db.execute('INSERT INTO research_loss VALUES (?)', (encode(LossAccount()),))
        return store

    @contextmanager
    def mutation(self):
        with self._transaction() as db:
            revision, _ = self._revision(db)
            account = _load(db)
            yield account
            db.execute('UPDATE research_loss SET state = ?', (encode(account),))
            # Any loss-state change supersedes account observations captured earlier.
            db.execute('UPDATE account SET revision = ?', (revision + 1,))

    def _before_apply(self, db, *, proposal):
        account = _load(db)
        if proposal is not None and (account.halted or account.pending is not None):
            raise ValueError('research loss account halted or has an unresolved position')


def _load(db):
    rows = db.execute('SELECT state FROM research_loss').fetchall()
    if len(rows) != 1:
        raise ValueError('research loss state must be exactly one row')
    return decode(rows[0][0])


def encode(account):
    pending = account.pending
    return json.dumps(dict(equity=str(account.equity), losses=str(account.daily_losses),
                           day=account.day.isoformat() if account.day else None,
                           halted=account.halted, pending=None if pending is None else
                           [pending.day.isoformat(), str(pending.reserve), str(pending.trade_cap)]))


def _amount(text, *, positive):
    try:
        value = D(text) if isinstance(text, str) else None
    except ArithmeticError:
        value = None
    if value is None or not value.is_finite() or value < 0 or (positive and value == 0):
        raise ValueError('stored research loss state is corrupt')
    return value


def decode(state):
    """Fail closed on any stored value the accounting rules could not have produced."""
    try:
        values = json.loads(state)
        if (not isinstance(values, dict)
                or set(values) != {'equity', 'losses', 'day', 'halted', 'pending'}
                or type(values['halted']) is not bool):
            raise ValueError
        day = date.fromisoformat(values['day']) if values['day'] is not None else None
        pending = values['pending']
        if pending is not None and (not isinstance(pending, list) or len(pending) != 3):
            raise ValueError
    except (ValueError, TypeError):
        raise ValueError('stored research loss state is corrupt') from None
    account = LossAccount()
    account.equity = _amount(values['equity'], positive=True)
    account.daily_losses = _amount(values['losses'], positive=False)
    account.day = day
    if account.daily_losses and day is None:
        raise ValueError('stored research loss state is corrupt')
    account.halted = values['halted'] or account.equity <= D('4850')
    if pending is not None:
        try:
            pending_day = date.fromisoformat(pending[0])
        except (TypeError, ValueError):
            raise ValueError('stored research loss state is corrupt') from None
        if pending_day != day:
            raise ValueError('stored research loss state is corrupt')
        account.pending = Admission(pending_day, _amount(pending[1], positive=True),
                                    _amount(pending[2], positive=True))
    return account
