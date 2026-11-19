"""Economics and causal-order regressions using synthetic source events."""
from datetime import datetime, time, timedelta
from decimal import Decimal as D
import unittest

from execution_offline import Contract
from metatrader_audusd import SourceEvent
from research.audusd_backtest import Friction, Simulation, metrics, run, signals
from research_risk import validate_snapshot
from test_research import CONTRACT, RESET_EVIDENCE


NOW = datetime(2026, 10, 1, 12)
CONFIG = dict(stop_pips=5, timeout=timedelta(seconds=300), hold_events=512,
              latency=timedelta(milliseconds=250), max_wait=timedelta(seconds=2))


def event(sequence, milliseconds, bid, ask, age=0):
    timestamp = NOW + timedelta(milliseconds=milliseconds)
    return SourceEvent(sequence, timestamp, 6, D(bid), D(ask), timestamp,
                       timestamp - timedelta(milliseconds=age))


class ResearchTests(unittest.TestCase):
    def test_rules_are_directional_and_distinct(self):
        self.assertEqual(signals(list(map(D, ['1', '1.0001', '1.0002', '1.0003'])), 0),
                         dict(trend=1, reversion=0, pressure=0))
        self.assertEqual(signals(list(map(D, ['1', '1', '1', '1.0003'])), 0),
                         dict(trend=0, reversion=-1, pressure=0))
        self.assertEqual(signals([], -20), dict(trend=0, reversion=0, pressure=-1))

    def test_latency_gap_stop_and_cost_ledger(self):
        model = Simulation('trend', 'friction', False, Friction(D(1), D('.2'), D('.35')))
        signal = event(1, 0, '1.1000', '1.1001')
        model.submit(signal, 1)
        model.advance(event(2, 249, '1.1000', '1.1001'), 2, False, CONFIG)
        self.assertIsNone(model.position)
        model.advance(event(3, 250, '1.1000', '1.1001'), 3, False, CONFIG)
        model.advance(event(4, 70000, '1.0990', '1.0991'), 4, True, CONFIG)
        trade, = model.trades
        self.assertEqual((trade.signal_sequence, trade.entry_sequence, trade.exit_sequence,
                          trade.exit_reason, trade.pnl_pips), (1, 3, 4, 'stop', D('-12.1')))
        self.assertEqual(metrics([trade])['closed_trade_drawdown_pips'], D('12.1'))
        self.assertEqual(model.marked_drawdown, D('12.1'))

    def test_end_to_end_never_fills_from_zero_spread_or_stale_side(self):
        spec = dict(dates=['2026-10-01', '2026-10-30'], hypotheses={'trend': ''},
                    cost_scenarios={'base': dict(spread_multiplier='1',
                    slippage_pips_per_side='0', commission_equivalent_pips_per_side='0')},
                    bar_events=1, max_side_age_ms=2000, reset_gap_seconds=60,
                    timeout_seconds=300, hold_events=1, stop_pips=5,
                    entry_latency_ms=250, max_entry_wait_ms=2000)
        events = [event(1, 0, '1.1000', '1.1001'), event(2, 10, '1.1001', '1.1002'),
                  event(3, 20, '1.1002', '1.1003'), event(4, 30, '1.1003', '1.1004'),
                  event(5, 300, '1.1004', '1.1004'), event(6, 400, '1.1004', '1.1005', 2001),
                  event(7, 500, '1.1004', '1.1005'), event(8, 600, '1.1005', '1.1006')]
        (model, opposite), counts = run(events, spec)
        self.assertEqual(counts, dict(eligible=6, nonpositive_or_incomplete=1, stale_side=1))
        self.assertEqual(model.trades[0].entry_sequence, 7)
        self.assertEqual(model.trades[0].exit_sequence, 8)
        self.assertEqual(opposite.trades[0].direction, -1)

    def test_contract_hash_and_terms_must_match_same_bytes(self):
        with self.assertRaisesRegex(ValueError, 'checksum'):
            Contract.from_evidence(CONTRACT.evidence + b' ', CONTRACT.evidence_id)
        from dataclasses import replace
        with self.assertRaisesRegex(ValueError, 'do not match'):
            replace(CONTRACT, tick_size=D('.00001'))

    def test_reset_time_has_no_implicit_midnight(self):
        with self.assertRaises(TypeError):
            validate_snapshot(None, now=NOW, server_zone='UTC', permissions_confirmed=True,
                              reset_evidence_sha256=RESET_EVIDENCE)
        with self.assertRaisesRegex(ValueError, 'reset time'):
            validate_snapshot(None, now=NOW, server_zone='UTC', permissions_confirmed=True,
                              reset_local_time=time(0), reset_evidence_sha256='')
