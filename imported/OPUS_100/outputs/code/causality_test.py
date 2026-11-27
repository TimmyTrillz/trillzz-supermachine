"""Truncation (look-ahead) test: signals generated on data cut at CUT must equal full-data signals with signal time
< CUT minus a safety margin. Any difference => future information leaked. Also checks signal-file schema."""
import os, sys, csv, copy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E, strategies_batch1 as S1, strategies_batch2 as S2
class S: CANDS = {**S1.CANDS, **S2.CANDS}; _atrp = S1._atrp
from engine import SYMS, load, ROOT

CUT = "2024.03.01 00:00:00"; MARGIN_BARS_T = "2024.02.20 00:00:00"
full = {}
for sid, c in S.CANDS.items():
    full[sid] = [r for r in c["fn"](c["variants"][0])]
# truncate cached Bars
for s in SYMS:
    b = load(s); k = next(i for i, t in enumerate(b.t) if t >= CUT)
    for a in ("t", "o", "h", "l", "c", "v", "dt", "hour", "minute", "wd", "date", "pre_gap"):
        setattr(b, a, getattr(b, a)[:k])
    b.n = k; b.pre_gap[-1] = True; b.idx = {t: i for i, t in enumerate(b.t)}
S._atrp.__defaults__[0].clear()
lines = ["# Causality (truncation) test", f"Data truncated at {CUT}; compare signals with signal_bar_open < {MARGIN_BARS_T}.", ""]
ok_all = True
for sid, c in S.CANDS.items():
    cut_rows = c["fn"](c["variants"][0])
    a = [r for r in full[sid] if r[2] < MARGIN_BARS_T]; b_ = [r for r in cut_rows if r[2] < MARGIN_BARS_T]
    ok = a == b_; ok_all &= ok
    lines.append(f"- {sid}: full={len(a)} truncated={len(b_)} identical={ok}")
lines.append(""); lines.append(f"ALL PASS: {ok_all}")
# schema check on written files
for sid in S.CANDS:
    p = os.path.join(ROOT, "outputs", "signals", f"{sid}.csv"); rows = list(csv.DictReader(open(p)))
    bad = [r for r in rows if r["side"] not in ("BUY", "SELL") or float(r["stop_pips"]) <= 0 or float(r["target_pips"]) <= 0 or int(r["max_hold_bars"]) <= 0 or r["symbol"] not in SYMS or r["signal_bar_open"] < "2023.01.01" or r["signal_bar_open"] > "2024.12.31 23:45:00"]
    lines.append(f"- schema {sid}: rows={len(rows)} bad={len(bad)}")
open(os.path.join(ROOT, "outputs", "data_checks", "causality_test.md"), "w").write("\n".join(lines))
print("\n".join(lines))
