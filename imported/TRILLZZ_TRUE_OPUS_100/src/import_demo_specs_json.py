"""Import the owner's MT5 DEMO specifications (DEMO_SPECIFICATIONS.json, transcribed from 15 iPhone screenshots,
2026-11-21) into config/broker_specs_v2/C_owner_demo_screenshots_20261121.csv as category C_OWNER_DEMO
(owner spelling C_OWNER_MT5_DEMO). NOT FundedNext: B_FN_SERVER stays unavailable.

Only screenshot-confirmed properties are imported. NOT imported (not established by the screenshots): server name,
deposit currency, account leverage, commission, spreads, slippage, tick value in account currency, margin-call/stop-out,
freeze level, server UTC offset. Derived numbers in the JSON (pip value, swap USD) are recomputed by fxlab.demo_execution
and checked, not imported as observations.
Writes outputs/er2/demo_import_report.json. Read-only with respect to the JSON and screenshots (hashes recorded).
"""
import csv
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fxlab import broker_spec_v2 as V2
from fxlab import demo_execution as DX
from fxlab.data import ROOT

SRC = os.path.join(ROOT, "DEMO_SPECIFICATIONS.json")
OUT = os.path.join(ROOT, "config", "broker_specs_v2", "C_owner_demo_screenshots_20261121.csv")
H = ["category", "symbol", "field", "value", "unit", "source", "captured_utc", "note"]
EXPECTED_SCREENSHOTS = {"EURUSD": ["IMG_4180.png", "IMG_4181.png", "IMG_4182.png", "IMG_4183.png"],
                        "AUDUSD": ["IMG_4184.png", "IMG_4185.png", "IMG_4186.png"],
                        "GBPUSD": ["IMG_4187.png", "IMG_4188.png", "IMG_4189.png", "IMG_4190.png"],
                        "NZDUSD": ["IMG_4191.png", "IMG_4192.png", "IMG_4193.png", "IMG_4194.png"]}


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def main():
    doc = json.load(open(SRC, encoding="utf-8"))
    assert "NOT FUNDEDNEXT" in doc["source_classification"].upper()
    shots = {f: sha(os.path.join(ROOT, f)) for fs in EXPECTED_SCREENSHOTS.values() for f in fs}
    cap = doc["recorded_on"]
    rows, checks = [], []
    # account-level: demo status is the OWNER'S STATEMENT (not visible in the screenshots); server name unknown
    rows.append(["C_OWNER_DEMO", "*", "account_trade_mode", "DEMO", "", "owner statement 2026-11-21 (screenshots do not show account type)", cap,
                 "owner: '$5,000 MetaTrader 5 DEMO account'; server name not shown"])
    for s in doc["symbols"]:
        sym = s["symbol"]
        assert s["source_category"] == "C_OWNER_MT5_DEMO" and s["screenshot_files"] == EXPECTED_SCREENSHOTS[sym], sym
        src = "owner MT5 iPhone specification screenshots " + "+".join(f"{f}:{shots[f][:12]}" for f in s["screenshot_files"]) + f"; DEMO_SPECIFICATIONS.json:{sha(SRC)[:12]}"
        mult = s["swap_multipliers"]
        triple = [d for d, m in mult.items() if m == 3]
        assert triple == ["Wed"] and all(mult[d] == 1 for d in ("Mon", "Tue", "Thu", "Fri")), sym
        fields = [("base_currency", s["base_currency"], ""), ("profit_currency", s["quote_currency"], ""), ("margin_currency", s["base_currency"], ""),
                  ("calc_mode", "Forex", ""), ("contract_size", s["contract_size_base_units_per_lot"], "units/lot"), ("digits", s["digits"], ""),
                  ("min_volume", s["min_volume_lots"], "lots"), ("max_volume", s["max_volume_lots"], "lots"), ("volume_step", s["volume_step_lots"], "lots"),
                  ("spread_float", s["spread_mode"], ""), ("stops_level_points", s["stops_level_points"], "points"),
                  ("execution_mode", "market", ""), ("trade_mode", "full", ""), ("filling_modes", "|".join(s["fill_modes_observed"]), ""),
                  ("chart_mode", "bid", ""), ("swap_unit", "points", ""), ("swap_long", s["swap_long_points"], "points"),
                  ("swap_short", s["swap_short_points"], "points"), ("swap_triple_day", "Wednesday", ""),
                  ("swap_weekday_multipliers", " ".join(f"{d}{mult[d]}" for d in ("Mon", "Tue", "Wed", "Thu", "Fri")), "")]
        for f, v, u in fields:
            note = "screenshot-confirmed"
            if f == "filling_modes" and "IOC" in v:
                note = "screenshot shows 'Fill or Kill, Immediate or...' (label truncated); IOC inferred from the truncated label"
            rows.append(["C_OWNER_DEMO", sym, f, v, u, src, cap, note])
        # recompute the JSON's derived values (checks, not imports)
        for side, pts, key in (("long", s["swap_long_points"], "long_swap_usd_per_0_01_lot_per_1x_rollover_derived"),
                               ("short", s["swap_short_points"], "short_swap_usd_per_0_01_lot_per_1x_rollover_derived")):
            got = DX.swap_usd_per_rollover(pts, 0.01, s["contract_size_base_units_per_lot"], s["digits"])
            checks.append({"symbol": sym, "check": f"swap {side} USD per 0.01 lot per 1x rollover", "json": s[key], "recomputed": round(got, 6), "ok": abs(got - s[key]) < 1e-9})
        pv = s["contract_size_base_units_per_lot"] * 0.0001 * 0.01
        checks.append({"symbol": sym, "check": "pip value USD per 0.01 lot", "json": s["pip_value_usd_per_0_01_lot_derived"], "recomputed": pv, "ok": abs(pv - s["pip_value_usd_per_0_01_lot_derived"]) < 1e-12})
        checks.append({"symbol": sym, "check": "point size = 10^-digits", "json": s["point_size_derived"], "recomputed": 10.0 ** -s["digits"], "ok": abs(10.0 ** -s["digits"] - s["point_size_derived"]) < 1e-15})
    if os.path.exists(OUT):
        os.remove(OUT)                     # regenerated deterministically from the same evidence
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(H); w.writerows(rows)
    st = V2.SpecSet()
    for name in ("A_fn_official.csv", "D_third_party_spreads.csv", "E_conservative_assumptions.csv"):
        V2.load_csv(os.path.join(ROOT, "config", "broker_specs_v2", name), st)
    V2.load_csv(OUT, st)
    rep = {"source_json_sha256": sha(SRC), "screenshots_sha256": shots, "imported_records": len(rows), "derived_checks": checks,
           "derived_checks_all_ok": all(c["ok"] for c in checks), "validation_issues": V2.validate(st), "readiness": V2.readiness(st),
           "not_imported": ["server_name", "account_currency", "leverage", "commission_usd", "commission_basis", "spread_typical_pips",
                            "spread_rollover_pips", "slippage", "tick_value_usd_per_lot (account currency)", "margin_call_level", "stop_out_level",
                            "freeze_level_points", "server_gmt_offset_hours", "margin tiers (GBP display; not proof of leverage)"]}
    os.makedirs(os.path.join(ROOT, "outputs", "er2"), exist_ok=True)
    json.dump(rep, open(os.path.join(ROOT, "outputs", "er2", "demo_import_report.json"), "w"), indent=1, default=str)
    print("records", len(rows), "derived checks ok:", rep["derived_checks_all_ok"])
    for v, d in rep["readiness"].items():
        print(v, {k: x["status"][:60] for k, x in d.items()})
    return rep


if __name__ == "__main__":
    main()
