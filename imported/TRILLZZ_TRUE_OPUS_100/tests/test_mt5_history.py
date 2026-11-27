"""Tests for the MT5 terminal run, history export and next gates (read-only evidence; no orders)."""
import csv
import glob
import hashlib
import json
import os
import shutil
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
MT5 = os.path.join(ROOT, "outputs", "mt5")
RUNS = os.path.join(ROOT, "external_data", "mt5_demo", "terminal_runs")
HIST = os.path.join(ROOT, "external_data", "mt5_demo", "hist")


def test_terminal_parity_all_53_pass():
    rows = list(csv.DictReader(open(os.path.join(RUNS, "TRILLZZ_risk_tests_result.csv"))))
    assert len(rows) == 53 and all(r["result"] == "PASS" for r in rows)
    v = json.load(open(os.path.join(ROOT, "outputs", "er2", "test_vectors.json")))
    assert len(rows) == len(v["order"]) + len(v["gap"]) + len(v["swap"]) + len(v["maxlot"])


def test_terminal_spec_matches_screenshots_and_no_credentials():
    rows = list(csv.DictReader(open(os.path.join(ROOT, "outputs", "MT5_DEMO_SERVER_SPECIFICATIONS.csv"))))
    comp = [r for r in rows if r["status"] in ("MATCH", "DIFFERS")]
    assert len(comp) == 64 and all(r["status"] == "MATCH" for r in comp)
    spec = open(glob.glob(os.path.join(RUNS, "TRILLZZ_spec_export_*.csv"))[0], encoding="utf-8").read().lower()
    for bad in ("login", "password", "investor"):
        assert bad not in spec
    import re
    assert not re.search(r"(?<![\d.])\d{8,12}(?![\d.])", spec.replace("1795535803", ""))   # no account-number-like integers
                                                                                          # (the only long integer allowed is the export timestamp)


def test_project_candles_are_metaquotes_demo_bars():
    ident = json.load(open(os.path.join(MT5, "project_vs_mt5_identity.json")))
    assert len(ident) == 8
    for v in ident.values():
        assert v["mt5_bars"] == v["project_bars_month"] == v["ohlc_identical"] == v["tick_volume_identical"] == v["spread_field_identical"]


def test_availability_bounded_to_2024():
    rows = list(csv.DictReader(open(os.path.join(ROOT, "outputs", "MT5_HISTORY_AVAILABILITY.csv"))))
    assert {int(r["year"]) for r in rows} == set(range(2010, 2025))
    for r in rows:
        for k in ("first_time_server", "last_time_server_capped_2024-12-31"):
            if r[k]:
                assert r[k][:4] <= "2024"


def test_manifest_and_quality():
    q = json.load(open(os.path.join(MT5, "history_quality.json")))
    assert q["files"] == 60
    for name, c in q["per_chunk"].items():
        assert c["rejected_post_cutoff"] == 0 and c["duplicates"] == 0 and c["ohlc_violations"] == 0 and c["non_increasing"] == 0
        assert c["last"] < "2025-01-01"
    man = list(csv.DictReader(open(os.path.join(MT5, "HISTORY_MANIFEST.csv"))))
    assert len(man) == 60 and sum(int(m["bars"]) for m in man) == 1487450
    if os.path.isdir(HIST) and glob.glob(os.path.join(HIST, "*_M15_*.csv")):           # raw chunks are local-only
        for m in man[:8]:
            assert hashlib.sha256(open(os.path.join(HIST, m["file"]), "rb").read()).hexdigest() == m["sha256"]


def test_clock_eu_dst_2015_onward_and_break_before():
    e = json.load(open(os.path.join(MT5, "weekend_edges_by_year.json")))
    for y in range(2015, 2025):
        top = max(e[str(y)]["fri_last"], key=e[str(y)]["fri_last"].get)
        assert top == "Fri 23:45"
    for y in (2010, 2011, 2012, 2013, 2014):
        assert max(e[str(y)]["fri_last"], key=e[str(y)]["fri_last"].get) != "Fri 23:45"
    p = json.load(open(os.path.join(MT5, "pilot_quality.json")))
    for v in p["clock_vs_histdata"].values():
        assert v["agree_with_EU_DST_UTC+2/+3"] == v["days"]


def test_gates_seal_and_all_fail():
    import mt5_next_gates as G
    tmp = os.path.join(ROOT, "outputs", "mt5", "_tmp_pre.md")
    shutil.copy(G.PRE, tmp)
    try:
        orig = G.PRE; G.PRE = tmp
        assert G.check_seal()
        open(tmp, "a", encoding="utf-8").write("\nthreshold 0.20\n")
        with pytest.raises(SystemExit):
            G.check_seal()
    finally:
        G.PRE = orig; os.remove(tmp)
    g = json.load(open(os.path.join(MT5, "next_gates.json")))
    assert not g["G1_weekend_reopen_regate"]["PASS"] and not g["G2_tokyo_fix"]["PASS"] and not g["G3_weekly_dollar_reversal"]["PASS"]
    g3 = g["G3_weekly_dollar_reversal"]
    assert g3["required_per_trade_sharpe"] > 0.15                                 # marginal fail kept as frozen
    txt = open(os.path.join(MT5, "next_gates.json")).read().lower()
    for bad in ("pnl", "profit", "strategy_return", "hit_rate", "mean_return"):
        assert bad not in txt


def test_no_strategy_files_added():
    ck = open(os.path.join(ROOT, "outputs", "CHECKPOINT_DEMO_IMPORT_SHA256.txt")).read()
    for f in os.listdir(os.path.join(ROOT, "src", "fxlab", "strategies")):
        if f.endswith(".py"):
            h = hashlib.sha256(open(os.path.join(ROOT, "src", "fxlab", "strategies", f), "rb").read()).hexdigest()
            assert f"{h} *src/fxlab/strategies/{f}" in ck
