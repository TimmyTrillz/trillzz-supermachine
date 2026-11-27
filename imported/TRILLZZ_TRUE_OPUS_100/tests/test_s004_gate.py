"""Batch 6 (S004) tests: end-date guard, event-day calendar, gate seal, gate integrity and stop rule."""
import json
import os
import shutil
import sys
from datetime import date

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
S4 = os.path.join(ROOT, "outputs", "s004")


def test_guard_refuses_unbounded_or_protected_requests():
    from s004_equity_sources import guard_url, SAMPLES
    for bad in ("https://data-api.ecb.europa.eu/service/data/FM/M.U2.EUR.DS.EI.DJES50I.HSTA?lastNObservations=1&format=csvdata",
                "https://fred.stlouisfed.org/graph/fredgraph.csv?id=SP500",
                "https://fred.stlouisfed.org/graph/fredgraph.csv?id=SP500&cosd=2024-01-01&coed=2025-01-02",
                "https://data-api.ecb.europa.eu/service/data/FM/M.U2.EUR.DS.EI.DJES50I.HSTA?startPeriod=2024-01&endPeriod=2025-01"):
        with pytest.raises(ValueError):
            guard_url(bad)
    for s in SAMPLES:
        assert guard_url(s[2])


def test_equity_manifest_has_nothing_after_2024():
    for line in open(os.path.join(ROOT, "external_data", "raw", "equity", "EQUITY_MANIFEST.jsonl")):
        r = json.loads(line)
        assert r["last_date"] <= "2024-12-31"


def test_event_days_handle_weekends_and_uk_holidays():
    from s004_power_gate import event_days
    d = event_days()
    assert len(d) == 24
    assert date(2024, 3, 28) in d and date(2024, 3, 29) not in d        # Good Friday
    assert date(2023, 12, 29) in d                                       # 31 Dec 2023 = Sunday
    assert date(2023, 9, 29) in d and all(x.weekday() < 5 for x in d)
    assert event_days(hol=set())[d.index(date(2024, 3, 28))] == date(2024, 3, 29)


def test_fix_window_is_broker_17_in_both_seasons():
    from fxlab.tz import london, to_utc
    from datetime import datetime
    for t in (datetime(2024, 1, 31, 17, 0), datetime(2024, 7, 31, 17, 0), datetime(2024, 3, 28, 17, 0), datetime(2023, 10, 31, 17, 0)):
        assert london(to_utc(t)).hour == 15


def test_gate_refuses_modified_preregistration(tmp_path, monkeypatch):
    import s004_power_gate as G
    p = tmp_path / "pre.md"; shutil.copy(G.PREREG, p)
    monkeypatch.setattr(G, "PREREG", str(p))
    assert G.check_seal()
    p.write_text(p.read_text(encoding="utf-8") + "\nQ1 >= 20\n", encoding="utf-8")
    with pytest.raises(SystemExit):
        G.check_seal()


def test_gate_json_has_no_signal_times_return_quantities():
    txt = open(os.path.join(S4, "s004_power_gate.json")).read().lower()
    for bad in ("beta", "coef", "signal_return", "strategy_return", "pnl", "profit", "t_stat", "hit_rate"):
        assert bad not in txt


def test_gate_decision_and_stop_rule():
    g = json.load(open(os.path.join(S4, "s004_power_gate.json")))
    assert g["independent_month_ends"] == 24 and not g["Q1_pass"]
    assert g["Q3_equity_daily_blocks"] == {"USD": True, "EUR": False, "GBP": False, "AUD": False, "NZD": False}
    assert g["GATE_PASS"] is False and set(g["failed_conditions"]) == {"Q1", "Q3"}
    res = open(os.path.join(ROOT, "outputs", "S004_EVENT_RESULTS.csv")).read()
    assert "GATE_FAILED_NOT_RUN" in res
    assert "NO HYPOTHESIS FROZEN" in open(os.path.join(ROOT, "outputs", "S004_FROZEN_REGISTER.md"), encoding="utf-8").read()
    # the only S004 strategy file is the Batch-1 BLOCKED stub, byte-identical to the Batch-1 checkpoint
    import hashlib
    sdir = os.path.join(ROOT, "src", "fxlab", "strategies")
    assert [f for f in os.listdir(sdir) if f.startswith("s004")] == ["s004_month_end_hedging.py"]
    h = hashlib.sha256(open(os.path.join(sdir, "s004_month_end_hedging.py"), "rb").read()).hexdigest()
    assert h in open(os.path.join(ROOT, "outputs", "CHECKPOINT_BATCH1_SHA256.txt")).read()
    from fxlab.strategies import s004_month_end_hedging as S
    assert S.SPEC["status"] == "BLOCKED_DATA"
    with pytest.raises(NotImplementedError):
        S.generate(None, None)


def test_months_needed_and_mde():
    import s004_power_gate as G
    assert G.months_needed(10.0, 5.0, 4.0) is None                   # cost >= ceiling: no sample size helps
    n = G.months_needed(12.0, 2.0, 10.0)
    assert G.mde(12.0, n) + 2.0 <= 10.0 < G.mde(12.0, n - 1) + 2.0
