"""Batch 8 tests: bounded requests, seal, power verdict logic, account arithmetic, no strategy created."""
import json
import os
import shutil
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
B8 = os.path.join(ROOT, "outputs", "b8")


def test_requests_bounded():
    from b8_value_data import bounded, REQUESTS
    for _, url, _p in REQUESTS:
        assert bounded(url)
    for bad in ("https://x/data?lastNObservations=1&endPeriod=2024", "https://x/data?startPeriod=2020", "https://x/data?endPeriod=2025-01"):
        with pytest.raises(ValueError):
            bounded(bad)


def test_saved_value_data_has_no_post_2024_dates():
    for line in open(os.path.join(ROOT, "external_data", "raw", "value", "VALUE_MANIFEST.jsonl")):
        r = json.loads(line)
        if r["status"] == "OK":
            assert r["last_date"] is None or r["last_date"][:4] <= "2024"


def test_power_seal_enforced(tmp_path, monkeypatch):
    import b8_value_power as P
    p = tmp_path / "pre.md"; shutil.copy(P.PREREG, p)
    monkeypatch.setattr(P, "PREREG", str(p))
    assert P.check_seal()
    p.write_text(p.read_text(encoding="utf-8") + "\nthreshold 1.5\n", encoding="utf-8")
    with pytest.raises(SystemExit):
        P.check_seal()


def test_power_verdict_consistent():
    r = json.load(open(os.path.join(B8, "value_power.json")))
    best = max([v["expected_t"] for v in r["model_A"]["primary_1999_2024_4ccy"].values()] +
               [v["expected_t"] for row in r["model_B"]["primary_1999_2024_4ccy"].values() for v in row.values()])
    assert best < r["thresholds"]["binding_t"] and r["verdict_power"] == "INSUFFICIENT EVIDENCE"
    assert 1 < r["m_eff"] < 2                               # four pairs are not four independent observations
    a = r["model_A"]["primary_1999_2024_4ccy"]
    assert a["24"]["expected_t"] < a["12"]["expected_t"]    # predictability horizon ~1 year: longer holds add noise
    txt = open(os.path.join(B8, "value_power.json")).read().lower()
    for bad in ("strategy_return", "pnl", "backtest", "signal_return"):
        assert bad not in txt


def test_account_arithmetic():
    import b8_value_account as A
    assert abs(A.p_hit(0.0001, 1.0, 1.0) - 1.0) < 1e-3 and A.p_hit(-1, 1, 1) == 1.0
    r = json.load(open(os.path.join(B8, "value_account.json")))
    for p in r["per_pair"].values():
        assert p["horizons"]["12"]["stop_room_pips_after_cost_and_swap"] < 0      # S3 swaps exceed $12.50 within a year
        assert p["horizons"]["3"]["P_stop_hit_before_horizon"] > 0.8
    assert r["phase1_target"]["minus_swap_S3_4_legs_usd_per_year"] < 0
    assert 0 <= r["P1_book"]["4_legs_same_direction_vs_USD"]["P_any_day_below_minus_50_in_1y_approx"] <= 1


def test_no_value_strategy_or_new_id_created():
    sdir = os.path.join(ROOT, "src", "fxlab", "strategies")
    ck = open(os.path.join(ROOT, "outputs", "CHECKPOINT_BATCH7_SHA256.txt")).read()
    import hashlib
    for f in os.listdir(sdir):
        if f.endswith(".py"):                               # every strategy file pre-dates batch 8, byte for byte
            h = hashlib.sha256(open(os.path.join(sdir, f), "rb").read()).hexdigest()
            assert f"{h} *src/fxlab/strategies/{f}" in ck, f
    gate = open(os.path.join(ROOT, "outputs", "VALUE_FINAL_GATE.md"), encoding="utf-8").read()
    assert "B. BLOCKED BY INSUFFICIENT POWER" in gate
