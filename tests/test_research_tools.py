import os, sys, tempfile, unittest, hashlib
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'research'))
import evidence_inventory as ei
import reported_claims_arithmetic as rca


class InventoryTests(unittest.TestCase):
    def test_detects_ok_missing_mismatch_and_extra(self):
        with tempfile.TemporaryDirectory() as d:
            open(os.path.join(d, 'a.txt'), 'wb').write(b'hello')
            open(os.path.join(d, 'b.txt'), 'wb').write(b'changed')
            open(os.path.join(d, 'extra.bin'), 'wb').write(b'x')
            good = hashlib.sha256(b'hello').hexdigest()
            with open(os.path.join(d, 'PACKAGE_SHA256.txt'), 'w') as f:
                f.write(f'{good}  a.txt\n{"0"*64}  b.txt\n{"1"*64}  .gitignore\n')
            st = {m['path']: m['status'] for m in ei.inventory(d)['manifest_check']}
            self.assertEqual(st, {'a.txt': 'OK', 'b.txt': 'HASH_MISMATCH',
                                  '.gitignore': 'MISSING', 'extra.bin': 'NOT_IN_MANIFEST'})

    def test_g0_fails_without_owner_artifacts(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(ei.inventory(d)['g0_artifact_chain'], 'FAIL')

    def test_docs_mentioning_r21_do_not_count_as_artifacts(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, 'docs'))
            open(os.path.join(d, 'docs', 'R21_notes.md'), 'w').write('x')
            r21 = [o for o in ei.inventory(d)['owner_artifacts'] if o['artifact'].startswith('R21 complete original')]
            self.assertEqual(r21[0]['status'], 'ABSENT')


class ArithmeticTests(unittest.TestCase):
    def test_wilson_known_value(self):
        lo, hi = rca.wilson(21, 35)
        self.assertAlmostEqual(lo, 0.436, places=3)
        self.assertAlmostEqual(hi, 0.744, places=3)

    def test_expected_max_normal(self):
        self.assertAlmostEqual(rca.expected_max_std_normal(1), 0.0, places=4)
        self.assertAlmostEqual(rca.expected_max_std_normal(2), 1 / 3.141592653589793 ** 0.5, places=4)

    def test_r21_cost_derivation(self):
        txt = '\n'.join(rca.run())
        self.assertIn('implied total base cost        = $40.80', txt)
        self.assertIn('NOT A BACKTEST', rca.__doc__)


if __name__ == '__main__':
    unittest.main()


import target_attainability as ta


class AttainabilityTests(unittest.TestCase):
    def test_zero_drift_is_ratio(self):
        self.assertAlmostEqual(ta.p_target_first(0, 10, 400, 150), 150 / 550)

    def test_small_drift_continuous_near_zero_drift(self):
        self.assertAlmostEqual(ta.p_target_first(1e-9, 10, 400, 150), 150 / 550, places=4)

    def test_matches_simulation(self):
        # small barriers keep the walk fast; tolerance covers MC error + overshoot bias
        p = ta.p_target_first(0.5, 5, 40, 20)
        self.assertAlmostEqual(ta.simulate(0.5, 5, 40, 20, paths=3000), p, delta=0.05)

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            ta.p_target_first(0.1, 0, 400, 150)
