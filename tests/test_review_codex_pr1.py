"""Claude review specs for Codex PR #1 (execution_offline / research_risk / tick_validation).

These are acceptance specs, not an implementation. They SKIP on branches where
Codex's modules are absent (e.g. Claude's own branch) and RUN on any branch that
contains them. Tests marked expectedFailure describe a defect that was OBSERVED
in Codex commit 109f82c; when Codex fixes it the test reports 'unexpected
success' and the marker must be removed in the same PR. Synthetic fixtures only.
"""
import importlib.util
import unittest
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal as D
from pathlib import Path
from tempfile import TemporaryDirectory

HAVE_CODEX = all(importlib.util.find_spec(m) for m in
                 ('execution_offline', 'research_risk', 'tick_validation'))
if HAVE_CODEX:
    from execution_offline import Contract, Costs, Quote, Size, entry_fill
    from research_risk import Reservation, Snapshot, reserve
    from tick_validation import audit_ticks

NOW = datetime(2026, 11, 19, 12, tzinfo=UTC)


@unittest.skipUnless(HAVE_CODEX, 'Codex PR #1 modules not on this branch')
class ReviewCodexRisk(unittest.TestCase):
    def setUp(self):
        self.snap = Snapshot(NOW, D('5000'), D('5000'), D('0'), D('200'), D('100'), True,
                             NOW.replace(hour=0))
        self.prop = Reservation('one', Size(D('.01'), D('10'), D('500'), D('10')))

    def run_reserve(self, snap=None, ledger=(), prop=None):
        return reserve(snap or self.snap, ledger, prop or self.prop, now=NOW,
                       server_zone='UTC', permissions_confirmed=True)

    def test_baseline_reserves(self):
        self.assertEqual(self.run_reserve(), (self.prop,))

    # RT1/RT2 analogues: FIXED in Codex design (raises ValueError = documented block)
    def test_RT1_nan_equity_blocks(self):
        with self.assertRaises(ValueError):
            self.run_reserve(snap=replace(self.snap, equity=D('NaN')))

    def test_RT2_nan_stop_risk_blocks(self):
        with self.assertRaises(ValueError):
            self.run_reserve(prop=Reservation('one', Size(D('.01'), D('NaN'), D('500'), D('10'))))

    # RT3 analogue: FIXED (type check before comparison)
    def test_RT3_float_blocks(self):
        with self.assertRaises(ValueError):
            self.run_reserve(snap=replace(self.snap, equity=5000.0))

    # RT4 analogue: STILL PRESENT. Floor is hard-coded D('4850'); Snapshot has no account size.
    @unittest.expectedFailure
    def test_RT4_floor_scales_with_account_size(self):
        snap = replace(self.snap, day_open_equity=D('9250'), equity=D('9250'),
                       provider_remaining=D('400'))
        with self.assertRaises(ValueError):   # $10k account, 7.5% down, must block
            self.run_reserve(snap=snap)

    # RT6 analogue: STILL PRESENT. IDs compared raw; 'one' and 'one ' are both accepted.
    @unittest.expectedFailure
    def test_RT6_cosmetic_duplicate_reservation_id_blocks(self):
        with self.assertRaises(ValueError):
            self.run_reserve(ledger=(self.prop,), prop=replace(self.prop, proposal_id='one '))

    # Non-ValueError escape: a non-datetime timestamp raises AttributeError, so a caller
    # that blocks only on ValueError would crash instead of blocking. Spec: ValueError.
    @unittest.expectedFailure
    def test_wrong_timestamp_type_raises_valueerror(self):
        with self.assertRaises(ValueError):
            self.run_reserve(snap=replace(self.snap, timestamp='2026-11-19T12:00:00Z'))


@unittest.skipUnless(HAVE_CODEX, 'Codex PR #1 modules not on this branch')
class ReviewCodexExecution(unittest.TestCase):
    CONTRACT = None

    def setUp(self):
        self.contract = Contract(*map(D, ['100000', '.0001', '.01', '.01', '1', '1', '1', '1',
                                          '1000']), 'synthetic')
        self.costs = Costs(0, D('0'), D('0'))

    # ChatGPT PR#1 finding (1): zero-spread quote must not be executable.
    @unittest.expectedFailure
    def test_zero_spread_quote_not_fillable(self):
        q = Quote(NOW + timedelta(seconds=1), D('1.1000'), D('1.1000'))
        self.assertIsNone(entry_fill([q], 'buy', NOW, timedelta(0), timedelta(seconds=5),
                                     self.contract, self.costs))

    def test_crossed_quote_rejected(self):
        with self.assertRaises(ValueError):
            Quote(NOW, D('1.1001'), D('1.1000'))

    # Spec: a contract whose evidence_id is not a SHA-256 of an archived spec file must not
    # be usable outside unit tests. Currently any non-empty string ('synthetic') is accepted.
    @unittest.expectedFailure
    def test_contract_evidence_id_must_be_sha256(self):
        with self.assertRaises(ValueError):
            Contract(*map(D, ['100000', '.0001', '.01', '.01', '1', '1', '1', '1', '1000']),
                     'synthetic')


@unittest.skipUnless(HAVE_CODEX, 'Codex PR #1 modules not on this branch')
class ReviewCodexValidator(unittest.TestCase):
    def audit(self, body):
        with TemporaryDirectory() as d:
            p = Path(d) / 'q.csv'
            p.write_text(body)
            return audit_ticks(p, source='synthetic', zone_name='UTC',
                               extreme_spread=D('.01'), gap_seconds=60)

    # ChatGPT PR#1 finding (2): a file whose only quote is zero-spread must not be reported
    # as fill-eligible. Spec: report exposes a machine-enforced 'fill_eligible' false / row mask.
    @unittest.expectedFailure
    def test_all_zero_spread_file_not_fill_eligible(self):
        r = self.audit('timestamp,bid,ask\n2026-11-19T12:00:00+00:00,1.1,1.1\n')
        self.assertIn('fill_eligible', r)
        self.assertFalse(r['fill_eligible'])

    def test_crossed_file_structurally_invalid(self):
        self.assertFalse(self.audit('timestamp,bid,ask\n2026-11-19T12:00:00+00:00,1.2,1.1\n')
                         ['structurally_valid'])


if __name__ == '__main__':
    unittest.main()
