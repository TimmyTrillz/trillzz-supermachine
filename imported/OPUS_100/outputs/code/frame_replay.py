"""Replay harness for TRILLZZ_FWD_FRAME: re-derives every logged entry decision with risk_policy.check_entry_v6.
Usage: python -I frame_replay.py --logdir <folder with events.csv + decisions.csv>   |   python -I frame_replay.py --selftest"""
import os, sys, csv, re, random
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import risk_policy as RP
F = ["equity", "day_pnl", "n_open_plus_pending", "open_stop_risk", "pending_stop_risk", "floating_loss", "realised_loss_cycle",
     "open_pending_notional", "realised_phase_profit", "phase_target", "trading_days_done"]


def replay_rows(rows, init):
    p = RP.get_policy("ACCOUNT_C_V6", init, "USD"); bad = []
    for i, r in enumerate(rows):
        s = {k: float(r[k]) for k in F}; s["n_open_plus_pending"] = int(s["n_open_plus_pending"]); s["trading_days_done"] = int(s["trading_days_done"])
        lots, why = RP.check_entry_v6(p, s, float(r["stop_pips"]), float(r["cost_pips"]), float(r["pipval_per001"]), float(r["notional_per001"]),
                                      False, r["funded"] == "1", float(r["stop_pips"]) > 0, int(r["max_hold_h"]) > 0, int(r["server_hour"]))
        if (why or "OK") != r["engine_reason"] or abs((lots or 0.0) - float(r["lots"])) > 1e-6:
            bad.append((i, r["engine_reason"], r["lots"], why or "OK", lots))
    return bad


def main():
    if "--selftest" in sys.argv:
        p = RP.get_policy("ACCOUNT_C_V6", 5000.0, "USD"); rng = random.Random(7); rows = []
        for _ in range(500):
            s = dict(equity=round(rng.uniform(4700, 5300), 2), day_pnl=round(rng.uniform(-110, 50), 2), n_open_plus_pending=rng.randint(0, 6),
                     open_stop_risk=round(rng.uniform(0, 150), 2), pending_stop_risk=0.0, floating_loss=round(rng.uniform(0, 40), 2),
                     realised_loss_cycle=0.0, open_pending_notional=round(rng.uniform(0, 5000), 2),
                     realised_phase_profit=round(rng.uniform(-50, 420), 2), phase_target=400.0, trading_days_done=rng.randint(0, 3))
            stop, cost, hour = round(rng.uniform(5, 60), 1), round(rng.uniform(1, 5), 4), rng.choice([0, 1, 3, 10, 15, 22])
            lots, why = RP.check_entry_v6(p, s, stop, cost, 0.1, 1100.0, False, False, True, True, hour)
            rows.append(dict({k: str(v) for k, v in s.items()}, stop_pips=str(stop), cost_pips=str(cost), pipval_per001="0.1", notional_per001="1100",
                             funded="0", max_hold_h="24", server_hour=str(hour), engine_reason=why or "OK", lots=str(lots or 0.0)))
        bad = replay_rows(rows, 5000.0); print(f"selftest: {len(rows) - len(bad)}/{len(rows)} match"); sys.exit(1 if bad else 0)
    d = sys.argv[sys.argv.index("--logdir") + 1]; init = None
    for r in csv.DictReader(open(os.path.join(d, "events.csv"), encoding="utf-8", errors="ignore")):
        m = re.search(r"init=([0-9.]+)", r.get("detail", ""))
        if r.get("event") == "INIT" and m: init = float(m.group(1))
    rows = list(csv.DictReader(open(os.path.join(d, "decisions.csv"), encoding="utf-8", errors="ignore")))
    bad = replay_rows(rows, init)
    print(f"decisions: {len(rows)}, mismatches: {len(bad)}")
    for b in bad[:10]: print("  ", b)
    sys.exit(1 if bad else 0)


main()
