"""Engine v5 swap tests and batch-3 proxy tests (hand-calculated)."""
import math
import os
import sys
from datetime import datetime, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fxlab.engine import Signal, CostModel
from fxlab.engine_v5 import swap_nights, simulate_one
from fxlab.batch3_liquidity import cs_pair
from test_engine_v2 import bars

C = CostModel("T", {"EURUSD": 1.0}, rollover_mult=1.0, use_recorded_max=False, entry_slip_pips=0.0,
              stop_slip_pips=0.0, commission_usd_rt=0.07)


def test_swap_nights_three_day_holds():
    # Mon 01:00 -> Thu 01:00 crosses Tue(1) + Wed(1) + Thu 00:00 triple(3) = 5 nights, no weekend
    assert swap_nights(datetime(2024, 3, 18, 1), datetime(2024, 3, 21, 1)) == (5, False)
    # Thu 01:00 -> Tue 01:00 crosses Fri(1) + Mon(0, weekend) + Tue(1) = 2 nights, weekend crossed
    assert swap_nights(datetime(2024, 3, 21, 1), datetime(2024, 3, 26, 1)) == (2, True)
    # Wed 01:00 -> Mon 01:00 crosses Thu(3) + Fri(1) + Mon(0) = 4
    assert swap_nights(datetime(2024, 3, 20, 1), datetime(2024, 3, 25, 1)) == (4, True)
    # same-day trade: 0
    assert swap_nights(datetime(2024, 3, 20, 1), datetime(2024, 3, 20, 21)) == (0, False)


def test_swap_charged_in_usd_and_never_zero_by_default():
    # Flat market, BUY Mon 00:45 signal, 1-pip spread, $0.07 commission, 288-slot hold -> exit Thu 01:00: 5 nights
    t0 = datetime(2024, 3, 18, 0, 45)
    times = [t0 + timedelta(minutes=15) * k for k in range(300)]
    p = bars([(1.1, 1.10001, 1.09999, 1.1)] * 300, times=times)
    t = simulate_one(p, Signal("EURUSD", 0, "BUY", 500, 500, 288), C, "X", swap_pips_per_night=0.5)
    # pnl before swap = -1.0 pip = -$0.10 - $0.07 = -$0.17 ; swap = 5 x 0.5 = 2.5 pips = $0.25 ; all-in = -$0.42
    assert t.swap_nights == 5 and abs(t.swap_usd - 0.25) < 1e-9 and abs(t.pnl_usd_all_in + 0.42) < 1e-9
    assert t.exit_fill_time == datetime(2024, 3, 21, 1, 0)


def test_corwin_schultz_pair_hand_calc():
    # Two bars with identical range and no overlap growth: H1=H2=1.0010, L1=L2=1.0000
    # beta = 2*ln(1.001)^2 ; gamma = ln(1.001)^2 ; alpha = (sqrt(2b)-sqrt(b))/k - sqrt(g/k), k = 3-2*sqrt2
    x = math.log(1.0010 / 1.0000)
    k = 3 - 2 * math.sqrt(2)
    b, g = 2 * x * x, x * x
    a = (math.sqrt(2 * b) - math.sqrt(b)) / k - math.sqrt(g / k)
    s = max(0.0, 2 * (math.exp(a) - 1) / (1 + math.exp(a)))
    assert abs(cs_pair(1.0010, 1.0000, 1.0010, 1.0000) - s) < 1e-15 and s > 0
    # A trending pair (two-day range = sum of ranges) gives a negative alpha -> set to 0
    assert cs_pair(1.0010, 1.0000, 1.0020, 1.0010) == 0.0
