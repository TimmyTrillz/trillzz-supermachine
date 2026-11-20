from datetime import UTC, date, datetime, timedelta
from decimal import Decimal as D
import json
from pathlib import Path
import unittest

from research.floating_protection import protect_mark
from research.h1_local_hours import Bar
from research.issue9_ledger_audit import replay, weekly_uncertainty
from research.loss_accounting import LossAccount
from research.mt5_full_tick_oracle import compare, load, simulate


class PathStateTests(unittest.TestCase):
    def test_gross_daily_cap_from_several_individually_admissible_losses(self):
        account = LossAccount()
        day = date(2018, 1, 8)
        for _ in range(4):
            account.admit(day, D(12), D(700))
            self.assertEqual(account.settle(D(-12), day), ())
        account.admit(day, D(2), D(700))
        self.assertIn('floating_daily_cap', protect_mark(account, day, D(-4)).breaches)
        self.assertEqual(account.daily_losses, 48)
        self.assertEqual(account.settle(D(-1), day), ())
        with self.assertRaisesRegex(ValueError, 'halted'):
            account.admit(day + timedelta(days=1), D(2), D(700))

    def test_realized_same_day_losses_exceed_limit_even_when_each_under_trade_cap(self):
        account = LossAccount()
        day = date(2018, 1, 8)
        for _ in range(4):
            account.admit(day, D(12), D(700))
            account.settle(D(-12), day)
        account.admit(day, D(2), D(700))
        flags = account.settle(D(-4), day)
        self.assertIn('daily_cap_exceeded', flags)
        self.assertNotIn('entry_trade_cap_exceeded', flags)
        self.assertEqual(account.daily_losses, 52)

    def test_full_replay_rejects_after_eight_small_losses_in_one_risk_day(self):
        start = datetime(2018, 1, 8, 18, tzinfo=UTC)
        times = [start + timedelta(hours=2*i) for i in range(9)]
        bars = {t: Bar(t, D('.7000'), D('.6944'), D('.7000'),
                       D('.7001'), D('.7002'), D('.7001')) for t in times}
        entries = [(t-timedelta(hours=1), t, 'AUDUSD', 1, 1, D(1)) for t in times]
        result = replay(entries, {'AUDUSD': bars}, (2018,), 'rule', False, True)
        self.assertEqual(len(result['ledger']), 8)
        self.assertTrue(all(t['pnl_usd'] == D(-6) for t in result['ledger']))
        self.assertEqual([t['reason'] for t in result['rejected']], ['risk_budget'])

    def test_uncertainty_refuses_unsettled_and_too_few_clusters(self):
        self.assertEqual(weekly_uncertainty([], None)['status'], 'NOT ESTIMABLE')
        rows = [dict(entry=date(2018, 1, 1)+timedelta(days=7*i), pnl_usd=D(-1)) for i in range(50)]
        self.assertEqual(weekly_uncertainty(rows, True)['status'], 'NOT ESTIMABLE')
        self.assertEqual(weekly_uncertainty(rows, False)['expectancy_usd_week_cluster_percentile_95'], [-1, -1])


class FullTickParityTests(unittest.TestCase):
    root = Path(__file__).resolve().parents[1] / 'mt5' / 'fixtures'
    now = 1515369600

    def tick(self, offset, bid='.7000', ask='.7001', fresh='1'):
        return dict(time_ms=(self.now+offset)*1000, bid=bid, ask=ask,
                    bid_update=fresh, ask_update=fresh, available='1')

    def test_gap_repeated_timestamp_floating_and_irreversible_halt(self):
        ticks = load(self.root/'gap_ticks.csv')
        signals = load(self.root/'trillzz_signals.csv', False)
        out = simulate(ticks, signals)
        self.assertEqual(out, json.loads((self.root/'expected_journal.json').read_text()))
        self.assertEqual([r['event'] for r in out], ['open', 'float_halt', 'close_halt'])
        self.assertEqual(D(out[-1]['pnl_usd']), D('-60.40'))
        with self.assertRaisesRegex(ValueError, 'event count'):
            compare(simulate(ticks[:2]+ticks[3:], signals), out)

    def test_invalid_and_stale_held_quotes_stop_admission_without_inventing_close(self):
        for bad in (self.tick(3, '.7000', '.7000'), self.tick(3, '.7001', '.7000'),
                    self.tick(3, '0', '.7001'), self.tick(3, fresh='0')):
            with self.subTest(bad=bad):
                out = simulate([self.tick(0), bad], [(self.now, 1)])
                self.assertEqual([t['event'] for t in out], ['open', 'quote_halt', 'unresolved'])
                self.assertEqual(D(out[-1]['equity_usd']), 5000)

    def test_clock_reset_early_stop_and_restart_guards(self):
        out = simulate([self.tick(0), self.tick(7200, '.6990', '.6991'), self.tick(7199)],
                       [(self.now, 1)])
        self.assertEqual([t['event'] for t in out], ['open', 'close', 'clock_halt'])
        out = simulate([self.tick(0), self.tick(40, '.6960', '.6961')], [(self.now, 1)])
        self.assertEqual([t['event'] for t in out], ['open', 'close'])
        self.assertEqual(out[-1]['tester_time'], self.now+40)
        stamp = self.now // 86400 * 86400 + 16*3600 + 59*60
        near_reset = dict(self.tick(0), time_ms=stamp*1000)
        self.assertEqual(simulate([near_reset], [(stamp, 1)])[0]['event'], 'rejected')
        for options in ({'symbol':'USDJPY'}, {'existing_ledger':True}):
            with self.assertRaisesRegex(ValueError, 'admission'):
                simulate([], [], **options)
