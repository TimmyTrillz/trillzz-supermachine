import unittest
from a1_backtest import exit_path
class TestExecution(unittest.TestCase):
 def test_long_time_and_cost(self):
  bars=[(1,1.0001,.9999)]*17
  x=exit_path(bars,1,1,.01,.00015,.00001)
  self.assertAlmostEqual(x['net_usd'],-.24,places=6); self.assertEqual(x['exit_reason'],'time')
 def test_short_time_and_cost(self):
  bars=[(1,1.0001,.9999)]*17
  x=exit_path(bars,1,-1,.01,.00015,.00001)
  self.assertAlmostEqual(x['net_usd'],-.24,places=6)
 def test_both_touched_worst_first(self):
  bars=[(1,1.02,.98)]*17
  x=exit_path(bars,1,1,.01,0,0)
  self.assertEqual(x['exit_reason'],'stop_ambiguous');self.assertAlmostEqual(x['net_usd'],-10.07)
 def test_gap_not_stop_price(self):
  bars=[(1,1.001,.999),(.98,.981,.979)]+[(.98,.981,.979)]*15
  x=exit_path(bars,1,1,.01,0,0)
  self.assertEqual(x['exit_reason'],'stop_gap');self.assertAlmostEqual(x['net_usd'],-20.07)
 def test_target_no_gap_improvement(self):
  bars=[(1,1.001,.999),(1.02,1.021,1.019)]+[(1.02,1.021,1.019)]*15
  x=exit_path(bars,1,1,.01,0,0)
  self.assertEqual(x['exit_reason'],'target_gap_no_improvement');self.assertAlmostEqual(x['net_usd'],9.93)
if __name__=='__main__':unittest.main()
