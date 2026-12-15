"""Synthetic checks of the M85 engine (no real prices)."""
import os
import random
import sys
from datetime import datetime, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import m85_run as m


def synth(n=40000, seed=5):
    rng, out, t, p = random.Random(seed), [], datetime(2015, 1, 5), 110.0
    while len(out) < n:
        if t.weekday() < 5:
            o = p
            path = [o]
            for _ in range(4):
                path.append(path[-1] + rng.gauss(0, 0.03))
            p = path[-1]
            out.append((t, o, max(path), min(path), p))
        t += timedelta(minutes=15)
    return out


def test_no_lookahead_and_rules():
    b = synth()
    full = m.simulate(b, m.COSTS["FN"])
    assert len(full) > 20
    cut = 30000
    changed = b[:cut] + [(t, o * 1.1, h * 1.1, l * 1.1, c * 1.1) for t, o, h, l, c in b[cut:]]
    T = str(b[cut][0])
    early = [t for t in full if t["exit_time"] < T]
    assert early and early == [t for t in m.simulate(changed, m.COSTS["FN"]) if t["exit_time"] < T]
    for a, z in zip(full, full[1:]):
        assert z["entry_time"] > a["exit_time"]                     # one position at a time
    for t in full:
        e, x = datetime.fromisoformat(t["entry_time"]), datetime.fromisoformat(t["exit_time"])
        assert not (e.weekday() == 4 and e.hour >= 17) and x - e <= timedelta(hours=73) and x.isocalendar()[:2] == e.isocalendar()[:2]
        if t["why"] == "stop":
            assert -1.2 < t["R"] < -0.98


def test_higher_costs_lose_more_on_random_prices():
    b = synth(seed=8)
    f, s = m.simulate(b, m.COSTS["FN"]), m.simulate(b, m.COSTS["STRESS"])
    assert sum(t["R"] for t in s) / len(s) < sum(t["R"] for t in f) / len(f)
