"""Synthetic unit fixtures only. No market records or observed fills."""
from dataclasses import replace
from datetime import UTC, datetime, time, timedelta
from decimal import Decimal as D
from functools import partial
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from execution_offline import (CONTRACT_FIELDS, Contract, Costs, FillContext, Quote, Size, entry_fill,
                               market_price, size_for_stop, stop_price, trade_pnl)
from research_risk import Reservation, Snapshot, reserve
from tick_validation import audit_ticks

NOW = datetime(2026, 11, 19, 12, tzinfo=UTC)
def build_contract(**changes):
    values = dict(zip(CONTRACT_FIELDS, ['100000', '.0001', '.01', '.01', '1',
                                       '1', '1', '1', '1000']))
    values.update(changes)
    evidence = json.dumps(values).encode()
    return Contract.from_evidence(evidence, hashlib.sha256(evidence).hexdigest())


CONTRACT = build_contract()
RESET_EVIDENCE = hashlib.sha256(b'synthetic midnight reset fixture').hexdigest()
COSTS = Costs(1, D('2'), D('1'))


class TickAuditTests(unittest.TestCase):
    def audit(self, body):
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'synthetic.csv'
            encoded = body.encode()
            path.write_bytes(encoded)
            report = audit_ticks(path, source='synthetic', zone_name='Europe/London',
                                 extreme_spread=D('.01'), gap_seconds=60)
            self.assertEqual(report['sha256'], hashlib.sha256(encoded).hexdigest())
            self.assertEqual(path.read_bytes(), encoded)
            return report

    def test_dst_fold_and_audit_counters(self):
        report = self.audit('timestamp,bid,ask\n'
                            '2026-10-25T01:59:00+01:00,1,1\n'
                            '2026-10-25T01:01:00+00:00,1,1.01\n'
                            '2026-10-25T01:00:00+00:00,2,1\n'
                            '2026-10-25T01:02:00+02:00,1,1\n'
                            '2026-10-25T01:02:00+00:00,,1\n')
        self.assertEqual(report['first_utc'], '2026-10-25T00:59:00+00:00')
        for key in ('zero_spread', 'extreme_spread', 'crossed', 'out_of_order',
                    'invalid', 'missing', 'gaps'):
            self.assertEqual(report[key], 1, key)
        self.assertFalse(report['structurally_valid'])

    def test_clean_data_and_wrong_schema(self):
        self.assertTrue(self.audit('timestamp,bid,ask\n2026-10-25T02:00:00+00:00,1,1.001\n')
                        ['structurally_valid'])
        self.assertFalse(self.audit('timestamp,mid\n')['schema_ok'])

    def test_empty_and_unterminated_csv(self):
        self.assertFalse(self.audit('timestamp,bid,ask\n')['structurally_valid'])
        self.assertEqual(self.audit('timestamp,bid,ask\n"unterminated')['invalid'], 1)


class ExecutionTests(unittest.TestCase):
    def setUp(self):
        self.entry = partial(entry_fill, context_for=lambda quote: FillContext(quote.time, True))
        self.stop = partial(stop_price, context=FillContext(NOW, True))
        self.market = partial(market_price, context=FillContext(NOW, True))

    def test_long_gap_and_short_ask_trigger(self):
        quote = Quote(NOW, D('1.0900'), D('1.0903'))
        self.assertEqual(self.stop(quote, 'buy', D('1.0950'), CONTRACT, COSTS), D('1.0899'))
        self.assertEqual(self.stop(quote, 'sell', D('1.0902'), CONTRACT, COSTS), D('1.0904'))
        self.assertIsNone(self.stop(quote, 'sell', D('1.0905'), CONTRACT, COSTS))

    def test_latency_and_timeout(self):
        at_signal = Quote(NOW, D('1.0900'), D('1.0902'))
        later = replace(at_signal, time=NOW + timedelta(milliseconds=300))
        self.assertEqual(self.entry([at_signal, later], 'buy', NOW, timedelta(milliseconds=200),
                                    timedelta(seconds=1), CONTRACT, COSTS), (later, D('1.0903')))
        self.assertIsNone(self.entry([at_signal, later], 'buy', NOW, timedelta(0),
                                     timedelta(milliseconds=100), CONTRACT, COSTS))

    def test_zero_spread_never_executes(self):
        zero = Quote(NOW + timedelta(milliseconds=100), D('1.09'), D('1.09'))
        valid = Quote(NOW + timedelta(milliseconds=200), D('1.0899'), D('1.0901'))
        with self.assertRaisesRegex(ValueError, 'positive spread'):
            self.market(zero, 'buy', CONTRACT, COSTS)
        for side in ('buy', 'sell'):
            with self.assertRaisesRegex(ValueError, 'positive spread'):
                self.stop(zero, side, D('1.09'), CONTRACT, COSTS)
        self.assertIsNone(self.entry([zero], 'buy', NOW, timedelta(0),
                                     timedelta(seconds=1), CONTRACT, COSTS))
        self.assertEqual(self.entry([zero, valid], 'buy', NOW, timedelta(0),
                                    timedelta(seconds=1), CONTRACT, COSTS),
                         (valid, D('1.0902')))

    def test_invalid_quotes_fail_closed(self):
        for bid, ask in ((D('2'), D('1')), (D('NaN'), D('1')),
                         (D('0'), D('1')), (1.0, D('2'))):
            with self.subTest(bid=bid, ask=ask), self.assertRaises(ValueError):
                Quote(NOW, bid, ask)
        with self.assertRaises(ValueError):
            self.market(None, 'sell', CONTRACT, COSTS)
        with self.assertRaises(ValueError):
            self.entry([None], 'buy', NOW, timedelta(0), timedelta(seconds=1), CONTRACT, COSTS)

    def test_pnl_conversion_and_fees(self):
        contract = build_contract(quote_loss_to_account='2')
        self.assertEqual(trade_pnl('buy', D('1.1000'), D('1.0900'), D('.01'),
                                   contract, COSTS), D('-20.05'))
        self.assertEqual(trade_pnl('sell', D('1.1000'), D('1.0900'), D('.01'),
                                   contract, COSTS), D('9.95'))

    def test_size_uses_grid_margin_and_stressed_stop(self):
        def size(margin, contract=CONTRACT):
            return size_for_stop('buy', D('1.1000'), D('1.0950'), 2, contract, COSTS,
                                 risk_budget=D('12.50'), notional_budget=D('1000'),
                                 free_margin=margin)
        self.assertEqual(size(D('10')), Size(D('.01'), D('5.35'), D('1000'), D('10')))
        self.assertIsNone(size(D('9.99')))
        self.assertIsNone(size(D('10'), build_contract(base_to_account='1.1')))
        with self.assertRaises(ValueError):
            replace(CONTRACT, margin_per_lot_account=None)


class RiskTests(unittest.TestCase):
    def setUp(self):
        self.snapshot = Snapshot(NOW, D('5000'), D('5000'), D('0'), D('200'),
                                 D('100'), True, NOW.replace(hour=0), D('5000'), D('0'))
        self.proposal = Reservation('one', Size(D('.01'), D('10'), D('500'), D('10')))

    def check(self, snapshot, ledger=(), permission=True):
        return reserve(snapshot, ledger, self.proposal, now=NOW,
                       server_zone='UTC', permissions_confirmed=permission,
                       reset_local_time=time(0), reset_evidence_sha256=RESET_EVIDENCE)

    def test_reservation_and_duplicate(self):
        self.assertEqual(self.check(self.snapshot), (self.proposal,))
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            self.check(self.snapshot, (self.proposal,))

    def test_scaled_floor_with_projected_stop_risk(self):
        account = replace(self.snapshot, account_size=D('10000'),
                          day_open_equity=D('9710'), equity=D('9710'))
        self.assertEqual(self.check(account), (self.proposal,))
        with self.assertRaisesRegex(ValueError, 'budget'):
            self.check(replace(account, equity=D('9709.99')))

    def test_realized_and_open_losses_consume_daily_budget_together(self):
        account = replace(self.snapshot, realized_losses=D('25'), floating_losses=D('16'),
                          equity=D('4984'))
        with self.assertRaisesRegex(ValueError, 'budget'):
            self.check(account)
        self.assertEqual(self.check(replace(account, floating_losses=D('15'))), (self.proposal,))

    def test_unverified_size_or_floating_losses_block(self):
        for account in (replace(self.snapshot, account_size=None),
                        replace(self.snapshot, account_size=D('1')),
                        replace(self.snapshot, floating_losses=None),
                        replace(self.snapshot, floating_losses=D('NaN'))):
            with self.subTest(account=account), self.assertRaises(ValueError):
                self.check(account)

    def test_permissions_staleness_and_rollover(self):
        for snapshot, permission in (
            (self.snapshot, False),
            (replace(self.snapshot, timestamp=NOW - timedelta(seconds=3)), True),
            (replace(self.snapshot, day_open_timestamp=NOW - timedelta(days=1)), True),
            (replace(self.snapshot, rollover_confirmed=False), True),
        ):
            with self.subTest(snapshot=snapshot, permission=permission):
                with self.assertRaisesRegex(ValueError, 'unverified'):
                    self.check(snapshot, permission=permission)

    def test_floating_drawdown_provider_remaining_and_reservations(self):
        for snapshot in (replace(self.snapshot, equity=D('4959')),
                         replace(self.snapshot, provider_remaining=D('19')),
                         replace(self.snapshot, free_margin=D('19'))):
            with self.subTest(snapshot=snapshot):
                with self.assertRaisesRegex(ValueError, 'budget'):
                    self.check(snapshot, (replace(self.proposal, proposal_id='existing'),))


if __name__ == '__main__':
    unittest.main()
