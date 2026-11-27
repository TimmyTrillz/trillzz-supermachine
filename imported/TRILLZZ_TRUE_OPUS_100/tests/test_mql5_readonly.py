"""Static safety checks on the MQL5 tooling (read-only, no order placement) and Python<->vector equivalence."""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from fxlab import risk_controller as R   # noqa: E402

MQL = glob.glob(os.path.join(ROOT, "mql5", "*.mq5")) + glob.glob(os.path.join(ROOT, "mql5", "*.mqh"))
FORBIDDEN = r"\b(OrderSend|OrderSendAsync|OrderModify|OrderDelete|OrderClose|PositionOpen|PositionClose|PositionModify|CTrade|CPositionInfo|TradeRequest|MqlTradeRequest|SendMail|SendNotification|SendFTP|WebRequest|ACCOUNT_LOGIN|ACCOUNT_NAME|AccountInfoString\(\s*ACCOUNT_NAME)\b|Trade\.mqh"


def test_no_order_or_network_or_credential_calls():
    assert len(MQL) >= 6
    for p in MQL:
        src = re.sub(r"//.*", "", open(p, encoding="utf-8").read())
        hits = re.findall(FORBIDDEN, src)
        assert not hits, (os.path.basename(p), hits)


def test_exporters_demo_only_and_history_hard_cutoff():
    for f in ("TRILLZZ_SpecExport.mq5", "TRILLZZ_AccountReport.mq5", "TRILLZZ_HistoryExport.mq5", "TRILLZZ_HistoryAvailability.mq5", "TRILLZZ_HistoryPilot.mq5"):
        src = open(os.path.join(ROOT, "mql5", f), encoding="utf-8").read()
        assert "ACCOUNT_TRADE_MODE_DEMO" in src and "return;" in src, f
        assert "script_show_inputs" not in src and "Alert(" not in src, f          # unattended startup runs
    for f in ("TRILLZZ_HistoryExport.mq5", "TRILLZZ_HistoryAvailability.mq5", "TRILLZZ_HistoryPilot.mq5"):
        h = open(os.path.join(ROOT, "mql5", f), encoding="utf-8").read()
        assert "const datetime HARD_CUTOFF = D'2024.12.31 23:59:59'" in h, f
        assert not re.search(r"input\s+datetime", h), f                            # no date input at all
        for call in re.findall(r"(?:CopyRates|CopyTime|Bars|CopyTicksRange)\([^;]*\)", h):
            assert "HARD_CUTOFF" in call or re.search(r"\b(b|to)\b", call), (f, call)   # upper bound = HARD_CUTOFF, b or to
        for line in h.splitlines():                                                     # every bound variable is capped
            if re.match(r"\s*datetime\s+b\s*=", line) or "b=(y>=2024)" in line or re.match(r"\s*datetime a=.*b=", line):
                assert "HARD_CUTOFF" in line or "YearEnd" in line or "-1" in line, (f, line)
    x = open(os.path.join(ROOT, "mql5", "TRILLZZ_HistoryExport.mq5"), encoding="utf-8").read()
    assert "r[k].time>HARD_CUTOFF" in x and "(y>=2024)?HARD_CUTOFF" in x and "FileIsExist(fn)" in x and ".part" in x
    s = open(os.path.join(ROOT, "mql5", "TRILLZZ_SpecExport.mq5"), encoding="utf-8").read()
    assert '"commission_usd","UNKNOWN"' in s and "tick_value_account_ccy_per_lot" not in s and "OrderCalcMargin" not in s


def test_outputs_only_in_own_subfolder():
    for f in ("TRILLZZ_SpecExport.mq5", "TRILLZZ_AccountReport.mq5", "TRILLZZ_RiskTests.mq5", "TRILLZZ_HistoryExport.mq5", "TRILLZZ_HistoryAvailability.mq5", "TRILLZZ_HistoryPilot.mq5"):
        src = open(os.path.join(ROOT, "mql5", f), encoding="utf-8").read()
        for m in re.findall(r'FileOpen\(\s*("[^"]*"|\w+)', src):
            if m.startswith('"'):
                assert m.startswith('"TRILLZZ_OPUS\\'), (f, m)
        assert "TRILLZZ_OPUS" in src, f


def test_python_reference_reproduces_vectors_and_header_is_current():
    v = json.load(open(os.path.join(ROOT, "outputs", "er2", "test_vectors.json")))
    for c in v["order"]:
        spec = {k: c[k] for k in ("contract", "vol_min", "vol_max", "vol_step", "stops_level_pips", "spread_pips", "slip_pips", "commission_usd", "basis_code", "leverage", "trade_enabled")}
        st = {k: c[k] for k in ("open_planned_risk", "open_notional", "day_pnl", "total_pnl", "free_margin")}
        lim = {k: c[k] for k in ("per_trade", "aggregate", "daily", "overall", "notional_cap")}
        code, risk = R.check_order(c["lots"], c["stop"], c["price"], spec, st, lim)
        assert code == c["exp_code"] and abs(risk - c["exp_risk"]) < 1e-9, c["name"]
    assert {c["exp_code"] for c in v["order"]} == set(range(13))           # every reason code exercised
    hdr = open(os.path.join(ROOT, "mql5", "TRILLZZ_TestVectors.mqh"), encoding="utf-8").read()
    assert f"ArrayResize(c,{len(v['order'])})" in hdr


def test_risk_controller_hand_calculations():
    assert R.round_trip_cost(1.0, 0.5, 7.0, 1, 100000, 0.01) == 0.34
    assert abs(R.planned_risk(50, 1.0, 0.5, 7.0, 1, 100000, 0.01) - 5.34) < 1e-12
    assert R.max_lots_for_risk(12.5, 50, 1.0, 0.5, 7.0, 1, 100000, 0.01, 0.01) == 0.02
    assert R.swap_charges(2, 1, 2) == 3 and R.swap_charges(4, 3, 2) == 1
