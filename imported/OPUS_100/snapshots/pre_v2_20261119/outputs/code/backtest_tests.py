"""Deterministic synthetic tests of engine.py + real-data structural checks + future-poison look-ahead test.
Writes outputs/BACKTEST_TEST_RESULTS.md. Run from workspace root: python outputs/code/backtest_tests.py"""
import os, sys, csv, random, json, math
from datetime import datetime, timedelta
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E
from engine import SYMS, load, simulate, stats, daily_equity, Emitter, ROOT, PIP
import strategies_batch1 as S1, strategies_batch2 as S2

OUT = os.path.join(ROOT, "outputs"); CANDS = {**S1.CANDS, **S2.CANDS}
LOG = []; FAILS = []
def check(name, cond, detail=""):
    LOG.append((name, "PASS" if cond else "FAIL", detail))
    if not cond: FAILS.append(name)
def close(a, b, tol=1e-9): return abs(a - b) < tol

# ---------- synthetic bar builder ----------
def fake_bars(spec, start="2023.01.02 10:00:00", sym="EURUSD", gap_after=None):
    """spec: list of (o,h,l,c). 15-minute stamps; optional hour-long+ gap after bar index gap_after."""
    b = E.Bars.__new__(E.Bars); b.sym = sym
    t0 = datetime.strptime(start, E.FMT); stamps = []; cur = t0
    for i in range(len(spec)):
        stamps.append(cur); cur += timedelta(minutes=15)
        if gap_after is not None and i == gap_after: cur += timedelta(hours=60)
    b.dt = stamps; b.t = [d.strftime(E.FMT) for d in stamps]
    b.o, b.h, b.l, b.c = ([s[k] for s in spec] for k in range(4)); b.v = [100] * len(spec); b.n = len(spec)
    b.hour = [d.hour for d in stamps]; b.minute = [d.minute for d in stamps]; b.wd = [d.weekday() for d in stamps]
    b.date = [s[:10] for s in b.t]; b.idx = {s: i for i, s in enumerate(b.t)}
    b.pre_gap = [False] * b.n
    for i in range(b.n - 1):
        if (b.dt[i + 1] - b.dt[i]).total_seconds() > 3600: b.pre_gap[i] = True
    b.pre_gap[-1] = True
    return b

_orig = dict(E._cache)
def with_fake(b):
    E._cache["EURUSD"] = b
def restore():
    E._cache.clear(); E._cache.update(_orig)

P = 1.1000; F = (P, P, P, P)       # flat bar
SP = 0.7 * PIP; COM = 0.07
def run(spec, side, stop, tgt, hold, sig_i=1, scen="base", start="2023.01.02 10:00:00", gap_after=None):
    b = fake_bars(spec, start, gap_after=gap_after); with_fake(b)
    tr = simulate([("T", "EURUSD", b.t[sig_i], side, stop, tgt, hold)], scen)
    return tr[0], b

# T1: next-bar-open fill; time exit; costs. Signal bar closes at an extreme price that must NOT matter.
spec = [F, (P, P + 0.0100, P - 0.0100, P + 0.0090), F, F, F, F]
t, b = run(spec, "BUY", 50, 50, 3, sig_i=1)
check("T1 fill at next bar open (not signal bar) - BUY pays spread", t["entry_i"] == 2 and close(t["pips"], -0.7, 1e-6) and t["reason"] == "time" and t["exit_i"] == 4,
      f"entry_i={t['entry_i']} exit_i={t['exit_i']} pips={t['pips']:.4f}")
check("T1b net = pips*$0.10 - $0.07 commission", close(t["net"], -0.7 * 0.1 - COM, 1e-6), f"net={t['net']:.4f}")
# T2: modifying the signal bar's own prices does not change the trade
spec2 = [F, (P, P + 0.0500, P - 0.0500, P - 0.0400), F, F, F, F]
t2, _ = run(spec2, "BUY", 50, 50, 3, sig_i=1)
check("T2 signal-bar prices do not affect fill/exit", close(t2["pips"], t["pips"]) and t2["entry_i"] == 2)
# T3 BUY target (bid-based) exact level, no gap benefit
spec = [F, F, F, (P, P + 0.0013, P - 0.0001, P), F, F]
t, b = run(spec, "BUY", 20, 10, 5, sig_i=1)
check("T3 BUY target filled at target price (10 pips above ask entry)", t["reason"] == "target" and close(t["pips"], 10.0, 1e-6), f"{t['reason']} {t['pips']:.4f}")
# T4 BUY stop
spec = [F, F, F, (P, P + 0.0001, P - 0.0020, P - 0.0010), F, F]
t, b = run(spec, "BUY", 10, 30, 5, sig_i=1)
check("T4 BUY stop filled at stop price (-10 pips)", t["reason"] == "stop" and close(t["pips"], -10.0, 1e-6), f"{t['reason']} {t['pips']:.4f}")
# T5 same-bar stop and target -> stop first
spec = [F, F, F, (P, P + 0.0050, P - 0.0050, P), F, F]
t, b = run(spec, "BUY", 10, 10, 5, sig_i=1)
check("T5 same-bar stop+target resolves to STOP (conservative)", t["reason"] == "stop")
# T6 SELL stop uses ASK (bid high + spread). bid high 1.10095 would not hit 1.1010 stop on bid, but ask 1.10102 does.
spec = [F, F, F, (P, P + 0.00095, P - 0.0001, P), F, F]
t, b = run(spec, "SELL", 10, 30, 5, sig_i=1)
check("T6 SELL stop triggers on ask (bid high + spread)", t["reason"] == "stop" and close(t["pips"], -10.0, 1e-6), f"{t['reason']} {t['pips']:.4f}")
# T6b same but bid high only 1.10090 (ask 1.10097 < stop) -> no stop
spec = [F, F, F, (P, P + 0.0009, P - 0.0001, P), F, F]
t, b = run(spec, "SELL", 10, 30, 5, sig_i=1)
check("T6b SELL stop not triggered when ask high below stop", t["reason"] == "time")
# T7 SELL target uses ask low = bid low + spread: bid low 1.09895 -> ask 1.09902 > 1.0990 not hit; 1.0989 -> hit
spec = [F, F, F, (P, P + 0.0001, P - 0.00105, P), F, F]
t, _ = run(spec, "SELL", 30, 10, 5, sig_i=1)
check("T7 SELL target not hit when bid low-0.00105 (ask low 1.09902>1.0990)", t["reason"] == "time", t["reason"])
spec = [F, F, F, (P, P + 0.0001, P - 0.0011, P), F, F]
t, _ = run(spec, "SELL", 30, 10, 5, sig_i=1)
check("T7b SELL target hit when ask low reaches target; pips=+10", t["reason"] == "target" and close(t["pips"], 10.0, 1e-6), f"{t['reason']} {t['pips']:.4f}")
# T8 time exit bar index = entry + hold - 1
spec = [F] * 10
t, b = run(spec, "BUY", 50, 50, 4, sig_i=1)
check("T8 time exit at close of bar e+hold-1", t["exit_i"] == 2 + 4 - 1 and t["reason"] == "time")
# T9 gap flatten: gap after bar 3 -> position closes at bar 3 close
spec = [F] * 8
t, b = run(spec, "BUY", 50, 50, 6, sig_i=1, gap_after=3)
check("T9 position flattened at last bar before >60m gap", t["exit_i"] == 3 and t["reason"] == "gap_flat", f"exit_i={t['exit_i']} {t['reason']}")
# T10 entry-bar gap through a very tight stop -> filled at open (stop_gap)
spec = [F, F, F, F, F]
t, _ = run(spec, "BUY", 0.5, 10, 3, sig_i=1)
check("T10 entry bar already beyond stop -> stop_gap at open", t["reason"] == "stop_gap", f"{t['reason']} {t['pips']:.3f}")
# T11 KNOWN LIMITATION: later bar gaps below stop but engine fills AT stop level (optimistic)
spec = [F, F, F, (0.9950, 0.9955, 0.9945, 0.9950), F, F]
t, _ = run(spec, "BUY", 10, 30, 5, sig_i=1)
check("T11 [KNOWN LIMITATION] non-entry-bar open gap beyond stop fills at stop level, not at open", t["reason"] == "stop" and close(t["pips"], -10.0, 1e-6),
      "engine under-states gap losses; quantified in the gap-aware sensitivity section below")
# T12 spread doubled 23:00 broker hour
spec = [F, F, F, F, F]
b = fake_bars(spec, "2023.01.02 22:30:00"); with_fake(b)
tr = simulate([("T", "EURUSD", b.t[1], "BUY", 50, 50, 1)], "base")   # signal 22:45, fill 23:00 bar, exit same bar close (hold=1)
check("T12 23:00 hour spread doubled (1.4 pips) on entry", close(tr[0]["pips"], -1.4, 1e-6) or close(tr[0]["pips"], -1.4 - 0.0, 1e-6), f"pips={tr[0]['pips']:.4f}")
# T13 stress scenario: spread x1.5 (1.05) + 0.3 slip each side => BUY flat: -(1.05+0.3+0.3)=-1.65
t, _ = run([F] * 6, "BUY", 50, 50, 2, sig_i=1, scen="stress")
check("T13 stress cost = -1.65 pips on flat BUY", close(t["pips"], -1.65, 1e-6), f"{t['pips']:.4f}")
t, _ = run([F] * 6, "SELL", 50, 50, 2, sig_i=1, scen="stress")
check("T13b stress cost SELL flat = -(0.3 slip +0.3 slip +1.05 exit-ask spread)", close(t["pips"], -1.65, 1e-6), f"{t['pips']:.4f}")
# T14 SELL base flat: enters at bid, exits at ask => -0.7 pips
t, _ = run([F] * 6, "SELL", 50, 50, 2, sig_i=1)
check("T14 SELL flat pays one spread at exit (-0.7)", close(t["pips"], -0.7, 1e-6), f"{t['pips']:.4f}")
# T15 emitter: cooldown, pre-2023, last bar, pre-gap
b = fake_bars([F] * 30, "2023.01.02 10:00:00"); em = Emitter("T")
r1 = em.emit(b, 1, "BUY", 10, 10, 4); r2 = em.emit(b, 3, "BUY", 10, 10, 4); r3 = em.emit(b, 6, "BUY", 10, 10, 4)
check("T15 emitter cooldown blocks overlapping signals, allows after hold", r1 and not r2 and r3, f"{r1},{r2},{r3}")
b2 = fake_bars([F] * 10, "2022.12.30 00:00:00"); em = Emitter("T")
check("T15b emitter refuses pre-2023 (warm-up) signals", not em.emit(b2, 2, "BUY", 10, 10, 4))
check("T15c emitter refuses last-bar signal", not Emitter("T").emit(b, b.n - 1, "BUY", 10, 10, 4))
b3 = fake_bars([F] * 10, gap_after=4)
check("T15d emitter refuses signal on bar before a gap", not Emitter("T").emit(b3, 4, "BUY", 10, 10, 4))
check("T15e emitter rejects non-positive stop/target/hold", not Emitter("T").emit(b, 2, "BUY", 0, 10, 4) and not Emitter("T").emit(b, 2, "BUY", 10, -1, 4) and not Emitter("T").emit(b, 2, "BUY", 10, 10, 0))
# T16 accounting: end balance = 5000 + sum(net); floating included
spec = [F, F, F, (P, P + 0.0030, P - 0.0001, P + 0.0020), (P + 0.0020,) * 4, (P + 0.0020,) * 4]
b = fake_bars(spec, "2023.01.02 23:00:00"); with_fake(b)    # bars on Jan 2 23:00.. and Jan 3
tr = simulate([("T", "EURUSD", b.t[1], "BUY", 50, 60, 4)], "base")
eq, mdd, endbal = daily_equity(tr)
check("T16 end balance = 5000 + sum(net)", close(endbal, 5000 + sum(x["net"] for x in tr), 1e-9), f"end={endbal:.4f}")
restore(); E._DAYS = None

# ---------- real-data structural checks on the 30 selected signal files ----------
sig_rows = {}; issues = []
for sid in CANDS:
    p = os.path.join(OUT, "signals", f"{sid}.csv")
    sig_rows[sid] = [(r["strategy_id"], r["symbol"], r["signal_bar_open"], r["side"], float(r["stop_pips"]), float(r["target_pips"]), int(r["max_hold_bars"])) for r in csv.DictReader(open(p))]
tot_sig = tot_over = nonnext = 0; max_conc = 0; maxloss_ratio = []; bad_ts = 0
for sid, rows in sig_rows.items():
    tr = simulate(rows, "base")
    for s in SYMS:
        ts = sorted((x for x in tr if x["sym"] == s), key=lambda x: x["entry_i"])
        for a, c in zip(ts, ts[1:]):
            if c["entry_i"] <= a["exit_i"]: tot_over += 1
    for x in tr:
        b = load(x["sym"]); tot_sig += 1
        if x["sig_t"] not in b.idx: bad_ts += 1
        if (b.dt[x["entry_i"]] - b.dt[x["entry_i"] - 1]).total_seconds() != 900: nonnext += 1
        maxloss_ratio.append(-x["pips"] / x["stop"] if x["pips"] < 0 else 0)
    ev = []
    for x in tr: ev.append((x["entry_i"], x["sym"], 1));
    # concurrency across symbols by timestamp is bounded by 4 (one per symbol) given zero overlap per symbol
check("R1 no overlapping positions per symbol in any of the 30 selected signal files", tot_over == 0, f"overlaps={tot_over} over {tot_sig} trades")
check("R2 every signal timestamp exists in the data", bad_ts == 0, f"missing={bad_ts}")
check("R3 fill bar is exactly +15m after signal bar for every trade", nonnext == 0, f"non-consecutive fills={nonnext} of {tot_sig}")
big = sum(1 for r in maxloss_ratio if r > 1.5)
check("R4 [INFO] trades with loss >1.5x stop distance (spread/gap effects)", True, f"{big} of {tot_sig} ({100*big/tot_sig:.2f}%); max ratio {max(maxloss_ratio):.2f}")

# ---------- future-poison look-ahead test (stronger than truncation) ----------
CUT = "2024.03.01 00:00:00"
rng = random.Random(20261119)
clean = {}
for sid, c in CANDS.items():
    for vi, p in enumerate(c["variants"], 1):
        clean[(sid, vi)] = [r for r in c["fn"](p) if r[2] < CUT]
for s in SYMS:
    b = load(s); k = next(i for i, t in enumerate(b.t) if t >= CUT)
    for i in range(k, b.n):
        f = rng.uniform(0.85, 1.15)
        b.o[i] *= f; b.h[i] *= f; b.l[i] *= f; b.c[i] *= f; b.v[i] = rng.randint(1, 5000)
S1._atrp.__defaults__[0].clear()
mism = []
for (sid, vi), want in clean.items():
    got = [r for r in CANDS[sid]["fn"](CANDS[sid]["variants"][vi - 1]) if r[2] < CUT]
    if got != want: mism.append((sid, vi, len(want), len(got)))
check("L1 future-poison test: scrambling ALL prices/volume after 2024-03-01 leaves every earlier signal unchanged (30 ideas x 3 variants)", not mism,
      f"mismatches={mism[:5]} ({len(clean)} variant runs)")
restore(); E._DAYS = None
# NB: poisoned prices stay in module cache of load(); reload to leave process clean
E._cache.clear()

# ---------- write report ----------
n_pass = sum(1 for x in LOG if x[1] == "PASS")
md = ["# BACKTEST TEST RESULTS", "", f"Deterministic synthetic tests + structural checks. Generated by `outputs/code/backtest_tests.py` (seeded RNG 20261119). **{n_pass}/{len(LOG)} PASS; failures: {FAILS or 'none'}.**", "",
      "| Test | Result | Detail |", "|---|---|---|"]
for n, r, d in LOG: md.append(f"| {n} | {r} | {d} |")
md += ["", "## Interpretation", "",
       "- The engine fills at next-bar open, charges spread on the correct side (BUY pays ask on entry / exits at bid; SELL stop & target are tested on ask), applies commission, resolves same-bar ambiguity against the trader, flattens before data gaps and refuses signals in warm-up/last-bar/pre-gap positions.",
       "- **T11 is a real engine limitation (documented, not fixed in-place):** when a bar after the entry bar opens beyond the stop, the engine fills at the stop level instead of at the worse opening price. Original recorded results are left untouched; `audit_extra.py` re-runs every selected variant with gap-aware fills to bound the effect.",
       "- The future-poison test is stronger than the earlier truncation test: all prices/volumes after the cut are replaced by random garbage; any earlier-signal change would indicate look-ahead.",
       "- **Disclosure on first run:** 7 synthetic tests (T1, T1b, T6b, T7b, T13, T13b, T14) initially FAILED because my synthetic bars started at 00:00 broker, where the modelled spread is deliberately doubled; this was a test-setup error (start moved to 10:00; engine unchanged). T12 verifies the 23:00 doubling separately.",
       "- Not covered by tests: true intrabar path ordering (unknowable from OHLC), broker stop-level rules, swap, requotes, DST correctness, spread variation. Passing tests prove the code does what it says, not that the cost assumptions are the broker's.", ""]
open(os.path.join(OUT, "BACKTEST_TEST_RESULTS.md"), "w", encoding="utf-8").write("\n".join(md))
print("\n".join(f"{r} {n} {d}" for n, r, d in LOG))
print("FAILS", FAILS)
