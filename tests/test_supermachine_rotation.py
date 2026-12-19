"""Check the new rotation decisions and rollover cache."""
from datetime import UTC, date, datetime
from types import SimpleNamespace
import unittest

from execution_offline import D
from supermachine_rotation import LEADERS, MARKS, TRADED, audited_marks, collect, financing_units, select


class RotationTests(unittest.TestCase):
    def test_priority_candidates_use_distinct_quote_evidence(self):
        before, current = b'20220110', b'20220111'
        marks = {symbol: {minute: {} for minute in MARKS} for symbol in (*TRADED, *LEADERS)}
        for symbol in LEADERS:
            marks[symbol][MARKS[2]] = {before: (D(1), D(1)), current: (D('1.003'), D('1.003'))}
        marks['USDMXN'][MARKS[2]] = {before: (D(20), D(20)), current: (D('19.98'), D('19.98'))}
        marks['USDZAR'][MARKS[0]][current] = D(16), D(16)
        marks['USDZAR'][MARKS[1]][current] = D('16.10'), D('16.10')
        marks['USDZAR'][MARKS[2]][current] = D('16.07'), D('16.07')
        orders = select(current, before, marks)
        self.assertEqual(orders['transmission'][:2], ('USDMXN', 'buy'))
        self.assertEqual(orders['retracement'][:2], ('USDZAR', 'sell'))

    def test_cutoffs_discard_same_timestamp_observations(self):
        tape = (b'20220111 095959999,16.0000,16.0002,0\n'
                b'20220111 100000000,16.5000,16.5002,0\n'
                b'20220111 100959999,16.1000,16.1002,0\n'
                b'20220111 101000000,18.0000,18.0002,0\n')
        marks = audited_marks(tape)
        self.assertEqual(marks[MARKS[1]][b'20220111'][0], D('16.0000'))
        self.assertEqual(marks[MARKS[2]][b'20220111'][0], D('16.1000'))

    def test_financing_at_wednesday_cutoff_includes_triple_swap(self):
        entry = datetime(2022, 1, 12, 15, tzinfo=UTC)
        self.assertEqual(financing_units(entry, datetime(2022, 1, 12, 21, 59, tzinfo=UTC)), 0)
        self.assertEqual(financing_units(entry, datetime(2022, 1, 12, 22, 0, tzinfo=UTC)), 3)

    def test_weekend_calendar_can_select_first_friday_without_previous_mark(self):
        tape = b'20211001 100959000,16.10000,16.10002,0\n'
        archives = SimpleNamespace(read=lambda symbol, month: tape)
        _, selected = collect(archives, ('202110',), weekend=True)
        self.assertEqual(selected[date(2021, 10, 1)]['weekend'][:2], ('USDMXN', 'buy'))
