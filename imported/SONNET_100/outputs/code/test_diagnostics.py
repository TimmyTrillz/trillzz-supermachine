"""Power/size test of the diagnostics harness on SYNTHETIC events: planted positive edge must be detected, null and negative must not.
Writes outputs/audit/diagnostics_tests.txt"""
import sys, os, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import diagnostics as D
res = []
def make(mean, n_per_year=300, sd=8.0, seed=1):
    r = random.Random(seed); ev = []
    for y in (2023, 2024):
        for k in range(n_per_year):
            ev.append({'year': y, 'week': (y - 2023) * 52 + (k * 52) // n_per_year, 'gross': r.gauss(mean, sd), 'cb': 1.0, 'cs': 2.0})
    return ev
D.RES.clear()
a = D.summarize('T', 'planted +3.0 pips gross (post-cost +2.0)', 'syn', make(3.0), '', True)
b = D.summarize('T', 'null 0 pips gross', 'syn', make(0.0, seed=2), '', True)
c = D.summarize('T', 'planted -3 pips', 'syn', make(-3.0, seed=3), '', True)
d = D.summarize('T', 'edge exists but < cost (+0.8 gross, cost 1.0)', 'syn', make(0.8, seed=4), '', True)
e = D.summarize('T', 'planted +3.0 but only 50 events/yr', 'syn', make(3.0, n_per_year=50, seed=5), '', True)
res.append(f"{'PASS' if a['meets_implement_rule']=='YES' else 'FAIL'} planted +2.0 post-cost edge detected (CI99 low {a['post_ci99_low']})")
res.append(f"{'PASS' if b['meets_implement_rule']=='NO' else 'FAIL'} null not flagged (post mean {b['mean_post_cost_pips']}, CI99 [{b['post_ci99_low']},{b['post_ci99_high']}])")
res.append(f"{'PASS' if c['meets_implement_rule']=='NO' else 'FAIL'} negative edge not flagged")
res.append(f"{'PASS' if d['meets_implement_rule']=='NO' else 'FAIL'} gross edge below cost not flagged (post mean {d['mean_post_cost_pips']})")
res.append(f"{'PASS' if e['meets_implement_rule']=='NO' else 'FAIL'} too few trades/yr blocks implementation")
# false-positive rate of the 99% rule under null: 40 seeds
fp = sum(1 for sd_ in range(40) if D.summarize('T', 'null', 'syn', make(1.0, seed=100 + sd_), '', True)['meets_implement_rule'] == 'YES')
res.append(f"INFO null-after-cost (gross 1.0 = cost 1.0) false-positive rate over 40 seeds: {fp}/40 (target <= 1)")
open(os.path.join(D.OUT, 'audit', 'diagnostics_tests.txt'), 'w').write("\n".join(res) + "\n"); print("\n".join(res))
