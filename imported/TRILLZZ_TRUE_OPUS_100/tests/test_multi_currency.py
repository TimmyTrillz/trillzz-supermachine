"""Multi-currency expansion: sealed gate X1, commission conversion, data cutoff, deliverable hygiene."""
import csv
import glob
import hashlib
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import mt5_expanded_gates as X   # noqa: E402

OUT = os.path.join(ROOT, "outputs")


def test_seal_matches_and_constants_are_the_frozen_ones():
    h = hashlib.sha256(open(X.PRE, "rb").read()).hexdigest()
    assert h.startswith("8134f2b8") and h in open(X.SEAL).read()
    assert (X.K, X.CEIL, X.SPREAD, X.SLIP2, X.COMM_USD_001, X.PIP) == (3.72, 0.15, 1.0, 0.6, 0.14, 0.01)


def test_commission_hand_calculation():
    # 0.01 lot = 1,000 USD; 1 pip = 0.01 JPY per USD = 10 JPY = 10/P USD; $0.14 / (10/P) = 0.014 * P pips
    assert abs(X.commission_pips(100.0) - 1.4) < 1e-12
    assert abs(X.commission_pips(150.0) - 2.1) < 1e-12


def test_x1_result_consistent_and_no_mean_written():
    r = json.load(open(os.path.join(OUT, "mt5", "expanded_gates_x1.json")))
    g = r["X1_tokyo_fix_USDJPY"]
    assert abs(g["MDE_net_pips"] - 3.72 * g["rms_pips"] / g["days"] ** 0.5) < 1e-9
    assert abs(g["required_gross_pips"] - g["MDE_net_pips"] - g["cost_pips"]) < 1e-9
    assert g["PASS"] == (g["required_gross_pips"] <= 0.15 * g["rms_pips"]) and g["verdict"] == ("PASS" if g["PASS"] else "FAIL")
    assert g["days"] > 2400
    assert not any("mean_ret" in k or k == "mean_pips" for k in g)        # unconditional quantities only


def test_new_symbol_history_has_no_protected_records():
    files = [f for s in ("USDJPY", "USDCHF", "USDCAD", "EURGBP") for f in glob.glob(os.path.join(ROOT, "external_data", "mt5_demo", "hist", f"{s}_M15_*.csv"))]
    assert len(files) == 60
    for f in files:
        assert int(os.path.basename(f)[-8:-4]) <= 2024
        with open(f) as fh:
            next(fh)
            for line in fh:
                assert line[:4] <= "2024", (f, line[:16])


def test_deliverables_exist_and_leak_no_rate_revealing_values():
    for n in ("DEMO_GBP_USD_CURRENCY_AUDIT.md", "MULTI_CURRENCY_SYMBOL_SPECIFICATIONS.csv", "NEW_SYMBOL_DATA_AVAILABILITY.csv", "MULTI_CURRENCY_DATA_QUALITY.md",
              "EXPANDED_UNIVERSE_POWER_GATES.md", "EXPANDED_UNIVERSE_RESEARCH_RESULTS.csv", "MULTI_CURRENCY_BEGINNER_DASHBOARD.html"):
        assert os.path.getsize(os.path.join(OUT, n)) > 300, n
    spec = list(csv.DictReader(open(os.path.join(OUT, "MULTI_CURRENCY_SYMBOL_SPECIFICATIONS.csv"))))
    assert spec and not any(r["field"] in ("tick_value_account_ccy_per_lot", "margin_0.01_lot_account_ccy") or r["value"] == "REDACTED" for r in spec)
    assert {r["value"] for r in spec if r["field"] == "commission_usd"} == {"UNKNOWN"}
    res = list(csv.DictReader(open(os.path.join(OUT, "EXPANDED_UNIVERSE_RESEARCH_RESULTS.csv"))))
    assert [r["verdict"] for r in res] == ["FAIL", "FAIL", "FAIL"]
    assert "£" in open(os.path.join(OUT, "MULTI_CURRENCY_BEGINNER_DASHBOARD.html"), encoding="utf-8").read()
