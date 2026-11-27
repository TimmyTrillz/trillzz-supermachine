"""EXPLORATORY ONLY: S011 frozen signals with alternative exit times (14:00 / 13:45 / 13:30 / 13:00 ET), engine v6.

Not a selection exercise. S011 remains RESEARCH ONLY with its frozen 14:00 ET rule; no alternative exit may be adopted.
Writes outputs/v6/S011_EXIT_SENSITIVITY_EXPLORATORY.csv and appends EXPLORATORY_NO_SELECTION rows to TRIAL_LEDGER.csv.
"""
import csv, math, os, sys, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from collections import defaultdict
from fxlab.data import ROOT
from fxlab.engine import BASE, STRESS
from fxlab import engine_v4 as E4, engine_v6 as E6
from fxlab.strategies.common import Context
from fxlab.strategies import s011_fomc_short_usd as S011
from s011_audit import load_frozen, tcdf

ctx = Context(); p = E4.PreparedV4(ctx.data); sigs = load_frozen(ctx)
rows, ledger = [], []
now = datetime.datetime.utcnow().isoformat(timespec="seconds")
for hh, mm in ((14, 0), (13, 45), (13, 30), (13, 0)):
    ea = {(g.symbol, g.i): S011._broker_from_ny(ctx.data[g.symbol].ts[g.i].date(), hh, mm) for g in sigs}
    for cost in (BASE, STRESS):
        res, _ = E6.run(p, sigs, cost, "S011", ea)
        m = E6.metrics(res)
        days = defaultdict(float)
        for r in res:
            if r.status == "CLOSED":
                days[ctx.data[r.symbol].ts[r.entry_i].date()] += r.realised_usd
        dv = [days[d] for d in sorted(days)]
        n = len(dv); mu = sum(dv) / n; sd = (sum((x - mu) ** 2 for x in dv) / (n - 1)) ** 0.5; t = mu / (sd / math.sqrt(n))
        y = lambda yr: sum(v for d, v in days.items() if d.year == yr)
        rows.append([f"{hh:02d}:{mm:02d} ET", cost.name, m["closed_trades"], f"{m['realised_usd']:.2f}", f"{y(2023):.2f}", f"{y(2024):.2f}",
                     f"{m['win_rate_pct']:.1f}", f"{m['profit_factor']:.3f}", n, sum(1 for v in dv if v > 0), f"{t:.3f}",
                     f"{2*(1-tcdf(abs(t), n-1)):.4f}", m["unresolved_event_quote"], m["open_at_data_end"],
                     "FROZEN RULE" if (hh, mm) == (14, 0) else "EXPLORATORY ONLY - NOT SELECTABLE"])
        ledger.append(["S011", f"EXPLORATORY_NO_SELECTION@v6:exit {hh:02d}:{mm:02d} ET", "frozen signals; alternative event deadline",
                       cost.name, m["closed_trades"], f"{y(2023):.2f}", f"{y(2024):.2f}", f"{m['realised_usd']:.2f}",
                       f"{m['profit_factor']:.3f}", f"{t:.2f}", "", "EXPLORATORY_NO_SELECTION",
                       "exit-time sensitivity; S011 stays RESEARCH ONLY at frozen 14:00 rule", "v6-audit", now])
os.makedirs(os.path.join(ROOT, "outputs", "v6"), exist_ok=True)
with open(os.path.join(ROOT, "outputs", "v6", "S011_EXIT_SENSITIVITY_EXPLORATORY.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["exit_time", "cost", "closed_trades", "realised_usd", "net_2023", "net_2024", "win_rate_pct", "profit_factor",
                "event_days", "positive_days", "day_level_t", "p_two_sided_unadjusted", "unresolved_event_quote", "open_at_end", "status"])
    w.writerows(rows)
with open(os.path.join(ROOT, "outputs", "TRIAL_LEDGER.csv"), "a", newline="") as f:
    csv.writer(f).writerows(ledger)
for r in rows: print(" | ".join(str(x) for x in r))
