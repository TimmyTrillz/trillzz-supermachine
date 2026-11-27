"""Gate M63 (gold PM-fix reversal) exactly as sealed in outputs/m63_gold_fix/M63_GOLD_FIX_PREREGISTRATION.md (refuses on
mismatch). Unconditional only: eligible-day count, RMS of the 17:15->22:45 server window move ($/oz), cost/RMS,
median 3xRMS(60d) stop and min-lot fit. The run-up direction is never combined with the window move.
Writes outputs/m63_gold_fix/m63_gold_fix_gate.json."""
import hashlib
import json
import math
import os
import sys
from statistics import NormalDist

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import multi_trend as mt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "outputs", "m63_gold_fix")
PRE, SEAL = os.path.join(OUT, "M63_GOLD_FIX_PREREGISTRATION.md"), os.path.join(OUT, "M63_GOLD_FIX_SEAL_SHA256.txt")
COST, COST_STRESS, RISK, N_TESTS, CEIL = 0.69, 0.94, 187.5, 36, 0.15


def check_seal():
    h = hashlib.sha256(open(PRE, "rb").read()).hexdigest()
    if h not in open(SEAL, encoding="utf-8").read():
        raise SystemExit("preregistration hash mismatch")
    return h


def days(bars):
    by = {}
    for t, o, h, l, c in bars:
        if t.year < 2015 or t.weekday() > 4:
            continue
        by.setdefault(t.date(), {})[(t.hour, t.minute)] = (o, c)
    out = []
    for d in sorted(by):
        b = by[d]
        if all(k in b for k in ((10, 0), (17, 0), (17, 15), (22, 45))):
            out.append((d, b[(17, 15)][0], b[(22, 45)][0]))   # entry open, exit open (window only)
    return out


def main():
    seal = check_seal()
    ds = days(mt.load_bars("XAUUSD"))
    moves = [x - e for _, e, x in ds]
    stops, usable = [], []
    for i in range(60, len(moves)):
        rms60 = math.sqrt(sum(m * m for m in moves[i - 60:i]) / 60)
        stops.append(3 * rms60)
        usable.append(moves[i])
    n = len(usable)
    rms = math.sqrt(sum(m * m for m in usable) / n)
    K = NormalDist().inv_cdf(1 - 0.05 / N_TESTS) + NormalDist().inv_cdf(0.8)
    mde = K / math.sqrt(n)
    s_req, s_req_stress = mde + COST / rms, mde + COST_STRESS / rms
    med_stop = sorted(stops)[len(stops) // 2]
    min_lot_risk = (med_stop + COST) * 1.0          # 0.01 lot = 1 oz
    lots_typ = math.floor(RISK / ((med_stop + COST) * 100) / 0.01 + 1e-9) * 0.01
    need_n = (K / (CEIL - COST / rms)) ** 2 if CEIL > COST / rms else None
    res = {"preregistration_sha256": seal, "eligible_days_total": len(ds), "first_day": str(ds[0][0]),
           "last_day": str(ds[-1][0]), "N_after_warmup": n, "rms_window_usd_per_oz": rms, "cost_usd_per_oz": COST,
           "cost_over_rms": COST / rms, "cost_over_rms_stress": COST_STRESS / rms, "K": K, "MDE_sharpe": mde,
           "S_req": s_req, "S_req_stress": s_req_stress, "median_stop_usd_per_oz": med_stop,
           "min_lot_planned_risk_usd": min_lot_risk, "typical_lots": round(lots_typ, 2),
           "days_needed_for_P1": need_n, "years_needed_for_P1": need_n / 250 if need_n else None,
           "P1_power": s_req <= CEIL, "P2_sample": n >= 300, "P3_min_lot": min_lot_risk <= RISK}
    res["PASS"] = res["P1_power"] and res["P2_sample"] and res["P3_min_lot"]
    json.dump(res, open(os.path.join(OUT, "m63_gold_fix_gate.json"), "w", encoding="utf-8"), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
