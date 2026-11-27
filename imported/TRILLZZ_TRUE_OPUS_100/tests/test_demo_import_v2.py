"""Tests for the v2 five-category model and the owner's MT5 DEMO specification import (read-only; no orders)."""
import hashlib
import json
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from fxlab import broker_spec_v2 as V2   # noqa: E402
from fxlab import demo_execution as DX   # noqa: E402

V2DIR = os.path.join(ROOT, "config", "broker_specs_v2")
DEMO = os.path.join(V2DIR, "C_owner_demo_screenshots_20261121.csv")
JSON = json.load(open(os.path.join(ROOT, "DEMO_SPECIFICATIONS.json"), encoding="utf-8"))


def full_set():
    s = V2.SpecSet()
    for f in ("A_fn_official.csv", "D_third_party_spreads.csv", "E_conservative_assumptions.csv"):
        V2.load_csv(os.path.join(V2DIR, f), s)
    V2.load_csv(DEMO, s)
    return s


# ---------- conversions
def test_points_pips_conversion():
    assert DX.points_per_pip(5) == 10
    assert DX.points_to_pips(7, 5) == pytest.approx(0.7) and DX.points_to_pips(-14.8, 5) == pytest.approx(-1.48)
    assert DX.pips_to_points(1.5, 5) == pytest.approx(15)
    with pytest.raises(ValueError):
        DX.points_per_pip(4)


def test_swap_points_to_usd_matches_json_for_every_symbol():
    for s in JSON["symbols"]:
        for side in ("long", "short"):
            got = DX.swap_usd_per_rollover(s[f"swap_{side}_points"], 0.01)
            assert got == pytest.approx(s[f"{side}_swap_usd_per_0_01_lot_per_1x_rollover_derived"])
    assert DX.swap_usd_per_rollover(-0.7, 1.0) == pytest.approx(-0.70)       # 1 lot EURUSD long: -$0.70 per rollover


def test_wednesday_triple_and_weekend():
    m = DX.parse_multipliers("Mon1 Tue1 Wed3 Thu1 Fri1")
    usd, k = DX.swap_usd_over_hold(-14.8, 0.01, "Wed", 1, m)            # AUDUSD short, one Wednesday rollover
    assert k == 3 and usd == pytest.approx(-0.148 * 3)
    assert DX.swap_usd_over_hold(6.3, 0.01, "Mon", 7, m)[1] == 7         # Mon..Sun: 1+1+3+1+1
    assert DX.swap_usd_over_hold(6.3, 0.01, "Fri", 3, m)[1] == 1         # Fri, Sat, Sun nights
    with pytest.raises(ValueError):
        DX.parse_multipliers("Mon1 Xyz3")


def test_fok_ioc_handling():
    assert DX.choose_filling(["FOK"]) == "FOK" and DX.choose_filling(["IOC"]) == "IOC" and DX.choose_filling(["IOC", "FOK"]) == "FOK"
    with pytest.raises(ValueError):
        DX.choose_filling([])
    s = full_set()
    eur = V2.resolve(s, "EURUSD", "filling_modes", "demo_actual")[0].split("|")
    nzd = V2.resolve(s, "NZDUSD", "filling_modes", "demo_actual")[0].split("|")
    assert eur == ["FOK"] and nzd == ["FOK", "IOC"]
    assert not DX.filling_accepted("IOC", eur) and DX.filling_accepted("IOC", nzd)   # IOC on EURUSD would be rejected


# ---------- import integrity
def test_import_is_strictly_owner_demo_and_matches_json():
    s = full_set()
    c = [r for r in s.records if r["source"] and "screenshots" in r["source"] or r["field"] == "account_trade_mode"]
    assert c and all(r["category"] == "C_OWNER_DEMO" for r in c)
    for sym in JSON["symbols"]:
        g = lambda f: V2.resolve(s, sym["symbol"], f, "demo_actual")[0]
        assert g("swap_long") == sym["swap_long_points"] and g("swap_short") == sym["swap_short_points"]
        assert g("swap_unit") == "points" and g("swap_triple_day") == "Wednesday" and g("stops_level_points") == 0
        assert g("min_volume") == 0.01 and g("volume_step") == 0.01 and g("max_volume") == 500 and g("contract_size") == 100000 and g("digits") == 5


def test_not_invented_commission_leverage_server_or_fundednext_values():
    s = full_set()
    demo_fields = {r["field"] for r in s.records if r["category"] == "C_OWNER_DEMO"}
    for f in ("commission_usd", "commission_basis", "leverage", "server_name", "account_currency", "spread_typical_pips",
              "margin_call_level", "stop_out_level", "tick_value_usd_per_lot", "server_gmt_offset_hours"):
        assert f not in demo_fields
    for f in ("commission_usd", "leverage", "spread_typical_pips"):
        with pytest.raises(V2.UnknownSpec):
            V2.resolve(s, "EURUSD", f, "demo_actual")
    for f in ("swap_long", "min_volume", "contract_size"):
        with pytest.raises(V2.UnknownSpec):
            V2.resolve(s, "AUDUSD", f, "fundednext_actual")          # demo never stands in for FundedNext


def test_research_view_stays_conservative_with_demo_data():
    s = full_set()
    assert V2.resolve(s, "AUDUSD", "swap_long", "research") == (-0.5, "E_ASSUMPTION")    # demo +0.63 pip credit ignored
    v, c = V2.resolve(s, "AUDUSD", "swap_short", "research")
    assert c == "C_OWNER_DEMO" and v == pytest.approx(-1.48)                             # demo charge worse than -0.5
    assert V2.resolve(s, "EURUSD", "stops_level_points", "research") == (30, "E_ASSUMPTION")
    assert V2.resolve(s, "EURUSD", "stops_level_points", "demo_actual")[0] == 0


def test_category_guards_and_aliases():
    s = V2.SpecSet()
    for src in ("server=MetaQuotes-Demo", "FundedNext-Server demo", "FundedNext free trial", "unknown broker"):
        with pytest.raises(V2.SpecError):
            s.add("B_FN_SERVER", "EURUSD", "min_volume", "0.01", source=src, captured_utc="2026-11-24")
    with pytest.raises(V2.SpecError):
        s.add("C_OWNER_DEMO", "EURUSD", "slippage_pips_per_side", "0.1", source="x", captured_utc="y")   # not a server property
    s.add("C_OWNER_MT5_DEMO", "EURUSD", "min_volume", "0.01", source="x", captured_utc="y")             # alias accepted
    assert s.records[-1]["category"] == "C_OWNER_DEMO"


def test_demo_file_without_demo_flag_is_refused(tmp_path):
    p = tmp_path / "c.csv"
    p.write_text("category,symbol,field,value,unit,source,captured_utc,note\nC_OWNER_DEMO,EURUSD,min_volume,0.01,lots,x,2026-11-24,\n", encoding="utf-8")
    with pytest.raises(V2.SpecError):
        V2.load_csv(str(p))


def test_readiness_views():
    r = V2.readiness(full_set())
    for sym in V2.SYMBOLS:
        assert r["fundednext_actual"][sym]["status"].startswith("BLOCKED_NOT_AVAILABLE")
        assert r["demo_actual"][sym]["status"].startswith("PARTIAL")
        assert set(r["demo_actual"][sym]["missing"]) == {"spread_typical_pips", "spread_rollover_pips", "commission_usd", "commission_basis", "leverage"}
        assert r["research"][sym]["status"] == "READY_CONSERVATIVE"


def test_evidence_hashes_recorded_and_current():
    rep = json.load(open(os.path.join(ROOT, "outputs", "er2", "demo_import_report.json")))
    for f, h in rep["screenshots_sha256"].items():
        assert hashlib.sha256(open(os.path.join(ROOT, f), "rb").read()).hexdigest() == h
    assert rep["derived_checks_all_ok"] and len(rep["screenshots_sha256"]) == 15


def test_prior_strategy_files_unchanged():
    ck = open(os.path.join(ROOT, "outputs", "CHECKPOINT_EXECUTION_READINESS_SHA256.txt")).read()
    sdir = os.path.join(ROOT, "src", "fxlab", "strategies")
    for f in os.listdir(sdir):
        if f.endswith(".py"):
            h = hashlib.sha256(open(os.path.join(sdir, f), "rb").read()).hexdigest()
            assert f"{h} *src/fxlab/strategies/{f}" in ck, f


def test_simulated_spec_export_file_imports(tmp_path):
    """A file in the exact layout TRILLZZ_SpecExport.mq5 writes (SYNTHETIC values, GBP account) imports and validates."""
    src = "server=Example-Demo; company=Example; terminal_build=5000; exporter=TRILLZZ_SpecExport v1.00"
    rows = ["category,symbol,field,value,unit,source,captured_utc,note",
            f'C_OWNER_DEMO,*,account_trade_mode,"DEMO","","{src}",2026-11-24T00:00:00Z,"ACCOUNT_TRADE_MODE"',
            f'C_OWNER_DEMO,*,account_currency,"GBP","","{src}",2026-11-24T00:00:00Z,""',
            f'C_OWNER_DEMO,*,leverage,"100","x","{src}",2026-11-24T00:00:00Z,""',
            f'C_OWNER_DEMO,EURUSD,tick_size,"0.00001000","price","{src}",2026-11-24T00:00:00Z,""',
            f'C_OWNER_DEMO,EURUSD,contract_size,"100000.00","units/lot","{src}",2026-11-24T00:00:00Z,""',
            f'C_OWNER_DEMO,EURUSD,tick_value_usd_per_lot,"0.790000","account ccy","{src}",2026-11-24T00:00:00Z,""',
            f'C_OWNER_DEMO,EURUSD,commission_usd,"UNKNOWN","USD","{src}",2026-11-24T00:00:00Z,"not a symbol property"']
    p = tmp_path / "TRILLZZ_spec_export_Example-Demo_1.csv"; p.write_text("\n".join(rows) + "\n", encoding="utf-8")
    s = V2.load_csv(str(p))
    assert not [i for i in V2.validate(s) if i["level"] == "ERROR"]          # GBP tick value not flagged
    assert V2.resolve(s, "EURUSD", "leverage", "demo_actual") == (100, "C_OWNER_DEMO")
    with pytest.raises(V2.UnknownSpec):
        V2.resolve(s, "EURUSD", "commission_usd", "demo_actual")
