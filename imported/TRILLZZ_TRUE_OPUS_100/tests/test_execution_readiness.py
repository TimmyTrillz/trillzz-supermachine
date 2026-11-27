"""Deterministic tests for the broker-specification import/validation tool and the execution-readiness checks.
Synthetic fixtures below are TEST DATA ONLY (labelled 'SYNTHETIC TEST FIXTURE'); they are not broker evidence."""
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from fxlab import broker_spec as B          # noqa: E402
from fxlab import execution_readiness as X  # noqa: E402

SPECS = os.path.join(ROOT, "config", "broker_specs")
FIX = "SYNTHETIC TEST FIXTURE"


def project_specs():
    s = B.SpecSet()
    for f in ("A_official_fundednext.csv", "C_third_party_spreads.csv", "D_conservative_assumptions.csv", "B_actual_server_TEMPLATE.csv"):
        B.load_csv(os.path.join(SPECS, f), s)
    return s


# ---------------- import and validation
def test_evidence_categories_need_source_and_time():
    s = B.SpecSet()
    with pytest.raises(B.SpecError):
        s.add("B_SERVER", "EURUSD", "min_volume", "0.01")
    with pytest.raises(B.SpecError):
        s.add("A_OFFICIAL", "EURUSD", "leverage", "100", source="url")
    s.add("D_ASSUMPTION", "EURUSD", "min_volume", "0.01")       # assumptions need no source


def test_rejects_unknown_category_symbol_field_and_bad_enums():
    s = B.SpecSet()
    for args in (("E_GUESS", "EURUSD", "min_volume", "0.01"), ("D_ASSUMPTION", "USDJPY", "min_volume", "0.01"),
                 ("D_ASSUMPTION", "EURUSD", "lot_magic", "1"), ("D_ASSUMPTION", "EURUSD", "swap_triple_day", "Funday"),
                 ("D_ASSUMPTION", "EURUSD", "digits", "5.5")):
        with pytest.raises((B.SpecError, ValueError)):
            s.add(*args)


def test_template_rows_are_ignored_and_project_files_validate():
    s = project_specs()
    r = B.report(s)
    assert "ERROR" not in r["issue_counts"]
    assert not any(x["category"] == "B_SERVER" for x in s.records)            # template adds nothing
    assert r["issue_counts"]["MISSING_ACTUAL"] == 4 * sum(1 for v in B.FIELDS.values() if v[3])
    assert len(r["sources"]) == 4 and all(len(h) == 64 for _, h in s.sources)


def test_actual_mode_never_substitutes_assumptions():
    s = project_specs()
    for f in ("min_volume", "spread_typical_pips", "leverage", "swap_long"):
        with pytest.raises(B.UnknownSpec):
            B.resolve(s, "EURUSD", f, "actual")
    sp = X.build_spec(s, "EURUSD", "actual")
    assert sp.values == {} and set(sp.missing) == set(X.NEEDED)
    assert X.round_trip_cost(sp, 0.01)["status"] == "BLOCKED_UNKNOWN"
    assert X.min_lot_feasibility(sp, 50)["status"] == "BLOCKED_UNKNOWN"


def test_conservative_mode_takes_most_adverse_not_most_favourable():
    s = project_specs()
    assert B.resolve(s, "EURUSD", "spread_typical_pips", "conservative")[:2] == (1.0, "D_ASSUMPTION")   # C says 0.30
    assert B.resolve(s, "EURUSD", "leverage", "conservative")[:2] == (30, "D_ASSUMPTION")              # A says 100
    assert B.resolve(s, "EURUSD", "commission_basis", "conservative")[0] == "per_side_per_lot"
    assert B.resolve(s, "EURUSD", "leverage", "research")[:2] == (100, "A_OFFICIAL")                  # evidence-first


def test_server_value_wins_in_every_mode_and_conflicts_are_reported():
    s = project_specs()
    s.add("B_SERVER", "EURUSD", "leverage", "50", source=FIX, captured_utc="2026-11-21T00:00:00Z")
    for m in ("actual", "research", "conservative"):
        assert B.resolve(s, "EURUSD", "leverage", m)[:2] == (50, "B_SERVER")
    conf = [i for i in B.validate(s) if i["level"] == "CONFLICT" and i["symbol"] == "EURUSD" and i["field"] == "leverage"]
    assert conf and "A_OFFICIAL" in conf[0]["message"] and "B_SERVER" in conf[0]["message"]


MT5_TEXT = """Spread\t7
Digits\t5
Stops level\t0
Contract size\t100000
Margin currency\tEUR
Tick size\t0.00001
Tick value\t1
Swap type\tIn points
Swap long\t-8.5
Swap short\t2.1
3-days swap\tWednesday
Volume min\t0.01
Volume max\t100
Volume step\t0.01
Execution\tMarket
Trade\tFull access
Some unmapped label\tx"""


def test_mt5_specification_text_import():
    with pytest.raises(B.SpecError):
        B.parse_mt_spec_text(MT5_TEXT, "EURUSD", "D_ASSUMPTION", FIX, "2026-11-21")
    s, unmapped = B.parse_mt_spec_text(MT5_TEXT, "EURUSD", "C_THIRD", FIX, "2026-11-21T00:00:00Z")
    g = lambda f: B.resolve(s, "EURUSD", f, "research")[0]
    assert g("min_volume") == 0.01 and g("contract_size") == 100000 and g("swap_triple_day") == "Wednesday"
    assert g("swap_unit") == "points" and g("spread_typical_pips") == pytest.approx(0.7) and g("execution_mode") == "market"
    assert g("trade_mode") == "full" and "some unmapped label" in unmapped
    assert not [i for i in B.validate(s) if i["level"] == "ERROR"]


def test_tick_value_inconsistency_detected():
    s = B.SpecSet()
    for f, v in (("contract_size", 100000), ("tick_size", 0.00001), ("tick_value_usd_per_lot", 10), ("digits", 5)):
        s.add("C_THIRD", "GBPUSD", f, v, source=FIX, captured_utc="2026-11-21")
    assert any(i["level"] == "ERROR" and i["field"] == "tick_value_usd_per_lot" for i in B.validate(s))


# ---------------- execution checks (conservative project spec)
def cons(sym="EURUSD"):
    return X.build_spec(project_specs(), sym, "conservative")


def test_costs_and_min_lot():
    sp = cons()
    assert X.commission_round_trip(sp, 0.01) == pytest.approx(0.14)
    rt = X.round_trip_cost(sp, 0.01)
    assert rt["usd"] == pytest.approx((1.0 + 2 * 0.5) * 0.1 + 0.14)
    f = X.min_lot_feasibility(sp, 100)
    assert f["status"] == "OK" and f["max_stop_pips_at_min_lot"] == pytest.approx((12.5 - 0.34) / 0.1)
    assert X.min_lot_feasibility(sp, 125)["status"] == "INFEASIBLE"
    assert X.min_lot_feasibility(sp, 2)["status"] == "INFEASIBLE"           # below the 3-pip stop level
    assert X.round_trip_cost(sp, 0.01, rollover=True)["usd"] > rt["usd"]


def test_swap_schedule_triple_day_and_weekend():
    sp = cons()
    w = X.swap_cost(sp, 0.01, "long", "Monday", 7)
    assert w["charges"] == 7 and w["usd"] == pytest.approx(-0.5 * 7 * 0.1)   # Mon+Tue+Wed(x3)+Thu+Fri
    assert X.swap_cost(sp, 0.01, "short", "Friday", 3)["charges"] == 1
    assert X.swap_cost(sp, 0.01, "long", "Wednesday", 1)["charges"] == 3


def test_gap_through_stop_breaches():
    sp = cons()
    g = X.gap_through_stop(sp, 0.01, 100, 50)
    assert g["realised_loss_usd"] == pytest.approx(150 * 0.1 + 0.34) and g["breaches"] == ["per_trade_12.50"]
    big = X.gap_through_stop(sp, 0.05, 40, 700)
    assert set(big["breaches"]) == {"per_trade_12.50", "daily_50", "overall_150"}


def test_floating_drawdown_breach_index_and_prior_drawdown():
    sp = cons()
    path = [0, -30, -100, -300, -200]
    r = X.floating_path(sp, 0.1, path)          # 0.1 lot: $1/pip; cost 3.40 -> -33.4, -103.4 (daily), -303.4 (overall)
    assert r["first_breach_index"] == {"daily_50": 2, "overall_150": 3}
    assert r["worst_floating_usd"] == pytest.approx(-303.4)
    r2 = X.floating_path(sp, 0.01, [-200], start_equity_drawdown=140)       # $150 overall counts prior losses
    assert r2["first_breach_index"].get("overall_150") == 0


def test_margin_notional_and_aggregate():
    sp = cons()
    m = X.margin_and_notional(sp, 0.01, 1.08)
    assert m["notional_usd"] == pytest.approx(1080) and not m["fits_P0"] and m["fits_P1"] and m["margin_usd"] == pytest.approx(36)
    assert X.aggregate_risk([12.5, 12.5])["status"] == "OK" and X.aggregate_risk([12.5, 12.5, 0.01])["status"] == "EXCEEDS_25"


def test_limits_baseline_unchanged():
    assert (X.LIMITS.per_trade, X.LIMITS.aggregate, X.LIMITS.daily, X.LIMITS.overall, X.LIMITS.p0_notional, X.LIMITS.p1_notional) == (12.5, 25, 50, 150, 1000, 5000)


def test_tool_is_read_only_and_offline():
    for mod in ("broker_spec.py", "execution_readiness.py"):
        src = open(os.path.join(ROOT, "src", "fxlab", mod), encoding="utf-8").read()
        for bad in ("urllib", "socket", "requests", "http.client", "MetaTrader5", "subprocess"):
            assert f"import {bad}" not in src and f"from {bad}" not in src


def test_cli_mt_text_roundtrip_and_no_overwrite(tmp_path):
    import import_broker_spec as CLI
    t = tmp_path / "spec.txt"; t.write_text(MT5_TEXT, encoding="utf-8")
    out = tmp_path / "C_demo_EURUSD.csv"
    assert CLI.main(["mt-text", str(t), "--symbol", "EURUSD", "--category", "C_THIRD", "--source", FIX, "--captured", "2026-11-21T00:00:00Z", "--out", str(out)]) == 0
    s = B.load_csv(str(out))
    assert B.resolve(s, "EURUSD", "min_volume", "research")[:2] == (0.01, "C_THIRD")
    with pytest.raises(B.UnknownSpec):
        B.resolve(s, "EURUSD", "min_volume", "actual")        # a demo/third-party server never counts as FundedNext actual
    with pytest.raises(SystemExit):
        CLI.main(["mt-text", str(t), "--symbol", "EURUSD", "--category", "C_THIRD", "--source", FIX, "--captured", "x", "--out", str(out)])
    assert CLI.main(["validate", str(out)]) == 0
