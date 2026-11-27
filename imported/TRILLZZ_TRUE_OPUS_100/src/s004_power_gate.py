"""S004 month-end equity-hedging power gate, exactly as frozen in outputs/s004/S004_POWER_GATE_PREREGISTRATION.md.
Refuses to run unless the preregistration hash matches the seal. Computes only counts, coverage, spreads and the RMS of
fix-hour FX returns; never combines an equity signal with an FX return. Writes outputs/s004/s004_power_gate.json and
outputs/s004/FIX_HOUR_SPREADS.csv.
"""
import csv
import glob
import hashlib
import json
import math
import os
import sys
from datetime import date, datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fxlab.data import ROOT, load_all, PIP

S4 = os.path.join(ROOT, "outputs", "s004")
PREREG = os.path.join(S4, "S004_POWER_GATE_PREREGISTRATION.md")
SEAL = os.path.join(S4, "S004_GATE_SEAL_SHA256.txt")
HOL = os.path.join(ROOT, "external_data", "raw", "calendar", "govuk_bank_holidays.json")
SYM = ("AUDUSD", "EURUSD", "GBPUSD", "NZDUSD")
SLIP_SIDE, COMM_BASE, COMM_SENS = 0.3, 1.4, 0.7
T_CRIT, Z_POW = 2.5, 0.84
EFFECT_10PCT = 0.0014                      # paper: 10% relative equity outperformance -> 14 bps depreciation
# Q3: daily, free, licence-compatible equity closes per block (from S004_EQUITY_DATA_PROVENANCE.md)
EQUITY_DAILY = {"USD": True, "EUR": False, "GBP": False, "AUD": False, "NZD": False}


def check_seal():
    h = hashlib.sha256(open(PREREG, "rb").read()).hexdigest()
    if h not in open(SEAL).read():
        raise SystemExit(f"preregistration hash {h} does not match seal; refusing to run")
    return h


def uk_holidays():
    d = json.load(open(HOL, encoding="utf-8"))
    return {e["date"] for e in d["england-and-wales"]["events"] if e["date"] <= "2024-12-31"}


def event_days(y0=2023, y1=2024, hol=None):
    hol = uk_holidays() if hol is None else hol
    out = []
    for y in range(y0, y1 + 1):
        for m in range(1, 13):
            d = (date(y + (m == 12), m % 12 + 1, 1) - timedelta(days=1))
            while d.weekday() >= 5 or d.isoformat() in hol:
                d -= timedelta(days=1)
            out.append(d)
    return out


def mde(rms, n):
    return (T_CRIT + Z_POW) * rms / math.sqrt(n)


def months_needed(rms, cost, ceiling):
    room = ceiling - cost
    return None if room <= 0 else math.ceil(((T_CRIT + Z_POW) * rms / room) ** 2)


def q(v, p):
    v = sorted(v); k = (len(v) - 1) * p; f = int(k); c = min(f + 1, len(v) - 1)
    return v[f] + (v[c] - v[f]) * (k - f)


def main():
    seal = check_seal()
    days = event_days(); d = load_all()
    res = {"preregistration_sha256": seal, "computed_utc": datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
           "event_days": [x.isoformat() for x in days], "independent_month_ends": len(days)}
    # ---- Q2 coverage + RMS of fix-hour returns (unconditional magnitudes only)
    cover, rms, price = {}, {}, {}
    for s in SYM:
        b = d[s]; idx = {t: i for i, t in enumerate(b.ts)}; r = []; ok = 0
        for x in days:
            e = idx.get(datetime(x.year, x.month, x.day, 17, 0)); z = idx.get(datetime(x.year, x.month, x.day, 17, 45))
            if e is not None and z is not None:
                ok += 1; r.append((b.c[z] - b.o[e]) / PIP)
        cover[s] = ok / len(days)
        rms[s] = math.sqrt(sum(v * v for v in r) / len(r))
        dev = [c for t, c in zip(b.ts, b.c) if t.year in (2023, 2024)]
        price[s] = sum(dev) / len(dev)
    # ---- fix-hour spreads on event days inside sampled HistData files (v12 convention)
    spreads = {s: {"entry_open": [], "exit_close": []} for s in SYM}
    for p in glob.glob(os.path.join(ROOT, "outputs", "v12", "ticks_v12", "BIDASK_M15_SAMPLE", "*_BIDASK_M15_broker.csv")):
        pair = os.path.basename(p).split("_")[0]
        rows = {r["broker_time"]: r for r in csv.DictReader(open(p))}
        for x in days:
            a = rows.get(f"{x:%Y.%m.%d} 17:00:00"); z = rows.get(f"{x:%Y.%m.%d} 17:45:00")
            if a and z:
                spreads[pair]["entry_open"].append((float(a["ask_o"]) - float(a["bid_o"])) / PIP)
                spreads[pair]["exit_close"].append((float(z["ask_c"]) - float(z["bid_c"])) / PIP)
    per = {}
    for s in SYM:
        sp = spreads[s]; n_sp = len(sp["entry_open"])
        half = 0.5 * (q(sp["entry_open"], .5) + q(sp["exit_close"], .5)) if n_sp else None
        cost = None if half is None else half + 2 * SLIP_SIDE + COMM_BASE
        ceiling = EFFECT_10PCT * price[s] / PIP
        m24 = mde(rms[s], len(days)); m96 = mde(rms[s], 4 * len(days))
        per[s] = {"coverage_fix_hour": cover[s], "rms_fix_hour_return_pips": rms[s], "avg_price_2023_24": price[s],
                  "histdata_event_days_with_spreads": n_sp,
                  "spread_entry_median": q(sp["entry_open"], .5) if n_sp else None, "spread_exit_median": q(sp["exit_close"], .5) if n_sp else None,
                  "round_trip_cost_BASE_pips": cost,
                  "round_trip_cost_SENS_$0.07_zero_slip_pips": None if half is None else half + COMM_SENS,
                  "ceiling_10pct_equity_move_pips": ceiling,
                  "Q4a_cost_below_ceiling": cost is not None and cost < ceiling,
                  "Q4a_cost_below_ceiling_even_SENS": half is not None and half + COMM_SENS < ceiling,
                  "MDE_net_24_months_pips": m24, "MDE_net_96_if_pairs_independent_pips (not used)": m96,
                  "Q4b_pass_24_months": cost is not None and m24 + cost <= ceiling,
                  "independent_months_needed": months_needed(rms[s], cost, ceiling) if cost is not None else None}
    res["per_pair"] = per
    res["Q1_pass"] = len(days) >= 60
    res["Q2_pass"] = all(cover[s] >= 0.95 for s in SYM) and all(per[s]["histdata_event_days_with_spreads"] > 0 for s in SYM)
    res["Q3_equity_daily_blocks"] = EQUITY_DAILY
    res["Q3_pass"] = all(EQUITY_DAILY.values())
    res["Q4a_pass"] = sum(per[s]["Q4a_cost_below_ceiling"] for s in SYM) >= 2
    res["Q4b_pass"] = sum(per[s]["Q4b_pass_24_months"] for s in SYM) >= 2
    res["GATE_PASS"] = bool(res["Q1_pass"] and res["Q2_pass"] and res["Q3_pass"] and res["Q4a_pass"] and res["Q4b_pass"])
    res["failed_conditions"] = [k for k in ("Q1", "Q2", "Q3", "Q4a", "Q4b") if not res[f"{k}_pass"]]
    res["pre_2023_intraday_fx_would_help"] = res["Q4a_pass"]
    with open(os.path.join(S4, "FIX_HOUR_SPREADS.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["pair", "event_days_sampled", "entry_bar_open_spread_median", "entry_p90", "exit_bar_close_spread_median", "exit_p90", "source"])
        for s in SYM:
            sp = spreads[s]
            if sp["entry_open"]:
                w.writerow([s, len(sp["entry_open"]), f"{q(sp['entry_open'], .5):.2f}", f"{q(sp['entry_open'], .9):.2f}",
                            f"{q(sp['exit_close'], .5):.2f}", f"{q(sp['exit_close'], .9):.2f}", "HistData (third-party; NOT FundedNext), HISTDATA_V12 convention"])
    json.dump(res, open(os.path.join(S4, "s004_power_gate.json"), "w"), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
