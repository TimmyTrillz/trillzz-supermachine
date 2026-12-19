"""Point-in-time checks for the fixed session experiment."""
from datetime import UTC, datetime, timedelta
from decimal import Decimal as D
import unittest

from session_study import RULES, SignalGenerator


def opening_quotes(start):
    for minute in range(30):
        midpoint = D('0.6500') if minute % 2 == 0 else D('0.6506')
        yield start + timedelta(minutes=minute), midpoint - D('0.00005'), midpoint + D('0.00005')


class SessionStudyTests(unittest.TestCase):
    def test_london_breakout_and_scheduled_close(self):
        rule = next(rule for rule in RULES if rule.name == 'london-breakout-6')
        generator = SignalGenerator(rule)
        start = datetime(2026, 4, 15, 7, tzinfo=UTC)
        for quote in opening_quotes(start):
            generator.on_quote(*quote)
        self.assertEqual(generator.signals, [])
        entry = start + timedelta(minutes=30)
        generator.on_quote(entry, D('0.65070'), D('0.65080'))
        generator.finish_day()
        self.assertEqual([(s.time, s.action, s.stop) for s in generator.signals], [
            (entry, 'buy', D('0.65020')),
            (start + timedelta(hours=3), 'close', None),
        ])

    def test_new_york_fade_waits_for_reentry_and_executable_midpoint(self):
        rule = next(rule for rule in RULES if rule.name == 'new-york-fade-8')
        generator = SignalGenerator(rule)
        start = datetime(2026, 4, 15, 12, tzinfo=UTC)
        for quote in opening_quotes(start):
            generator.on_quote(*quote)
        generator.on_quote(start + timedelta(minutes=30), D('0.64975'), D('0.64985'))
        self.assertEqual(generator.signals, [])
        entry = start + timedelta(minutes=31)
        generator.on_quote(entry, D('0.65010'), D('0.65020'))
        generator.on_quote(start + timedelta(minutes=32), D('0.65025'), D('0.65035'))
        self.assertEqual(len(generator.signals), 1)
        exit_at = start + timedelta(minutes=33)
        generator.on_quote(exit_at, D('0.65030'), D('0.65040'))
        generator.finish_day()
        self.assertEqual([(s.time, s.action, s.stop) for s in generator.signals], [
            (entry, 'buy', D('0.64940')),
            (exit_at, 'close', None),
        ])


if __name__ == '__main__':
    unittest.main()
