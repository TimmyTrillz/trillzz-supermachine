"""Future-poisoning causality test for EVERY variant of EVERY strategy (89), plus leak-injection controls.
Method: at cut time T (mid-session, so the current day/H4 block is incomplete), every bar AFTER T is replaced with random garbage (random walk x +-5%,
volume x random) while keeping timestamps. A causal strategy must emit exactly the same signals with timestamp <= T as on clean data.
This is stronger than truncation: truncation recomputes partial-day aggregates, poisoning exposes any read of a not-yet-completed day/block/bar.
Controls: two deliberately leaky strategies MUST be detected, otherwise the test has no power."""
import sys, os, random, copy, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import strategies1, strategies2
from strategies1 import prep, r1

OUT = os.path.join(ROOT, 'outputs')
raw = {s: load(s) for s in SYMS}
CUTS = [dt.datetime(2023, 4, 12, 10, 30), dt.datetime(2023, 11, 8, 15, 15), dt.datetime(2024, 5, 22, 13, 45), dt.datetime(2024, 10, 2, 7, 0),
        # cuts aligned so that the signal bar of specific strategies is the LAST bar before the poisoned future (maximises leak sensitivity)
        dt.datetime(2023, 6, 14, 17, 45), dt.datetime(2024, 3, 12, 0, 0), dt.datetime(2023, 9, 12, 11, 45), dt.datetime(2024, 8, 5, 0, 0),
        dt.datetime(2023, 10, 9, 7, 45), dt.datetime(2024, 9, 9, 3, 45), dt.datetime(2023, 5, 16, 11, 45), dt.datetime(2024, 1, 17, 23, 45)]


def poison(raw, cut, seed):
    rnd = random.Random(seed); out = {}
    for s in SYMS:
        d = {k: list(v) for k, v in raw[s].items()}
        n = len(d['t']); i0 = next((i for i in range(n) if d['dt'][i] > cut), n)
        px = d['c'][i0 - 1]
        for i in range(i0, n):
            px *= 1 + rnd.uniform(-0.01, 0.01)
            o = px; c = px * (1 + rnd.uniform(-0.004, 0.004)); h = max(o, c) * (1 + rnd.uniform(0, 0.003)); l = min(o, c) * (1 - rnd.uniform(0, 0.003))
            d['o'][i], d['h'][i], d['l'][i], d['c'][i] = o, h, l, c; d['v'][i] = rnd.uniform(1, 5000)
        out[s] = d
    return out


def keys(ctx, sigs, cut):
    return {(s, ctx[s]['t'][i], side, st, tg, h) for (s, i, side, st, tg, h) in sigs if ctx[s]['dt'][i] <= cut}


# ---- leaky controls
def leak_today_close(ctx, p):  # uses TODAY's full-day close at day start (future info)
    out = []
    for s in SYMS:
        d = ctx[s]
        for i in range(d['start'], d['n']):
            if d['slot'][i] != 40: continue
            k = d['dayidx'][i]
            if k < 1: continue
            out.append((s, i, 'BUY' if d['dclose'][k] > d['dopen'][k] else 'SELL', 20, 20, 8))
    return out
def leak_next_bar(ctx, p):  # peeks at next bar close
    out = []
    for s in SYMS:
        d = ctx[s]
        for i in range(d['start'], d['n'] - 1):
            out.append((s, i, 'BUY' if d['c'][i + 1] > d['c'][i] else 'SELL', 10, 10, 4))
    return out


clean = prep(raw)
poisoned = {c: prep(poison(raw, c, 17 + k)) for k, c in enumerate(CUTS)}
lines = []; fails = 0; total = 0
tests = [(m.__name__, sid, vi, gen, p) for m in (strategies1, strategies2) for sid, (gen, grid) in m.STRATS.items() for vi, p in enumerate(grid, 1)]
for (mn, sid, vi, gen, p) in tests:
    base = gen(clean, p); res = []
    for c in CUTS:
        a = keys(clean, base, c); b = keys(poisoned[c], gen(poisoned[c], p), c)
        res.append((a == b, len(a)))
    ok = all(r[0] for r in res); total += 1; fails += (not ok)
    lines.append(f"{'PASS' if ok else 'FAIL'}  {sid} v{vi:02d} {p}  signals<=cut per cut: {[r[1] for r in res]}")
ctl = []
for name, g in (('LEAK_TODAY_CLOSE', leak_today_close), ('LEAK_NEXT_BAR', leak_next_bar)):
    base = g(clean, {}); det = []
    for c in CUTS:
        det.append(keys(clean, base, c) != keys(poisoned[c], g(poisoned[c], {}), c))
    ctl.append(f"{'DETECTED' if any(det) else 'NOT DETECTED (TEST HAS NO POWER)'}  control {name}: detections per cut {det}")
txt = (f"# Future-poisoning causality test\nCuts: {[str(c) for c in CUTS]}\n\nVariants tested: {total}; FAILED (non-causal): {fails}\n\n## Leak-injection controls (must be DETECTED)\n" + "\n".join(ctl) + "\n\n## Per-variant\n" + "\n".join(lines) + "\n")
open(os.path.join(OUT, 'audit', 'causality_poison_test.md'), 'w').write(txt)
print(f"variants {total} failed {fails}"); print("\n".join(ctl))
