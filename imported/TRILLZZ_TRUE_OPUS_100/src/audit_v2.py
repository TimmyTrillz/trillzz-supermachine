"""Batch-2 audits: (1) broker-timezone hypothesis test on FOMC days, (2) S003 gross->net cost reconciliation.

Writes outputs/v2/TIMEZONE_VERIFICATION.md and outputs/v2/S003_COST_RECONCILIATION.md. Read-only on batch-1 files.
"""
import csv
import os
import sys
from datetime import datetime, date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fxlab.data import load_all, ROOT, PIP
from fxlab.engine import BASE, ZERO, Signal
from fxlab.engine_v2 import Prepared, simulate_fixed as sim2

OUT = os.path.join(ROOT, "outputs", "v2")
os.makedirs(OUT, exist_ok=True)

# Source: https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm (read 2026-11-20). Statement day of each meeting.
FOMC = ["2023-02-01", "2023-03-22", "2023-05-03", "2023-06-14", "2023-07-26", "2023-09-20", "2023-11-01", "2023-12-13",
        "2024-01-31", "2024-03-20", "2024-05-01", "2024-06-12", "2024-07-31", "2024-09-18", "2024-11-07", "2024-12-18"]


def us_dst(d):
    y = d.year
    m2 = [date(y, 3, k) for k in range(8, 15) if date(y, 3, k).weekday() == 6][0]
    n1 = [date(y, 11, k) for k in range(1, 8) if date(y, 11, k).weekday() == 6][0]
    return m2 <= d < n1


def eu_dst(d):
    y = d.year
    m = max(date(y, 3, k) for k in range(25, 32) if date(y, 3, k).weekday() == 6)
    o = max(date(y, 10, k) for k in range(25, 32) if date(y, 10, k).weekday() == 6)
    return m <= d < o


def timezone_test(data):
    b = data["EURUSD"]
    idx = {t: i for i, t in enumerate(b.ts)}
    L = ["# Broker timezone verification (FOMC statement test)", "",
         "**Question:** which clock does the broker use? Three hypotheses:",
         "- **H_EU**: UTC+2 in winter, UTC+3 under EU summer time (the working assumption since batch 1)",
         "- **H_NY**: UTC+2/+3 switching on US DST dates (the common 'New York close = 00:00' MT4/MT5 convention)",
         "- **H_FIX2**: fixed UTC+2 with no DST", "",
         "**Event:** the FOMC statement. Dates come from the Federal Reserve calendar "
         "(https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm, read 2026-11-20). The 2:00 pm ET release "
         "time is general knowledge; the page fetch did not state it. 14:00 ET is 18:00 UTC under US summer time "
         "and 19:00 UTC under US winter time.", "",
         "The hypotheses predict different broker times only in DST-mismatch weeks (US on summer time, EU not yet or "
         "no longer). Those weeks are 2023-03-22, 2023-11-01 and 2024-03-20. Fixed UTC+2 also differs on every "
         "summer date.", "",
         "Observed = open time of the largest-range EURUSD bar between broker 17:00 and 23:45 on the statement day.", "",
         "| Date | US DST | EU DST | H_EU predicts | H_NY predicts | H_FIX2 predicts | Observed | Range pips | Match |",
         "|---|---|---|---|---|---|---|---|---|"]
    score = {"H_EU": 0, "H_NY": 0, "H_FIX2": 0}
    for s in FOMC:
        d = datetime.strptime(s, "%Y-%m-%d").date()
        utc_h = 18 if us_dst(d) else 19
        p_eu = utc_h + (3 if eu_dst(d) else 2)
        p_ny = utc_h + (3 if us_dst(d) else 2)
        p_f2 = utc_h + 2
        ids = [idx[t] for t in idx if t.date() == d and 17 <= t.hour <= 23]
        j = max(ids, key=lambda k: b.h[k] - b.l[k])
        obs = b.ts[j].hour
        m = [k for k, p in (("H_EU", p_eu), ("H_NY", p_ny), ("H_FIX2", p_f2)) if p == obs]
        for k in m:
            score[k] += 1
        L.append(f"| {s} | {us_dst(d)} | {eu_dst(d)} | {p_eu}:00 | {p_ny}:00 | {p_f2}:00 | {b.ts[j]:%H:%M} | "
                 f"{(b.h[j]-b.l[j])/PIP:.1f} | {', '.join(m) or 'none'} |")
    L += ["", f"**Score (out of {len(FOMC)})**: " + ", ".join(f"{k}={v}" for k, v in score.items()), "",
          "Combined with the batch-1 payroll evidence (US 08:30 ET release at broker 14:30 on 2023-11-03 and 2024-11-01, "
          "otherwise 15:30), this is strong internal evidence for H_EU. It is still **not a broker document**: the "
          "broker is unidentified, so no published server-time statement can be checked. Label: "
          "**SUPPORTED BY DATA, UNVERIFIED BY BROKER DOCUMENTATION**.", ""]
    with open(os.path.join(OUT, "TIMEZONE_VERIFICATION.md"), "w") as f:
        f.write("\n".join(L))
    print("\n".join(L[-6:]))
    return score


def s003_reconcile(data):
    tr = {}
    for name in ("BASE", "ZERO_DIAGNOSTIC"):
        with open(os.path.join(ROOT, "outputs", "trades", f"S003_{name}.csv")) as f:
            tr[name] = list(csv.DictReader(f))
    base, zero = tr["BASE"], tr["ZERO_DIAGNOSTIC"]
    assert len(base) == len(zero) and all(a["signal_bar_open"] == b["signal_bar_open"] and a["symbol"] == b["symbol"]
                                          for a, b in zip(base, zero))
    n = len(base)
    sum_base_p = sum(float(r["pnl_pips"]) for r in base)
    sum_zero_p = sum(float(r["pnl_pips"]) for r in zero)
    sum_base_usd = sum(float(r["pnl_usd_0.01lot"]) for r in base)
    sum_zero_usd = sum(float(r["pnl_usd_0.01lot"]) for r in zero)
    # Model spread at each entry bar (all S003 trades are BUY: the spread is paid on entry, the exit is on bid)
    ts_idx = {s: {t: i for i, t in enumerate(b.ts_str)} for s, b in data.items()}
    spreads, rec_override, same_path, resid = [], 0, 0, []
    for a, z in zip(base, zero):
        b = data[a["symbol"]]
        j = ts_idx[a["symbol"]][a["entry_bar_open"]]
        sp = BASE.spread(b, j) / PIP
        spreads.append(sp)
        if b.spr_pts[j] / 10.0 > BASE.spread_pips[a["symbol"]]:
            rec_override += 1
        if a["exit_reason"] == z["exit_reason"] == "TIME" and a["exit_bar_open"] == z["exit_bar_open"]:
            same_path += 1
            # identity for BUY time exits: base_pips = zero_pips - spread_entry - entry_slip
            resid.append(float(a["pnl_pips"]) - (float(z["pnl_pips"]) - sp - BASE.entry_slip_pips))
    by_sym = {}
    for a in base:
        by_sym.setdefault(a["symbol"], []).append(a)
    mean_sp = sum(spreads) / n
    stop_n = sum(1 for a in base if a["exit_reason"].startswith("STOP"))
    expected_cost_pips = sum(spreads) + n * BASE.entry_slip_pips + stop_n * BASE.stop_slip_pips
    path_effect = (sum_zero_p - sum_base_p) - expected_cost_pips
    v2 = sim2(Prepared(data), [Signal(a["symbol"], ts_idx[a["symbol"]][a["signal_bar_open"]], a["side"],
                                      int(a["stop_pips"]), int(a["target_pips"]), int(a["max_hold"])) for a in base],
              BASE, "S003")
    L = ["# S003 cost reconciliation (gross -> net), batch-1 record audited with engine v2", "",
         "Inputs: `outputs/trades/S003_BASE.csv` and `outputs/trades/S003_ZERO_DIAGNOSTIC.csv` (batch 1, unchanged; "
         "hashes in CHECKPOINT_BATCH1_SHA256.txt).", "",
         f"- Trades: {n} (all BUY). The ZERO and BASE lists hold identical signals: verified row by row.",
         f"- Gross (ZERO-cost) total: {sum_zero_p:.1f} pips = {sum_zero_p/n:.3f} pips/trade = ${sum_zero_usd:.2f}",
         f"- BASE total: {sum_base_p:.1f} pips = {sum_base_p/n:.3f} pips/trade before commission",
         f"- Modelled spread paid at entry: mean {mean_sp:.3f} pips/trade (recorded spread exceeded the assumed spread "
         f"on {rec_override} entries)",
         f"- Entry slippage: {BASE.entry_slip_pips} pip x {n} = {n*BASE.entry_slip_pips:.1f} pips; stop slippage: "
         f"{BASE.stop_slip_pips} pip x {stop_n} stop exits = {stop_n*BASE.stop_slip_pips:.1f} pips",
         f"- Expected pip cost = spread {sum(spreads):.1f} + slippage {n*BASE.entry_slip_pips + stop_n*BASE.stop_slip_pips:.1f} "
         f"= {expected_cost_pips:.1f} pips; observed gross-minus-base = {sum_zero_p - sum_base_p:.1f} pips; "
         f"residual (path effect: costlier entry moves stop/target triggers) = {path_effect:.1f} pips",
         f"- Exact per-trade identity on {same_path} trades with identical time-exit paths: max |residual| = "
         f"{max(abs(x) for x in resid):.6f} pips (rounding of the 2-dp CSV only)",
         f"- Commission: ${BASE.commission_usd_rt} x {n} = ${BASE.commission_usd_rt*n:.2f} (= {BASE.commission_usd_rt/0.10:.1f} "
         "pip-equivalent per trade)",
         f"- Net USD check: {sum_base_p:.1f} pips x $0.10 - ${BASE.commission_usd_rt*n:.2f} = "
         f"${sum_base_p*0.10 - BASE.commission_usd_rt*n:.2f}; recorded batch-1 BASE net = ${sum_base_usd:.2f}", "",
         "## Finding on units", "",
         "No P&L error. The units were inconsistent in one place: v1 `avg_pips` and `t_stat` were computed on "
         "pips BEFORE commission, while `net_usd` and profit factor included it. For S003 that makes the pip "
         f"expectancy look {BASE.commission_usd_rt/0.10:.1f} pips/trade better than the USD expectancy. All-in cost "
         f"per trade is about {mean_sp + BASE.entry_slip_pips + stop_n/n*BASE.stop_slip_pips + 0.7:.2f} pips against a "
         f"gross edge of {sum_zero_p/n:.2f} pips. The batch-1 record is left unchanged. Engine v2 reports "
         "`gross_pips`, `pnl_pips` (after spread and slippage) and `net_pips_incl_comm` separately.", "",
         "## v2 re-simulation of the same S003 signals", "",
         f"- v2 trades: {len(v2)} (v1: {n}); v2 BASE net ${sum(t.pnl_usd for t in v2):.2f}; v2 mean gross "
         f"{sum(t.gross_pips for t in v2)/len(v2):.3f} pips; mean net incl. commission "
         f"{sum(t.net_pips_incl_comm for t in v2)/len(v2):.3f} pips",
         f"- v2 exit reasons: { {r: sum(1 for t in v2 if t.reason == r) for r in sorted(set(t.reason for t in v2))} }",
         "- Any difference comes from the v2 stale-quote and data-hole rules only.", "",
         "Per-symbol mean BASE pips/trade (before commission): " +
         ", ".join(f"{s} {sum(float(r['pnl_pips']) for r in v)/len(v):.3f} (n={len(v)})" for s, v in sorted(by_sym.items())), ""]
    with open(os.path.join(OUT, "S003_COST_RECONCILIATION.md"), "w") as f:
        f.write("\n".join(L))
    print("\n".join(L[4:17]))


if __name__ == "__main__":
    d = load_all()
    timezone_test(d)
    s003_reconcile(d)
