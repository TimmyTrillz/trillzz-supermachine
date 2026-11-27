"""v12 tests: HistData time-zone conventions, embargo, carry supersession banners, weekend power gate integrity."""
import csv
import hashlib
import json
import os
import shutil
import sys
from datetime import datetime

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from fxlab import ticks as T  # noqa: E402

V12 = os.path.join(ROOT, "outputs", "v12")


# ---------- time-zone conventions
def test_march_mismatch_week_conventions():
    raw = datetime(2024, 3, 17, 16, 0)                    # Sunday reopen stamp in a US-summer / EU-winter week
    assert T.eu_dst_to_utc(raw) == datetime(2024, 3, 17, 21, 0)     # = 17:00 New York (EDT): the normal open
    assert T.ny_local_to_utc(raw) == datetime(2024, 3, 17, 20, 0)   # v11 reading: one hour early ("Sunday ticks")
    assert T.histdata_v12_to_utc(raw) == T.eu_dst_to_utc(raw)


def test_oct_nov_mismatch_week_conventions():
    raw = datetime(2023, 11, 3, 15, 59)                   # Friday close stamp, EU already on winter time, US still summer
    assert T.histdata_v12_to_utc(raw) == datetime(2023, 11, 3, 20, 59)
    assert T.ny_local_to_utc(raw) == datetime(2023, 11, 3, 19, 59)


def test_non_mismatch_weeks_identical_except_est_fixed():
    for raw, utc in ((datetime(2024, 1, 7, 17, 0), datetime(2024, 1, 7, 22, 0)), (datetime(2024, 7, 7, 17, 0), datetime(2024, 7, 7, 21, 0))):
        assert T.eu_dst_to_utc(raw) == T.ny_local_to_utc(raw) == utc
    line = "20240707 170000000,1.08000,1.08010,0"
    assert T.parse_line(line, "EST_FIXED")[0] == datetime(2024, 7, 7, 22, 0)


def test_2018_era_uses_ny_local():
    raw = datetime(2018, 3, 11, 17, 0)                    # March 2018 mismatch Sunday: raw open 17:00 (session edges)
    assert T.histdata_v12_to_utc(raw) == datetime(2018, 3, 11, 21, 0)


def test_unknown_convention_refused():
    with pytest.raises(ValueError):
        T.parse_line("20240707 170000000,1.08000,1.08010,0", "GUESS")


def test_default_convention_unchanged_for_v11_reproduction():
    assert T.parse_line("20240317 160000000,1.08000,1.08010,0")[0] == datetime(2024, 3, 17, 20, 0)


def test_embargo_dec_2024_still_refused_under_v12():
    from histdata_download import guard
    late_dec = T.histdata_v12_to_utc(datetime(2024, 12, 31, 19, 30))
    assert late_dec >= T.EMBARGO_UTC                      # Dec-2024 file could hold 2025 ticks -> must stay refused
    with pytest.raises(ValueError):
        guard("EURUSD", 202412)
    guard("EURUSD", 202410)


# ---------- audit outputs
def test_audit_eu_dst_explains_every_day():
    s = json.load(open(os.path.join(V12, "tz_audit_summary.json")))
    by = s["by_day_type"]
    assert all(v["EU_DST"] == v["days"] for v in by.values())
    assert by["mismatch_US_summer_EU_winter"]["days"] >= 50 and by["mismatch_US_summer_EU_winter"]["NY_LOCAL"] == 0
    assert by["both_summer"]["EST_FIXED"] == 0
    assert s["min_decisiveness_ratio"] >= 3


def test_missing_register_keeps_feb_may_2023_and_source_stamps():
    rows = list(csv.DictReader(open(os.path.join(V12, "HISTDATA_MISSING_INTERVALS.csv"))))
    months = {r["file_month"] for r in rows}
    assert {"202302", "202305"} <= months
    for r in rows[:50]:
        assert len(r["last_tick_before_gap_source_stamp"]) == 18 and r["utc_before_HISTDATA_V12"]
        assert r["status"].startswith("MISSING_IN_HISTDATA")


def test_manifest_has_no_month_after_nov_2024():
    for line in open(os.path.join(ROOT, "external_data", "raw_ticks", "HISTDATA_MANIFEST.jsonl")):
        assert json.loads(line)["month"] <= 202411


# ---------- batch-5 closure
def test_superseded_banners_and_archived_originals():
    from supersede_v12 import TARGETS, MARK
    reg = open(os.path.join(ROOT, "outputs", "archive_superseded_v12", "SUPERSEDED_ORIGINALS_SHA256.txt")).read()
    for name in TARGETS:
        assert MARK in open(os.path.join(ROOT, "outputs", name), encoding="utf-8").read()
        a = os.path.join(ROOT, "outputs", "archive_superseded_v12", name)
        h = hashlib.sha256(open(a, "rb").read()).hexdigest()
        assert f"{h}  {name}" in reg
        assert MARK not in open(a, encoding="utf-8").read()
    v10 = open(os.path.join(ROOT, "outputs", "CHECKPOINT_V10_SHA256.txt")).read()
    for name in ("CARRY_VISUAL_DASHBOARD.html", "CARRY_FINAL_VERDICT.md"):
        h = hashlib.sha256(open(os.path.join(ROOT, "outputs", "archive_superseded_v12", name), "rb").read()).hexdigest()
        assert h in v10                                   # archived bytes are the original v10 deliverables


def test_supersede_is_idempotent(tmp_path):
    import supersede_v12 as S
    out, arch = tmp_path / "o", tmp_path / "a"
    out.mkdir()
    (out / "CARRY_VISUAL_DASHBOARD.html").write_text("<html><body><main><p>-$414</p></main></body></html>", encoding="utf-8")
    for n in S.TARGETS[1:]:
        (out / n).write_text("# T\n\nworst -$414\n", encoding="utf-8")
    S.main(str(out), str(arch)); first = {n: (out / n).read_bytes() for n in S.TARGETS}
    S.main(str(out), str(arch))
    assert first == {n: (out / n).read_bytes() for n in S.TARGETS}
    assert (out / "CARRY_FINAL_VERDICT.md").read_text(encoding="utf-8").count(S.MARK) == 1


# ---------- weekend power gate
def test_gate_refuses_modified_preregistration(tmp_path, monkeypatch):
    import weekend_power_gate_v12 as G
    p = tmp_path / "prereg.md"
    shutil.copy(G.PREREG, p)
    monkeypatch.setattr(G, "PREREG", str(p))
    assert G.check_seal()
    p.write_text(p.read_text(encoding="utf-8") + "\nthreshold changed\n", encoding="utf-8")
    with pytest.raises(SystemExit):
        G.check_seal()


def test_gate_outputs_contain_no_signed_return_mean():
    txt = open(os.path.join(V12, "weekend_power_gate.json")).read().lower()
    for bad in ("mean_return", "mean_signed", "avg_return", "pnl", "profit", "net_edge_estimate", "hit_rate", "win_rate", "wins", "mean_reversal"):
        assert bad not in txt
    hdr = open(os.path.join(V12, "WEEKEND_EVENTS_UNSIGNED.csv")).readline()
    cols = hdr.strip().split(",")
    assert not any(c.startswith("r_") or "return" in c for c in cols)
    assert "abs_gap_pips" in cols and "gap_pips" not in cols      # only the UNSIGNED gap is written


def test_gate_decision_consistent_with_downloads():
    g = json.load(open(os.path.join(V12, "weekend_power_gate.json")))
    pr = g["designs"]["PRIMARY_large_gaps_ge10"]
    assert g["GATE_PASS"] == (pr["G1_pass"] and pr["G2_pass"] and g["G3_pass"] and pr["G5_pass"])
    months = {json.loads(l)["month"] for l in open(os.path.join(ROOT, "external_data", "raw_ticks", "HISTDATA_MANIFEST.jsonl"))}
    v11 = {201803, 201903, 202003, 202103, 202203, 202302, 202305, 202308, 202311, 202402, 202405, 202408, 202411}
    audit = {202303, 202310, 202403, 202410}
    if not g["GATE_PASS"]:
        assert months <= v11 | audit                      # failed gate -> no coverage extension was downloaded
        assert not os.path.exists(os.path.join(V12, "WEEKEND_H1_FROZEN_REGISTER.md"))


def test_mde_formula():
    import weekend_power_gate_v12 as G
    assert abs(G.mde(15.0, 100) - 3.34 * 1.5) < 1e-9
