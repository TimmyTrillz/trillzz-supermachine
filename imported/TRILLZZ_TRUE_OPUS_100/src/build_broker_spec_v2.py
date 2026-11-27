"""Build config/broker_specs_v2/ from the preserved v1 files (values unchanged; categories re-labelled), and write the
three-view readiness report outputs/er2/readiness_v2.json. Deterministic, offline.
Optional extra files (e.g. the owner's demo export) are passed as arguments and are read, never modified:
    python -I src/build_broker_spec_v2.py config/broker_specs_v2/C_owner_demo_<server>_<time>.csv
"""
import csv
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fxlab import broker_spec as V1
from fxlab import broker_spec_v2 as V2
from fxlab.data import ROOT

V1DIR = os.path.join(ROOT, "config", "broker_specs")
V2DIR = os.path.join(ROOT, "config", "broker_specs_v2")
OUT = os.path.join(ROOT, "outputs", "er2")
H = ["category", "symbol", "field", "value", "unit", "source", "captured_utc", "note"]


def convert(v1name, v2name):
    s = V1.load_csv(os.path.join(V1DIR, v1name))
    with open(os.path.join(V2DIR, v2name), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(H)
        for r in s.records:
            r2 = V2.convert_v1_record(r)
            note = (r2["note"] + " | " if r2["note"] else "") + f"converted from v1 {r['category']} ({v1name})"
            w.writerow([r2["category"], r2["symbol"], r2["field"], r2["value"], r2["unit"], r2["source"], r2["captured_utc"], note])


def main(extra=()):
    os.makedirs(V2DIR, exist_ok=True); os.makedirs(OUT, exist_ok=True)
    convert("A_official_fundednext.csv", "A_fn_official.csv")
    convert("C_third_party_spreads.csv", "D_third_party_spreads.csv")
    convert("D_conservative_assumptions.csv", "E_conservative_assumptions.csv")
    with open(os.path.join(V2DIR, "C_owner_demo_TEMPLATE.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(H)
        w.writerow(["#C_OWNER_DEMO", "*", "(fill by running mql5/TRILLZZ_SpecExport.mq5 on the owner's MT5 DEMO; never type values by hand)", "", "", "", "", ""])
    open(os.path.join(V2DIR, "B_FN_SERVER_NOT_AVAILABLE.txt"), "w").write(
        "B_FN_SERVER: NOT AVAILABLE. The owner has not purchased a FundedNext account (2026-11-21).\n"
        "Do not request FundedNext credentials. FundedNext-actual readiness stays BLOCKED by design; research and demo readiness are separate.\n")
    s = V2.SpecSet()
    for f in ("A_fn_official.csv", "D_third_party_spreads.csv", "E_conservative_assumptions.csv", "C_owner_demo_TEMPLATE.csv"):
        V2.load_csv(os.path.join(V2DIR, f), s)
    for p in extra:
        V2.load_csv(p, s)
    res = {"sources": [{"path": os.path.relpath(p, ROOT).replace("\\", "/"), "sha256": h} for p, h in s.sources],
           "issues": V2.validate(s), "readiness": V2.readiness(s)}
    json.dump(res, open(os.path.join(OUT, "readiness_v2.json"), "w"), indent=1, default=str)
    for view, d in res["readiness"].items():
        print(view, {k: v["status"][:40] for k, v in d.items()})
    return res


if __name__ == "__main__":
    main(sys.argv[1:])
