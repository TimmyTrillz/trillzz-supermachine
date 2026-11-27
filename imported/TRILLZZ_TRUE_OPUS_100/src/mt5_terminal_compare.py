"""Compare the MT5 terminal's own specification export (TRILLZZ_SpecExport, run 2026-11-24) with the owner's screenshot
transcription (DEMO_SPECIFICATIONS.json), then import the terminal export into the v2 model as C_OWNER_DEMO.

The terminal export v1.00 labelled two account-currency fields 'usd' (tick value, margin). They are renamed on import to
tick_value_account_ccy_per_lot / margin_0.01_lot_account_ccy (account currency reported by the terminal: GBP). No value
is changed. Writes outputs/MT5_DEMO_SERVER_SPECIFICATIONS.csv and config/broker_specs_v2/C_owner_demo_terminal_<id>.csv.
"""
import csv
import glob
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fxlab import broker_spec_v2 as V2
from fxlab.data import ROOT

RUNS = os.path.join(ROOT, "external_data", "mt5_demo", "terminal_runs")
RENAME = {"tick_value_usd_per_lot": "tick_value_account_ccy_per_lot", "margin_0.01_lot_usd": "margin_0.01_lot_account_ccy"}
FILL = {1: "FOK", 2: "IOC", 4: "BOC"}


def norm_enum(v):
    v = str(v)
    for pre in ("SYMBOL_TRADE_EXECUTION_", "SYMBOL_TRADE_MODE_", "SYMBOL_CALC_MODE_"):
        v = v.replace(pre, "")
    return v.lower()


def main():
    spec_file = sorted(glob.glob(os.path.join(RUNS, "TRILLZZ_spec_export_*.csv")))[-1]
    rows = list(csv.DictReader(open(spec_file, encoding="utf-8-sig")))
    term = {(r["symbol"], RENAME.get(r["field"], r["field"])): r["value"] for r in rows}
    shots = {s["symbol"]: s for s in json.load(open(os.path.join(ROOT, "DEMO_SPECIFICATIONS.json"), encoding="utf-8"))["symbols"]}
    out = []
    for sym, s in shots.items():
        flags = int(term.get((sym, "filling_modes"), "0") or 0)
        tfill = sorted(n for b, n in FILL.items() if flags & b)
        comp = [("contract_size", float(term[(sym, "contract_size")]), float(s["contract_size_base_units_per_lot"])),
                ("digits", int(term[(sym, "digits")]), s["digits"]), ("min_volume", float(term[(sym, "min_volume")]), s["min_volume_lots"]),
                ("volume_step", float(term[(sym, "volume_step")]), s["volume_step_lots"]), ("max_volume", float(term[(sym, "max_volume")]), s["max_volume_lots"]),
                ("stops_level_points", int(term[(sym, "stops_level_points")]), s["stops_level_points"]),
                ("swap_unit", term[(sym, "swap_unit")], s["swap_type"]), ("swap_long", float(term[(sym, "swap_long")]), s["swap_long_points"]),
                ("swap_short", float(term[(sym, "swap_short")]), s["swap_short_points"]), ("swap_triple_day", term[(sym, "swap_triple_day")], "Wednesday"),
                ("spread_float", term[(sym, "spread_float")], s["spread_mode"]), ("execution_mode", norm_enum(term[(sym, "execution_mode")]), "market"),
                ("trade_mode", norm_enum(term[(sym, "trade_mode")]), "full"), ("filling_modes", "|".join(tfill), "|".join(sorted(s["fill_modes_observed"]))),
                ("margin_currency", term[(sym, "margin_currency")], s["base_currency"]), ("profit_currency", term[(sym, "profit_currency")], s["quote_currency"])]
        for f, tv, sv in comp:
            out.append([sym, f, tv, sv, "MATCH" if str(tv) == str(sv) or (isinstance(tv, float) and abs(tv - float(sv)) < 1e-9) else "DIFFERS"])
        for f in ("tick_value_account_ccy_per_lot", "margin_0.01_lot_account_ccy", "freeze_level_points", "spread_snapshot_points"):
            out.append([sym, f, term.get((sym, f), ""), "(not in screenshots)", "TERMINAL_ONLY"])
    for f in ("server_name", "company", "account_trade_mode", "account_currency", "leverage", "margin_call_level", "stop_out_level", "stop_out_mode", "server_gmt_offset_hours", "terminal_build"):
        out.append(["*", f, term.get(("*", f), ""), "(not in screenshots)", "TERMINAL_ONLY"])
    with open(os.path.join(ROOT, "outputs", "MT5_DEMO_SERVER_SPECIFICATIONS.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["symbol", "field", "terminal_value (TRILLZZ_SpecExport 2026-11-24)", "screenshot_value (DEMO_SPECIFICATIONS.json 2026-11-21)", "status"])
        w.writerows(out)
    # import the terminal export into v2 (renamed fields; values unchanged)
    dst = os.path.join(ROOT, "config", "broker_specs_v2", "C_owner_demo_terminal_" + os.path.basename(spec_file).split("_")[-1])
    with open(dst, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh); w.writerow(["category", "symbol", "field", "value", "unit", "source", "captured_utc", "note"])
        for r in rows:
            f = RENAME.get(r["field"], r["field"])
            note = r["note"] + (" | renamed from " + r["field"] + " (value is in account currency)" if f != r["field"] else "")
            src = r["source"] + f" | file sha256 {hashlib.sha256(open(spec_file, 'rb').read()).hexdigest()[:16]}"
            w.writerow([r["category"], r["symbol"], f, r["value"], r["unit"], src, r["captured_utc"], note])
    s = V2.load_csv(dst)
    issues = [i for i in V2.validate(s) if i["level"] == "ERROR"]
    res = {"terminal_file": os.path.relpath(spec_file, ROOT).replace("\\", "/"), "imported": os.path.relpath(dst, ROOT).replace("\\", "/"),
           "compared": sum(1 for o in out if o[4] in ("MATCH", "DIFFERS")), "matches": sum(1 for o in out if o[4] == "MATCH"),
           "differences": [o for o in out if o[4] == "DIFFERS"], "validation_errors": issues}
    json.dump(res, open(os.path.join(ROOT, "outputs", "er2", "terminal_vs_screenshots.json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in res.items()}, indent=1)[:2500])


if __name__ == "__main__":
    main()
