"""Replay check for the CVM demo forward test (OPUS_100). Reads the EA logs copied into outputs/forward/CVM/logs/ and checks:
 1) every monthly selection equals the Python port of the sealed rule on the EA's own logged inputs;
 2) every entry decision equals risk_policy.check_entry_v5 on the EA's logged account state;
 3) every stop loss sent equals requested price -/+ stop_pips within 0.1 pip;
 4) costs: spread at fill, slippage and commission vs the model (reported).
Usage: python -I cvm_live_replay.py [--selftest]"""
import os, sys, csv, math, json
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); sys.path.insert(0, HERE)
import risk_policy as RP
CUR = ["AUD", "NZD", "GBP", "JPY", "CHF", "CAD", "EUR"]; PAIR = ["AUDUSD", "NZDUSD", "GBPUSD", "USDJPY", "USDCHF", "USDCAD", "EURUSD"]
MISS = -999.0

def scaled_ranks(vals, has):
    idx = [i for i in range(7) if has[i]]; n = len(idx); out = {}
    if n < 2: return out
    idx.sort(key=lambda i: vals[i])          # stable ascending (same as the MQL insertion sort)
    i = 0
    while i < n:
        j = i
        while j + 1 < n and vals[idx[j + 1]] == vals[idx[i]]: j += 1
        avg = (i + j) / 2.0 + 1
        for t in range(i, j + 1): out[idx[t]] = (avg - (n + 1) / 2.0) / ((n - 1) / 2.0)
        i = j + 1
    return out

def select_from_inputs(x, npos=3):
    """x: dict S,S12,S60,rate,cpi,cpi60 (lists of 7, MISS = missing) and usd_rate, usd_cpi, usd_cpi60. Python port of TRILLZZ_CVM_Signal.mqh."""
    h = lambda v: v != MISS
    carry, mom, val = [0.0] * 7, [0.0] * 7, [0.0] * 7; hc, hm, hv = [False] * 7, [False] * 7, [False] * 7
    for i in range(7):
        if not h(x["S"][i]): continue
        if h(x["rate"][i]) and h(x["usd_rate"]): carry[i] = x["rate"][i] - x["usd_rate"]; hc[i] = True
        if h(x["S12"][i]) and x["S12"][i] != 0: mom[i] = math.log(x["S"][i] / x["S12"][i]); hm[i] = True
        if all(h(v) and v != 0 for v in (x["S60"][i], x["cpi"][i], x["usd_cpi"], x["cpi60"][i], x["usd_cpi60"])):
            q = x["S"][i] * x["cpi"][i] / x["usd_cpi"]; q0 = x["S60"][i] * x["cpi60"][i] / x["usd_cpi60"]; val[i] = -math.log(q / q0); hv[i] = True
    rc, rm, rv = scaled_ranks(carry, hc), scaled_ranks(mom, hm), scaled_ranks(val, hv)
    cand = []
    for i in range(7):
        if not h(x["S"][i]): continue
        s = 0.0; k = 0
        for r in (rc, rm, rv):
            if i in r: s += r[i]; k += 1
        if k >= 2 and s / k != 0: cand.append((i, s / k))
    cand.sort(key=lambda t: -abs(t[1]))       # stable: ties keep list order
    return [(i, 1 if v > 0 else -1) for i, v in cand[:npos]]

def selftest():
    """The port must equal cvm_long_run.select on every historical month (uses the same vectors as the MQL test)."""
    import re
    txt = open(os.path.join(ROOT, "mql5_forward", "TRILLZZ_CVM_SignalVectors.mqh"), encoding="utf-8").read()
    rows = [list(map(float, r.split(","))) for r in re.findall(r"\{([-0-9eE.,]+)\}", txt)]
    bad = 0
    for r in rows:
        x = {k: [] for k in ("S", "S12", "S60", "rate", "cpi", "cpi60")}; c = 1
        for i in range(7):
            for k in ("S", "S12", "S60", "rate", "cpi", "cpi60"): x[k].append(r[c]); c += 1
        x["usd_rate"], x["usd_cpi"], x["usd_cpi60"] = r[c], r[c + 1], r[c + 2]; c += 3
        exp = [(int(r[c + 2 * j]), int(r[c + 2 * j + 1])) for j in range(3) if r[c + 2 * j] >= 0]
        if select_from_inputs(x) != exp: bad += 1
    return len(rows), bad

def check_logs(logdir):
    rep = dict(selection_rows=0, selection_mismatch=0, entry_rows=0, entry_mismatch=0, open_rows=0, stop_mismatch=0, spread_pips=[], slip_pips=[])
    p = RP.get_policy("ACCOUNT_C_V5", float(os.environ.get("TRZ_INITIAL", "5000")), "ACCT")
    f = os.path.join(logdir, "decisions.csv")
    if os.path.exists(f):
        for r in csv.DictReader(open(f)):
            x = {k: [float(r[f"{c}_{k}"]) for c in CUR] for k in ("S", "S12", "S60", "rate", "cpi", "cpi60")}
            x.update(usd_rate=float(r["USD_rate"]), usd_cpi=float(r["USD_cpi"]), usd_cpi60=float(r["USD_cpi60"]))
            exp = select_from_inputs(x); got = [(int(r[f"sel{j}_cur"]), int(r[f"sel{j}_dir"])) for j in (1, 2, 3) if int(r[f"sel{j}_cur"]) >= 0]
            rep["selection_rows"] += 1; rep["selection_mismatch"] += int(exp != got)
    f = os.path.join(logdir, "entry_checks.csv")
    if os.path.exists(f):
        for r in csv.DictReader(open(f)):
            s = {k: float(r[k]) for k in ("equity", "day_pnl", "open_stop_risk", "pending_stop_risk", "floating_loss", "realised_loss_cycle", "open_pending_notional", "realised_phase_profit", "phase_target")}
            s["n_open_plus_pending"] = int(r["n_open_plus_pending"]); s["trading_days_done"] = int(r["trading_days_done"])
            # The EA sizes every slow stop so that stop+cost = the per-trade cap EXACTLY; the log rounds pip value to 8 decimals,
            # which can push a rebuilt risk a hair above the cap. Rebuild the stop with the EA's own formula and check the
            # logged stop agrees with it (replay-tool fix 2026-11-27; the EA is unchanged).
            pv, cost = float(r["pipval_per001"]), float(r["cost_pips"]); stop = p["per_trade_max"] / pv - cost
            if abs(stop - float(r["stop_pips"])) > 1e-3: rep.setdefault("stop_formula_mismatch", 0); rep["stop_formula_mismatch"] += 1
            lots, why = RP.check_entry_v5(p, s, stop, cost, pv, float(r["notional_per001"]), True, r["funded"] == "1", True, True, int(r["server_hour"]))
            if r["halted"] == "1": why = "OVERALL_SHUTDOWN"
            elif r["paused"] == "1": why = "DAILY_PAUSE"
            rep["entry_rows"] += 1; rep["entry_mismatch"] += int((why or "OK") != r["reason"])
    f = os.path.join(logdir, "fills.csv")
    if os.path.exists(f):
        for r in csv.DictReader(open(f)):
            if not r["action"].startswith("OPEN_"): continue
            note = dict(kv.split("=") for kv in r["reason"].split())
            pip = 0.01 if r["symbol"].endswith("JPY") else 0.0001; d = 1 if r["action"] == "OPEN_BUY" else -1
            exp_sl = float(r["requested"]) - d * float(note["stop_pips"]) * pip
            rep["open_rows"] += 1; rep["stop_mismatch"] += int(abs(exp_sl - float(r["sl"])) / pip > 0.1)
            rep["spread_pips"].append(round((float(r["ask"]) - float(r["bid"])) / pip, 2))
            if float(r["filled"]) > 0: rep["slip_pips"].append(round(d * (float(r["filled"]) - float(r["requested"])) / pip, 2))
    return rep

if __name__ == "__main__":
    if "--selftest" in sys.argv:
        n, bad = selftest(); print(f"selftest: {n} months, {bad} mismatches"); sys.exit(1 if bad else 0)
    ld = sys.argv[sys.argv.index("--logdir") + 1] if "--logdir" in sys.argv else os.path.join(ROOT, "outputs", "forward", "CVM", "logs")
    print(json.dumps(check_logs(ld), indent=1))
