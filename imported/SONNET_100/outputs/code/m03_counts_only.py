"""PRE-FREEZE sample-size check: EVENT COUNTS ONLY. No outcome (return) is computed or printed."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import strategies1, m03_lib as M
raw = {s: load(s) for s in SYMS}; ctx = strategies1.prep(raw)
for label, hours in (('NY-hours 16-23 broker', (16, 23)), ('all hours', None)):
    for off in (0, 14, 26, 39):
        tot = {}
        for s in SYMS:
            ev, sk = M.find_events(ctx, s, off, 1.0, hours)
            for e in ev: tot[(e['class'], e['year'])] = tot.get((e['class'], e['year']), 0) + 1
        print(label, 'offset', off, {k: v for k, v in sorted(tot.items())})
