"""Batch 7 tests: no new FX downloads, upper date bounds, FOMC clock evidence, power-reassessment integrity, S004 status."""
import json
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
B7 = os.path.join(ROOT, "outputs", "b7")


def test_no_2018_2022_fx_beyond_cached_march_files():
    months = {(json.loads(l)["pair"], json.loads(l)["month"]) for l in open(os.path.join(ROOT, "external_data", "raw_ticks", "HISTDATA_MANIFEST.jsonl"))}
    pre = {m for _, m in months if m < 202301}
    assert pre == {201803, 201903, 202003, 202103, 202203}
    inv = json.load(open(os.path.join(B7, "inventory.json")))
    assert inv["cached"] == inv["cached_hash_ok"] == 20 and inv["missing"] == 220


def test_every_equity_request_bounded():
    from s004_equity_sources import guard_url
    for line in open(os.path.join(ROOT, "external_data", "raw", "equity", "EQUITY_MANIFEST.jsonl")):
        r = json.loads(line)
        assert guard_url(r["url"]) and r["last_date"] <= "2024-12-31"


def test_fomc_clock_supports_era_rule():
    v = json.load(open(os.path.join(B7, "fomc_clock_test.json")))
    assert v["2018"] == {"NY_LOCAL (spike at raw 14:00)": 4}
    assert v["2019"] == {"EU_DST (spike at raw 13:00)": 4} and v["2021"] == {"EU_DST (spike at raw 13:00)": 4}
    assert "NY_LOCAL (spike at raw 14:00)" not in v["2022"]
    from datetime import datetime
    from fxlab.ticks import histdata_v12_to_utc
    assert histdata_v12_to_utc(datetime(2018, 3, 21, 14, 0)) == datetime(2018, 3, 21, 18, 0)   # FOMC 14:00 ET
    assert histdata_v12_to_utc(datetime(2019, 3, 20, 13, 0)) == datetime(2019, 3, 20, 18, 0)


def test_power_reassessment_integrity():
    r = json.load(open(os.path.join(B7, "s004_power_reassessment.json")))
    assert r["months"] == 84 and r["last_month"] == "2024-12" and r["Q3_still_failing"]
    assert 1 < r["effective_independent_pairs_per_month"] < 4                     # not four independent observations
    assert r["expected_panel_t_84m_approx"] < 3.34
    for p in r["per_pair"].values():
        assert p["share_months_abs_ge_10pct"] <= 0.05                              # 10% months are rare
    txt = open(os.path.join(B7, "s004_power_reassessment.json")).read().lower()
    for bad in ("strategy_return", "pnl", "realised", "hit_rate", "signal_x_return"):
        assert bad not in txt


def test_horizon_power_hourly_counts_aligned():
    h = json.load(open(os.path.join(B7, "horizon_power.json")))
    counts = [h[p]["1h (2023-24 candles, every hour)"]["obs"] for p in h]
    assert max(counts) - min(counts) < 50 and min(counts) > 12000
    for p in h:
        assert h[p]["1 week (H.10 1999-2022)"]["cost_over_sd"] < h[p]["1h (2023-24 candles, every hour)"]["cost_over_sd"]


def test_s004_still_blocked_and_unchanged():
    import hashlib
    p = os.path.join(ROOT, "src", "fxlab", "strategies", "s004_month_end_hedging.py")
    assert hashlib.sha256(open(p, "rb").read()).hexdigest() in open(os.path.join(ROOT, "outputs", "CHECKPOINT_BATCH1_SHA256.txt")).read()
    seal = open(os.path.join(ROOT, "outputs", "s004", "S004_GATE_SEAL_SHA256.txt")).read()
    h = hashlib.sha256(open(os.path.join(ROOT, "outputs", "s004", "S004_POWER_GATE_PREREGISTRATION.md"), "rb").read()).hexdigest()
    assert h in seal
    assert "remains BLOCKED_DATA" in open(os.path.join(ROOT, "outputs", "S004_DATA_AND_POWER_DECISION.md"), encoding="utf-8").read()
