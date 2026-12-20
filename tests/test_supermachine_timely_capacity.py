"""Check no sizing drift, timely quote coverage and session-level sensitivities."""
from datetime import timedelta
import unittest

from execution_offline import D, Quote
from supermachine_timely_capacity import MINUTE, Slot, admit, choose_slots, cull_best_sessions, totals
from test_audited_replay import ACCOUNT, MARKETS, stamp


class TimelyCapacityTests(unittest.TestCase):
    def test_non_usd_base_entry_uses_adverse_fill_conversion(self):
        at = stamp('15:10:00')
        mark = Quote(at - timedelta(seconds=1), D('1.00000') - D('.00001'), D('1.00000'))
        quote = Quote(at, mark.bid, mark.ask)
        approved = admit('AUDUSD', mark, quote, MARKETS['USDCHF'], ACCOUNT)
        self.assertTrue(approved)
        self.assertEqual([side.sign for side, *_ in approved], [-1])
        self.assertEqual(approved[0][1], D(1000))

    def test_a_gap_inside_the_intended_window_excludes_it(self):
        slot = Slot(130)
        ticks = [(b'20230228 020959000', 130 * MINUTE - 1000),
                 (b'20230228 021000100', 130 * MINUTE + 100),
                 (b'20230228 025500100', 175 * MINUTE + 100)]
        for raw, ms in ticks:
            slot.observe(raw, ms, 934630, 934740, 'USDCHF', MARKETS['USDCHF'], ACCOUNT)
        row = slot.finish(45)
        self.assertEqual(row['status'], 'intragap')
        self.assertEqual(row['longest_gap_ms'], 45 * MINUTE)

    def test_best_sessions_remove_all_slots_on_the_same_day(self):
        rows = [('2021-11-01', 'USDJPY', D(10)), ('2021-11-01', 'USDCHF', D(10)),
                ('2021-11-02', 'USDJPY', D(15)), ('2021-11-03', 'USDJPY', D(9)),
                ('2021-11-04', 'USDCAD', D(7)), ('2021-11-05', 'USDCAD', D(6))]
        self.assertEqual(cull_best_sessions(rows), rows[-2:])
        columns = totals(rows, 5)
        self.assertEqual(columns['viable_slots'], 6)
        self.assertLess(columns['joint_stress'], columns['remove_best_three_sessions'])
        self.assertTrue(columns['dominant_month']['flagged'])

    def test_pair_removal_allows_a_timely_substitute_but_not_an_extra_slot(self):
        day = '2022-03-04'
        cell = '13:30/120m'
        pairs = {day: {
            'USDMXN': {cell: dict(status='timely', pair='USDMXN', ceiling='5.00')},
            'NZDUSD': {cell: dict(status='timely', pair='NZDUSD', ceiling='2.50')},
            'USDCHF': {cell: dict(status='intragap', pair='USDCHF', ceiling='9.00')},
        }}
        self.assertEqual(choose_slots(pairs, cell), [(day, 'USDMXN', D(5))])
        self.assertEqual(choose_slots(pairs, cell, 'USDMXN'), [(day, 'NZDUSD', D('2.50'))])
