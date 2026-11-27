"""FundedNext Stellar Lite $5,000 scorecard for the sealed CVM test (pre-registration 99d60a5a, scorecard section).
Day-by-day account replay under ACCOUNT_C v4 (slow strategy) with rolling monthly starts. Reported beside the verdict; never a decision input.
Simplification (disclosed): when realised phase profit reaches the target with >= 2 trading days, all positions are closed at that day's close
and the phase passes only if equity is then >= initial + target; phase 2 starts at the next month-end with a fresh 5,000."""
import os, sys, json, math
sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, "cvm_long_run.py"), encoding="utf-8").read().split("RES = {")[0]
g = {"__file__": os.path.join(HERE, "cvm_long_run.py"), "__name__": "cvm_defs"}; exec(compile(src, "cvm_defs", "exec"), g)
RP = g["RP"]; POL = g["POL"]; DAILY = g["DAILY"]; CUR = g["CUR"]; PAIR = g["PAIR"]; RATE = g["RATE"]; MARKUP = g["MARKUP"]; SPREAD = g["SPREAD"]
mi, mstr, pipsz, select = g["mi"], g["mstr"], g["pipsz"], g["select"]
from datetime import date

CAL = sorted({d for c in CUR for d, _ in DAILY[c]})
PX = {}
for c in CUR:
    m = dict(DAILY[c]); last = None; arr = []
    for d in CAL:
        if d in m: last = m[d]
        arr.append((last, d in m))
    PX[c] = arr
MEND_CAL = {}
for i, d in enumerate(CAL): MEND_CAL[mi(int(d[:4]), int(d[5:7]))] = i
POL5 = RP.get_policy("ACCOUNT_C_V5", 5000.0, "USD")
SEL = {k: select(k) for k in range(mi(1976, 1), mi(2024, 11) + 1)}

def pos_value(p, i):
    """Running net P&L (USD) of position p at calendar index i (includes open cost, markup and carry accrued)."""
    P = PX[p["c"]][i][0]; pair = PAIR[p["c"]]
    if pair.endswith("USD"): gl = 1000 * (P - p["P0"]); pv = 0.10
    else: gl = 1000 * (p["P0"] - P) / P; pv = 1000 * pipsz(pair) / P
    nights = (date.fromisoformat(CAL[i]) - date.fromisoformat(CAL[p["i0"]])).days
    return p["dir"] * (gl + p["notional"] * p["gap"] * nights / 365.0) - MARKUP[pair] * nights * pv - p["cost"]

def simulate(k_start, k_end, reading):
    phase, target = 1, 400.0
    realised = 0.0; gross_loss = 0.0; days = set(); pos = {}; prev_eq = 5000.0; k_pass1 = None
    def equity(i): return 5000.0 + realised + sum(pos_value(p, i) for p in pos.values())
    def close(c, i):
        nonlocal realised, gross_loss
        v = pos_value(pos.pop(c), i); realised += v
        if v < 0: gross_loss += -v
    def danger_loss(): return gross_loss if reading == "strict" else (max(0.0, -realised) if reading == "net" else 0.0)   # "challenge": 3% rule not applicable (diagnostic)
    for k in range(k_start, k_end + 1):
        if k not in MEND_CAL: continue
        i = MEND_CAL[k]
        sel = dict(SEL.get(k, []))
        for c in list(pos):
            if c not in sel or sel[c] != pos[c]["dir"]: close(c, i)
        # phase check at month-end
        if realised >= target and len(days) >= 2:
            for c in list(pos): close(c, i)
            if 5000.0 + realised >= 5000.0 + target:
                if phase == 1:
                    phase, target, k_pass1 = 2, 200.0, k; realised = 0.0; gross_loss = 0.0; days = set(); prev_eq = 5000.0; continue
                return "PASS", k - k_start, k_pass1 - k_start
        if k > mi(2024, 11): break
        # entries in rank order
        for c, d in SEL.get(k, []):
            if c in pos or PX[c][i][0] is None: continue
            pair = PAIR[c]; P0 = PX[c][i][0]; pip = pipsz(pair)
            pv = 0.10 if pair.endswith("USD") else 1000 * pip / P0
            cost_pips = SPREAD[pair] + 0.6 + 0.14 / pv
            stop_pips = POL["per_trade_max"] / pv - cost_pips
            notional_001 = 1000 * P0 if pair.endswith("USD") else 1000.0
            eq = equity(i)
            st = dict(equity=eq, day_pnl=eq - prev_eq, n_open_plus_pending=len(pos), open_stop_risk=sum(p["risk"] for p in pos.values()), pending_stop_risk=0.0,
                      floating_loss=sum(max(0.0, -pos_value(p, i)) for p in pos.values()), realised_loss_cycle=danger_loss(),
                      open_pending_notional=sum(p["notional"] for p in pos.values()), realised_phase_profit=realised, phase_target=target, trading_days_done=len(days))
            if reading == "v5_challenge":
                st["realised_loss_cycle"] = gross_loss          # v5 itself drops it because funded=False
                lots, why = RP.check_entry_v5(POL5, st, stop_pips, cost_pips, pv, notional_001, slow=True, funded=False)
            else:
                lots, why = RP.check_entry_v4(POL, st, stop_pips, cost_pips, pv, notional_001, slow=True)
            if not lots: continue
            ri, ru = RATE[c].get(k), RATE["USD"].get(k)
            pdir = d if pair.endswith("USD") else -d
            pos[c] = dict(c=c, dir=d, P0=P0, i0=i, stop=P0 - pdir * stop_pips * pip, pdir=pdir, cost=cost_pips * pv * lots / 0.01,
                          notional=notional_001 * lots / 0.01, gap=(ri - ru) / 100.0 if (ri is not None and ru is not None) else 0.0,
                          risk=(stop_pips + cost_pips) * pv * lots / 0.01)
            if lots != 0.01: raise RuntimeError("scorecard assumes 0.01 lot")
            days.add(CAL[i][:10])
        prev_eq = equity(i)
        i_next = MEND_CAL.get(k + 1, len(CAL) - 1)
        for j in range(i + 1, i_next + 1):
            for c in list(pos):
                P, has = PX[c][j]
                if has and ((pos[c]["pdir"] > 0 and P <= pos[c]["stop"]) or (pos[c]["pdir"] < 0 and P >= pos[c]["stop"])): close(c, j)
            eq = equity(j); dpnl = eq - prev_eq
            if eq <= 4600.0 or dpnl <= -200.0: return "FAIL_FIRM", k - k_start, None
            if 5000.0 - eq >= 300.0:
                return "HALT_OWN_300", k - k_start, None
            if dpnl <= -100.0:
                for c in list(pos): close(c, j)
                eq = equity(j)
            if realised >= target and len(days) >= 2:
                for c in list(pos): close(c, j)
                if realised >= target:
                    if phase == 1:
                        phase, target, k_pass1 = 2, 200.0, k; realised = 0.0; gross_loss = 0.0; days = set(); prev_eq = 5000.0; break
                    return "PASS", k - k_start + 1, k_pass1 - k_start
            prev_eq = eq
    return ("RUNNING_P2" if phase == 2 else "RUNNING_P1"), None, None

OUT = {}
for name, (a, b) in {"1976_2009": (1976, 2009), "2010_2024": (2010, 2024)}.items():
    for reading in ("strict", "net", "challenge", "v5_challenge"):
        res = [simulate(k, mi(b, 12), reading) for k in range(mi(a, 1), mi(b, 12))]
        n = len(res); cnt = {}
        for r in res: cnt[r[0]] = cnt.get(r[0], 0) + 1
        tt = sorted(r[1] for r in res if r[0] == "PASS"); t1 = sorted(r[2] for r in res if r[0] == "PASS")
        q = lambda xs, p: xs[min(len(xs) - 1, int(p * len(xs)))] if xs else None
        OUT[f"{name}|{reading}"] = dict(starts=n, shares={k: round(v / n, 3) for k, v in sorted(cnt.items())},
                                       median_months_to_pass_both=q(tt, 0.5), p90_months_to_pass_both=q(tt, 0.9), median_months_phase1=q(t1, 0.5))
        print(name, reading, OUT[f"{name}|{reading}"], flush=True)
json.dump(OUT, open(os.path.join(os.path.dirname(os.path.dirname(HERE)), "outputs", "cvm_long", "cvm_scorecard.json"), "w"), indent=1)
