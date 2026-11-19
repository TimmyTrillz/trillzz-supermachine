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
            self._revision(db)
            state, = db.execute('SELECT state FROM research_loss').fetchone()
            account = decode(state)
            yield account
            db.execute('UPDATE research_loss SET state = ?', (encode(account),))


def encode(account):
    pending = account.pending
    return json.dumps(dict(equity=str(account.equity), losses=str(account.daily_losses),
                           day=account.day.isoformat() if account.day else None,
                           halted=account.halted, pending=None if pending is None else
                           [pending.day.isoformat(), str(pending.reserve), str(pending.trade_cap)]))


def decode(state):
    values = json.loads(state)
    account = LossAccount()
    account.equity = D(values['equity'])
    account.daily_losses = D(values['losses'])
    account.day = date.fromisoformat(values['day']) if values['day'] else None
    account.halted = values['halted'] or account.equity <= D('4850')
    if values['pending']:
        day, reserve, cap = values['pending']
        account.pending = Admission(date.fromisoformat(day), D(reserve), D(cap))
    return account
