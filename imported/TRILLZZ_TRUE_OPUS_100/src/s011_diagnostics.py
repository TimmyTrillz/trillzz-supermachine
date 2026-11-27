"""POST-HOC exploratory diagnostics for S011 (run AFTER the pre-registered decision; cannot change it).

1. Per-event table and day-level t-stat (the 4 pairs on one day are not independent observations).
2. Leave-one-event-out net P&L.
3. Placebo: the identical rule on every NON-FOMC Tue/Wed/Thu in 2023-24 (same 01:00 entry, same exit clock).
4. Pre-FOMC-week placebo: the same weekday one week before each FOMC day.
All placebo configurations are appended to TRIAL_LEDGER.csv as EXPLORATORY_POST_HOC rows.
"""
import csv
import json
import math
import os
import sys
from collections import defaultdict
from datetime import datetime, timedelta, date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fxlab.data import ROOT
from fxlab.engine import BASE, ZERO
from fxlab import engine_v2 as E
from fxlab.strategies.common import Context, allowed, mk
from fxlab.strategies import s011_fomc_short_usd as S

OUT = os.path.join(ROOT, "outputs", "v2")


def tt(x):
    n = len(x)
    if n < 2:
        return None
    m = sum(x) / n
    sd = (sum((v - m) ** 2 for v in x) / (n - 1)) ** 0.5
    return m / (sd / math.sqrt(n)) if sd > 0 else None


def run_days(ctx, prep, days, cost):
    sigs = []
    for s in ctx.data:
        for d in days:
            i = ctx.idx[s].get(datetime(d.year, d.month, d.day, 0, 45))
            if i is None or not allowed(ctx, s, i):
                continue
            hold = int((S._broker_from_ny(d, 14, 0) - datetime(d.year, d.month, d.day, 1, 0)).total_seconds() // 900)
            atr = ctx.atrd[s][i]
            sigs.append(mk(s, i, "BUY", 1.0 * atr, 2.0 * atr, hold))
    return E.simulate_fixed(prep, sigs, cost, "S011diag")


def by_day(prep, tr):
    g = defaultdict(list)
    for t in tr:
        g[prep.data[t.symbol].ts[t.entry_i].date()].append(t)
    return g


def main():
    ctx = Context(); prep = E.Prepared(ctx.data)
    L = ["# S011 post-hoc diagnostics (EXPLORATORY: run after the pre-registered decision; cannot change it)", "",
         f"Generated {datetime.utcnow().isoformat(timespec='seconds')}Z by `src/s011_diagnostics.py`, engine {E.ENGINE_VERSION}.", ""]
    base = run_days(ctx, prep, S.FOMC_DAYS, BASE)
    zero = run_days(ctx, prep, S.FOMC_DAYS, ZERO)
    gb, gz = by_day(prep, base), by_day(prep, zero)
    L += ["## 1. Per-event results (BASE, 0.01 lot each pair)", "",
          "| FOMC day | AUD $ | EUR $ | GBP $ | NZD $ | Day total $ | Day mean gross pips | Exits |", "|---|---|---|---|---|---|---|---|"]
    day_usd, day_gross = [], []
    for d in sorted(gb):
        row = {t.symbol: t for t in gb[d]}
        tot = sum(t.pnl_usd for t in gb[d]); mg = sum(t.gross_pips for t in gz[d]) / len(gz[d])
        day_usd.append(tot); day_gross.append(mg)
        L.append(f"| {d} | " + " | ".join(f"{row[s].pnl_usd:.2f}" if s in row else "-" for s in
                                           ("AUDUSD", "EURUSD", "GBPUSD", "NZDUSD")) +
                 f" | {tot:.2f} | {mg:.1f} | {','.join(sorted(set(t.reason for t in gb[d])))} |")
    pos = sum(1 for v in day_usd if v > 0)
    L += ["", f"- Events: {len(day_usd)}; positive days: {pos}/{len(day_usd)}; day-level mean ${sum(day_usd)/len(day_usd):.2f}; "
          f"**day-level t-stat {tt(day_usd):.2f}** (n = {len(day_usd)} independent days, vs the trade-level t that treats "
          "64 correlated trades as independent)",
          f"- 2023: {sum(v for d, v in zip(sorted(gb), day_usd) if d.year == 2023):.2f} $ ; 2024: "
          f"{sum(v for d, v in zip(sorted(gb), day_usd) if d.year == 2024):.2f} $", ""]
    L += ["## 2. Leave-one-event-out (BASE net $, all 2023-24)", ""]
    tot = sum(day_usd)
    loo = [(d, tot - v) for d, v in zip(sorted(gb), day_usd)]
    L.append("Minimum after dropping any single event: " + f"${min(x for _, x in loo):.2f} (dropping {min(loo, key=lambda z: z[1])[0]}); "
             f"after dropping the best TWO events: ${tot - sum(sorted(day_usd)[-2:]):.2f}; best THREE: "
             f"${tot - sum(sorted(day_usd)[-3:]):.2f}")
    # Placebos
    fomc = set(S.FOMC_DAYS)
    allwk = [date(2023, 1, 3) + timedelta(days=k) for k in range(730)]
    plac = [d for d in allwk if d.weekday() in (1, 2, 3) and d not in fomc and d.year in (2023, 2024)
            and (d.month, d.day) not in ((12, 25), (12, 26), (1, 1))]
    wk_before = [d - timedelta(days=7) for d in S.FOMC_DAYS]
    ledger = []
    L += ["", "## 3. Placebo tests (same rule, non-FOMC days)", "",
          "| Sample | Days | Trades | BASE net $ | BASE $/day | Day-level t | Positive days % | ZERO mean gross pips |", "|---|---|---|---|---|---|---|---|"]
    for name, days in (("FOMC days (actual)", S.FOMC_DAYS), ("All non-FOMC Tue/Wed/Thu", plac),
                       ("Same weekday 1 week before FOMC", wk_before)):
        b = run_days(ctx, prep, days, BASE); z = run_days(ctx, prep, days, ZERO)
        g = by_day(prep, b); dv = [sum(t.pnl_usd for t in v) for v in g.values()]
        L.append(f"| {name} | {len(g)} | {len(b)} | {sum(t.pnl_usd for t in b):.2f} | {sum(dv)/len(dv):.3f} | "
                 f"{tt(dv):.2f} | {100*sum(1 for v in dv if v>0)/len(dv):.0f} | {sum(t.gross_pips for t in z)/len(z):.2f} |")
        if name != "FOMC days (actual)":
            ledger.append(["S011", f"EXPLORATORY_POST_HOC@v2:{name}", "same rule as PRIMARY", "BASE", len(b),
                           f"{sum(t.pnl_usd for t in b if prep.data[t.symbol].ts[t.entry_i].year==2023):.2f}",
                           f"{sum(t.pnl_usd for t in b if prep.data[t.symbol].ts[t.entry_i].year==2024):.2f}",
                           f"{sum(t.pnl_usd for t in b):.2f}", "", f"{tt(dv) or 0:.2f}", "", "EXPLORATORY_POST_HOC",
                           "placebo; cannot alter pre-registered decision", 2, datetime.utcnow().isoformat(timespec="seconds")])
    # Rank of the actual FOMC set among random 16-day draws from placebo days (BASE $/day)
    import random
    rng = random.Random(16)
    pb = by_day(prep, run_days(ctx, prep, plac, BASE))
    pdays = [sum(t.pnl_usd for t in v) for v in pb.values()]
    draws = sorted(sum(rng.sample(pdays, 16)) for _ in range(5000))
    pct = 100 * sum(1 for x in draws if x < tot) / len(draws)
    L += ["", f"- Permutation: the actual 16-event total (${tot:.2f}) ranks at the **{pct:.1f}th percentile** of 5,000 "
          f"random 16-day draws from non-FOMC Tue-Thu days (p99 ${draws[int(.99*len(draws))]:.2f}, "
          f"max ${draws[-1]:.2f}). One-sided p ~ {max(1, sum(1 for x in draws if x >= tot))/len(draws):.4f}.", ""]
    L += ["## Caveats", "",
          "- 16 events. A handful of dovish or USD-negative days can dominate; see the leave-out rows.",
          "- The 2023-24 FOMC dates are a known, fixed set; the test is only as good as the assumption that "
          "nothing else systematically happened on those days (e.g. pre-FOMC positioning is part of the mechanism).",
          "- These diagnostics were designed after seeing the pre-registered result. They are robustness checks, not "
          "new evidence of profitability, and nothing here is a holdout test.", ""]
    with open(os.path.join(OUT, "S011_DIAGNOSTICS.md"), "w") as f:
        f.write("\n".join(L))
    with open(os.path.join(ROOT, "outputs", "TRIAL_LEDGER.csv"), "a", newline="") as f:
        csv.writer(f).writerows(ledger)
    print("\n".join(L))


if __name__ == "__main__":
    main()
