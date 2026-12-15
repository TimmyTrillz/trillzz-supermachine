import unittest
from risk_scenarios import simulate
class RiskTests(unittest.TestCase):
 def test_certain_win(self):
  x=simulate(25,1,200,'internal_guards',paths=20,days=10,seed=1);self.assertEqual(x['pass_probability'],1.0);self.assertEqual(x['median_days_if_pass'],4.)
 def test_all_unresolved_when_horizon_too_short(self):
  x=simulate(5,.1,400,'internal_guards',paths=100,days=1,seed=1);self.assertEqual(x['unresolved_probability'],1.0)
 def test_probability_partition(self):
  x=simulate(25,.1,200,'internal_guards',paths=1000,days=100,seed=2);self.assertAlmostEqual(x['pass_probability']+x['shutdown_or_breach_probability']+x['unresolved_probability'],1.)
if __name__=='__main__':unittest.main()
