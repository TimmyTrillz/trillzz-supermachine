"""Hand-calculated conversion tests (USDJPY, EURGBP, GBPUSD, EURUSD) and fail-closed rules. Rates below are SYNTHETIC
historical test values (not market observations)."""
import os
import sys
from datetime import datetime, timedelta

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from fxlab import currency as C   # noqa: E402

T = datetime(2020, 6, 1, 12, 0)
RATES = C.RateTable({"GBPUSD": [(T - timedelta(minutes=15), 1.2500)], "USDJPY": [(T - timedelta(minutes=15), 108.00)],
                     "EURUSD": [(T - timedelta(minutes=15), 1.1000)], "EURGBP": [(T - timedelta(minutes=15), 0.8800)]})


def test_pip_sizes_and_quote_pnl():
    assert C.pip_size("USDJPY") == 0.01 and C.pip_size("EURUSD") == 0.0001 and C.pip_size("EURGBP") == 0.0001
    assert C.pnl_quote("USDJPY", 1, 108.000, 108.500, 0.01) == pytest.approx(500.0)          # 50 pips * 10 JPY
    assert C.pnl_quote("EURGBP", -1, 0.88000, 0.87500, 0.01) == pytest.approx(5.0)          # GBP


def test_eurusd_usd_to_gbp_account():
    r = C.trade_pnl("EURUSD", 1, 1.10000, 1.10500, 0.01, T, RATES, "GBP")
    assert r["pnl_quote"] == pytest.approx(5.0) and r["pnl_usd"] == pytest.approx(5.0)
    assert r["pnl_account"] == pytest.approx(5.0 / 1.25)                                     # GBP 4.00


def test_gbpusd_uses_own_close_for_gbp():
    r = C.trade_pnl("GBPUSD", 1, 1.25000, 1.26000, 0.01, T, RATES, "GBP")
    assert r["pnl_usd"] == pytest.approx(10.0)
    assert r["pnl_account"] == pytest.approx(10.0 / 1.26)                                    # MT5 convention: own close


def test_usdjpy_jpy_to_usd_and_gbp():
    r = C.trade_pnl("USDJPY", 1, 108.000, 108.540, 0.01, T, RATES, "GBP")
    assert r["pnl_quote"] == pytest.approx(540.0)                                            # JPY
    assert r["pnl_usd"] == pytest.approx(540.0 / 108.54)                                     # own close (base = USD)
    assert r["pnl_account"] == pytest.approx(540.0 / 108.54 / 1.25)                          # same JPY->USD step, then GBP (GBPUSD)
    assert r["pnl_account"] == pytest.approx(r["pnl_usd"] / 1.25)                            # GBP figure consistent with USD figure


def test_eurgbp_gbp_to_usd_and_account():
    r = C.trade_pnl("EURGBP", 1, 0.88000, 0.88500, 0.01, T, RATES, "GBP")
    assert r["pnl_quote"] == pytest.approx(5.0) and r["pnl_account"] == pytest.approx(5.0)
    assert r["pnl_usd"] == pytest.approx(5.0 * 1.25)


def test_usd_limits_never_read_as_gbp():
    gbp_limit = C.limit_in_account_ccy("per_trade", "GBP", T, RATES)
    assert gbp_limit == pytest.approx(12.50 / 1.25) and gbp_limit != 12.50                 # $12.50 = GBP 10.00 here
    assert C.usd_risk_ok(12.49) and not C.usd_risk_ok(12.51)
    loss_gbp = 11.0                                                                          # GBP loss
    loss_usd = C.convert(loss_gbp, "GBP", "USD", T, RATES)
    assert loss_usd == pytest.approx(13.75) and not C.usd_risk_ok(loss_usd)                  # breaches although 11 < 12.5


def test_fail_closed_missing_future_and_stale_rates():
    with pytest.raises(C.MissingConversion):
        C.convert(10, "CHF", "GBP", T, RATES)                                               # no USDCHF in table
    future = C.RateTable({"GBPUSD": [(T + timedelta(minutes=1), 1.25)]})
    with pytest.raises(C.MissingConversion):
        C.convert(10, "USD", "GBP", T, future)                                              # rate after trade time refused
    stale = C.RateTable({"GBPUSD": [(T - timedelta(days=3), 1.25)]})
    with pytest.raises(C.MissingConversion):
        C.convert(10, "USD", "GBP", T, stale)
