import json
import os
import subprocess
import sys
import unittest

from recovery_candidate import Hold, digest, intent_key, review


class FixtureAuthority:
    """Test-only effect counter held by the parent process, outside workers."""

    def __init__(self, side="sell"):
        self.intent = dict(scope="fixture-EURUSD", position="P17", episode="stop-1", side=side,
                           requested_units=1000, before_units=1000, created_ms=5000)
        self.key = intent_key("fixture-EURUSD", "P17", "stop-1")
        self.initial = self.body(None, 1000, 8, "")
        self.checkpoint = dict(epoch="demo-1", sequence=8, digest=digest(self.initial))
        self.records = {}
        self.effects = {}

    def reserve(self, intent):
        key = intent_key(intent["scope"], intent["position"], intent["episode"])
        if key in self.records and intent != self.records[key]:
            raise Hold("same authority key with conflicting economics")
        first = key not in self.records
        self.records[key] = dict(intent)
        return first

    def fill(self, key, deal):
        assert key in self.records
        old = self.effects.setdefault(deal["execution"], dict(deal))
        if old != deal:
            raise Hold("execution replay conflicts")

    def body(self, status, remaining, seq=9, ancestor=None):
        if ancestor is None:
            ancestor = self.checkpoint["digest"]
        record = None if status is None else dict(intent=self.key, side=self.intent["side"],
            requested_units=self.intent["requested_units"], status=status, fills=list(self.effects.values()))
        return dict(scope="fixture-EURUSD", position="P17", position_side="long" if self.intent["side"] == "sell" else "short",
                    epoch="demo-1", sequence=seq, ancestor=ancestor, complete=True,
                    through_ms=6000, remaining_units=remaining, record=record)

    def args(self, status, remaining, **body):
        view = self.body(status, remaining, **body)
        view.update(challenge="fresh-parent-request", issued_ms=6100)
        return dict(view=view, intent=self.intent, authenticated=True, challenge="fresh-parent-request",
                    checkpoint=self.checkpoint, trusted_now_ms=6110)


A = dict(execution="exec-A", units=400, price_points=109908, fee_cents=2, ms=5000)
B = dict(execution="exec-B", units=600, price_points=109880, fee_cents=3, ms=5250)


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.a = FixtureAuthority()

    def test_stable_key_exact_retry_and_conflicting_request(self):
        self.assertTrue(self.a.reserve(self.a.intent))
        self.assertFalse(self.a.reserve(self.a.intent))
        with self.assertRaisesRegex(Hold, "conflicting economics"):
            self.a.reserve(dict(self.a.intent, requested_units=999))
        self.a.fill(self.a.key, A)
        self.a.fill(self.a.key, A)
        self.assertEqual(len(self.a.effects), 1)
        with self.assertRaisesRegex(Hold, "conflicts"):
            self.a.fill(self.a.key, dict(A, units=399))

    def test_partial_and_delayed_ack_do_not_reissue(self):
        a = self.a
        a.reserve(a.intent)
        a.fill(a.key, A)
        pending = a.args("partial", 600)
        checkpoint = dict(epoch="demo-1", sequence=9,
                          digest=digest(a.body("partial",600)))
        pending["view"]["record"]["fills"].append(A)
        self.assertEqual(review(**pending), dict(state="HOLD_PARTIAL", filled_units=400,
                         remaining_units=600, fee_cents=2, new_risk=False))
        a.fill(a.key, B)
        latest = a.args("filled", 0, seq=10)
        latest["checkpoint"] = checkpoint
        latest["view"]["ancestor"] = checkpoint["digest"]
        self.assertEqual(review(**latest)["state"], "FLAT_CONFIRMED")
        pending["checkpoint"] = dict(epoch="demo-1", sequence=10, digest=digest(latest["view"]))
        with self.assertRaisesRegex(Hold, "rewound"):
            review(**pending)
        self.assertEqual(len(a.effects), 2)

    def test_receipt_and_residual_dont_match(self):
        a = self.a
        a.reserve(a.intent)
        a.fill(a.key, A)
        with self.assertRaisesRegex(Hold, "remaining exposure"):
            review(**a.args("partial", 0))
        conflicting = a.args("partial", 600)
        conflicting["view"]["record"]["fills"].append(dict(A, fee_cents=99))
        with self.assertRaisesRegex(Hold, "conflicting execution"):
            review(**conflicting)
        settled = review(**a.args("canceled", 600))
        self.assertEqual((settled["state"], settled["remaining_units"], settled["new_risk"]),
                         ("RESIDUAL_REVIEW", 600, False))

    def test_missing_receipt_even_on_complete_watermark_fences(self):
        self.assertEqual(review(**self.a.args(None, 1000))["state"], "HOLD_MISSING_RECEIPT")
        with self.assertRaisesRegex(Hold, "changed"):
            review(**self.a.args(None, 0))

    def test_stale_or_forged_head_cannot_unfence(self):
        a = self.a
        for mutation, reason in [
            ({"authenticated":False}, "authority"), ({"checkpoint":None}, "authority"),
            ({"challenge":"old-request"}, "current request"), ({"trusted_now_ms":8000}, "stale"),
        ]:
            with self.subTest(mutation=mutation), self.assertRaisesRegex(Hold, reason):
                review(**(a.args(None, 1000) | mutation))
        for mutation, reason in [
            ({"epoch":"new-epoch"}, "lineage"), ({"sequence":7}, "rewound"),
            ({"sequence":8,"remaining_units":0}, "forked"), ({"ancestor":"unrelated"}, "ancestry"),
            ({"complete":False}, "coverage"), ({"through_ms":6101}, "coverage"),
        ]:
            args = a.args(None, 1000)
            args["view"].update(mutation)
            with self.subTest(mutation=mutation), self.assertRaisesRegex(Hold, reason):
                review(**args)

    def test_short_residual_and_wrong_direction(self):
        a = FixtureAuthority("buy")
        a.reserve(a.intent)
        a.fill(a.key, A)
        self.assertEqual(review(**a.args("partial", 600))["remaining_units"],600)
        args = a.args("partial",600)
        args["view"]["position_side"] = "long"
        with self.assertRaisesRegex(Hold, "direction"):
            review(**args)

    def test_abrupt_worker_exit_and_competing_restart_read_authority(self):
        a = self.a
        a.reserve(a.intent)
        a.fill(a.key, A)
        a.fill(a.key, B)
        payload = json.dumps(a.args("filled",0))
        before = subprocess.run([sys.executable,"-B",__file__,"--exit-after-review"], input=payload,
                                text=True, capture_output=True, timeout=15)
        self.assertEqual(before.returncode,71)
        workers = [subprocess.Popen([sys.executable,"-B",__file__,"--review"], stdin=subprocess.PIPE,
                                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for _ in range(2)]
        for p in workers:
            output, error = p.communicate(payload, timeout=15)
            self.assertEqual(p.returncode,0,error)
            self.assertEqual(json.loads(output)["state"],"FLAT_CONFIRMED")
        self.assertFalse(a.reserve(a.intent))
        self.assertEqual(len(a.effects),2)


if __name__ == "__main__":
    if len(sys.argv) == 2 and sys.argv[1] in ("--review", "--exit-after-review"):
        decision = review(**json.load(sys.stdin))
        if sys.argv[1] == "--exit-after-review":
            os._exit(71)
        print(json.dumps(decision))
    else:
        unittest.main(verbosity=2)
