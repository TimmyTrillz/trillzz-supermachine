"""Gate M22-OIL-CAD exactly as sealed (prereg 0b6cedf8; refuses on mismatch).
Unconditional only: oil-only signal counts, direction-free RMS of weekly USDCAD P&L, costs, lag-1 autocorrelation of
weekly USDCAD returns, P($50 stop). No signal is combined with a future return; no mean return is written.
Writes outputs/m22_oil_cad/m22_oil_cad_gate.json."""
import csv
import hashlib
import json
import math
import os
import sys
from datetime import date, timedelta
from statistics import NormalDist

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from m30_long_gate import load_h10  # noqa: E402  (refuses rows after 2024)
from fx_factory import swap_charges  # noqa: E402

OUT = os.path.join(ROOT, "outputs", "m22_oil_cad")
PRE, SEAL = "M22_OIL_CAD_PREREGISTRATION.md", "M22_OIL_CAD_SEAL_SHA256.txt"
OIL = os.path.join(ROOT, "external_data", "raw", "fred_DCOILWTICO", "DCOILWTICO.csv")
OIL_SHA = "01371ed8577f00207b0f7c8464c377ad6247e92cffaf34aa1c834510ebb74c0e"
N_TESTS, CEIL, MIN_NEFF, STOP = 39, 0.15, 300, 50.0
END, TRAIN_END = date(2024, 12, 31), date(2009, 12, 31)
SPREAD, SLIP, COMM, SWAP_AVG_PTS = 1.5, 0.6, 0.14, (0.8 + 0.4) / 2


def check_seal():
    h = hashlib.sha256(open(os.path.join(OUT, PRE), "rb").read()).hexdigest()
    if h not in open(os.path.join(OUT, SEAL), encoding="utf-8").read():
        raise SystemExit("hash mismatch: preregistration changed after sealing")
    return h


def load_oil():
    b = open(OIL, "rb").read()
    if hashlib.sha256(b).hexdigest() != OIL_SHA:
        raise SystemExit("oil file hash mismatch")
    out = {}
    for r in csv.reader(b.decode("utf-8-sig").splitlines()):
        if not r or not r[0][:1].isdigit() or r[1] in (".", ""):
            continue
        d = date.fromisoformat(r[0])
        if d > END:
            raise SystemExit("oil row after 2024: refusing")
        out[d] = float(r[1])
    return out


def on_or_before(px, d, back):
    for k in range(back + 1):
        if (d - timedelta(days=k)) in px:
            return d - timedelta(days=k)
    return None


def on_or_after(px, d, fwd):
    for k in range(fwd + 1):
        if (d + timedelta(days=k)) in px:
            return d + timedelta(days=k)
    return None


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    seal = check_seal()
    oil, fx = load_oil(), load_h10("USDCAD")
    fxd = sorted(fx)
    K = NormalDist().inv_cdf(1 - 0.05 / N_TESTS) + 0.8416
    t = date(1986, 1, 14)
    while t.weekday() != 1:
        t += timedelta(days=1)
    weeks = []          # (t, signal_nonzero, entry, exit)
    while t + timedelta(days=8) <= END:
        a, b = on_or_before(oil, t, 6), on_or_before(oil, t - timedelta(days=7), 6)
        e0 = on_or_after(fx, t + timedelta(days=1), 4)
        e1 = on_or_after(fx, t + timedelta(days=8), 4)
        if a and b and e0 and e1 and e1 > e0 and e1 <= END:
            weeks.append((t, oil[a] != oil[b], e0, e1))
        t += timedelta(days=7)
    # unconditional, direction-free quantities over ALL weeks with fills
    pnl, cost, stop_hits, r = [], [], 0, []
    for _, _, e0, e1 in weeks:
        p0, p1 = fx[e0], fx[e1]
        pnl.append(1000 * (p1 - p0) / p1)
        r.append(math.log(p1 / p0))
        pv = 0.10 / p1
        cost.append((SPREAD + SLIP) * pv + COMM + swap_charges(e0, e1) * SWAP_AVG_PTS / 10 * pv)
        path = [1000 * (fx[d] - p0) / fx[d] for d in fxd if e0 < d <= e1]
        stop_hits += (min(path) <= -STOP) + (max(path) >= STOP)
    rms = math.sqrt(sum(v * v for v in pnl) / len(pnl))
    rms_pct = math.sqrt(sum(v * v for v in r) / len(r))
    mc = sum(cost) / len(cost)
    mr = sum(r) / len(r)
    rho1 = sum((r[i] - mr) * (r[i - 1] - mr) for i in range(1, len(r))) / sum((v - mr) ** 2 for v in r)
    n = sum(1 for w in weeks if w[1])
    n_tr = sum(1 for w in weeks if w[1] and w[2] <= TRAIN_END)
    neff = n * (1 - abs(rho1)) / (1 + abs(rho1))
    mde = K / math.sqrt(neff)
    s_req = mde + mc / rms
    p_stop = stop_hits / (2 * len(weeks))
    p1, p2, p3 = s_req <= CEIL, neff >= MIN_NEFF, p_stop <= 0.25
    res = {"seal": seal, "oil_sha": OIL_SHA, "K": round(K, 4), "n_tests": N_TESTS,
           "weeks_with_fills": len(weeks), "n_signal_weeks": n, "n_train": n_tr, "n_valid": n - n_tr,
           "zero_signal_weeks": len(weeks) - n, "rho1_weekly_usdcad": round(rho1, 4), "N_eff": round(neff, 1),
           "rms_usd": round(rms, 3), "rms_pct": round(100 * rms_pct, 3), "cost_usd": round(mc, 3),
           "cost_over_rms": round(mc / rms, 4), "MDE": round(mde, 4), "S_req": round(s_req, 4),
           "p_stop_50": round(p_stop, 4), "P1": p1, "P2": p2, "P3": p3,
           "verdict": "PASS" if (p1 and p2 and p3) else "FAIL"}
    res["dollars_per_week_25k"] = {f"notional_x{m}": round(mde * rms_pct * 25000 * m, 2) for m in (1, 3, 5)}
    res["mde_pct_per_trade"] = round(100 * mde * rms_pct, 4)
    json.dump(res, open(os.path.join(OUT, "m22_oil_cad_gate.json"), "w", encoding="utf-8"), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
