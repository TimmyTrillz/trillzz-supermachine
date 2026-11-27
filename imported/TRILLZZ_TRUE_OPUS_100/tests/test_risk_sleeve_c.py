import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

import pytest

from fxlab import risk_controller as rc
from fxlab import risk_policies as rp

SPEC = dict(contract=100000, vol_min=0.01, vol_max=100, vol_step=0.01, stops_level_pips=0, spread_pips=1.0,
            slip_pips=0.3, commission_usd=7.0, basis_code=1, leverage=100, trade_enabled=True)


def state(**kw):
    s = dict(open_planned_risk=0.0, open_notional=0.0, day_pnl=0.0, total_pnl=0.0, free_margin=5000.0, open_positions=0)
    s.update(kw)
    return s


def test_seal_verifies():
    assert len(rp.verify_sleeve_c_seal()) == 64


def test_p0_unchanged():
    p = rp.get_policy("P0")
    assert (p["per_trade"], p["aggregate"], p["daily"], p["overall"], p["notional_cap"]) == (12.5, 25, 50, 150, 1000)


def test_sleeve_c_limits_match_preregistration():
    c = rp.get_policy("SLEEVE_C")
    assert (c["per_trade"], c["aggregate"], c["daily"], c["overall"], c["notional_cap"]) == (50, 150, 100, 300, 5000)
    assert c["max_open_positions"] == 3 and c["min_reward_risk"] == 3.0 and c["default_reward_risk"] == 4.0
    assert c["min_hold_bars"] == 480


def test_monthly_trade_accepted_under_c_rejected_under_p0():
    c, p0 = rp.get_policy("SLEEVE_C"), rp.get_policy("P0")
    # 450-pip stop at 0.01 lot = $45 + ~$0.30 cost -> fits $50; 4R target; 20-day hold; EURUSD notional ~$1,080
    code, risk = rp.check_policy_order(0.01, 450, 1800, 20 * 96, 1.08, SPEC, state(), c)
    assert code == rc.OK and 45 < risk <= 50
    code, _ = rp.check_policy_order(0.01, 450, 1800, 20 * 96, 1.08, SPEC, state(), p0)
    assert code == rc.REJECT_RISK_PER_TRADE


def test_reward_risk_floor():
    c = rp.get_policy("SLEEVE_C")
    code, _ = rp.check_policy_order(0.01, 400, 1000, 960, 1.08, SPEC, state(), c)   # 2.5R
    assert code == rp.REJECT_REWARD_RISK
    code, _ = rp.check_policy_order(0.01, 400, 1200, 960, 1.08, SPEC, state(), c)   # exactly 3R
    assert code == rc.OK
    assert rp.default_target_pips(400, c) == 1600


def test_max_positions_and_aggregate():
    c = rp.get_policy("SLEEVE_C")
    code, _ = rp.check_policy_order(0.01, 300, 1200, 960, 1.08, SPEC, state(open_positions=3), c)
    assert code == rp.REJECT_MAX_POSITIONS
    code, _ = rp.check_policy_order(0.01, 450, 1800, 960, 1.08, SPEC, state(open_positions=2, open_planned_risk=110.0), c)
    assert code == rc.REJECT_AGGREGATE_RISK


def test_hold_too_short_for_sleeve():
    c = rp.get_policy("SLEEVE_C")
    code, _ = rp.check_policy_order(0.01, 300, 1200, 4 * 96, 1.08, SPEC, state(), c)
    assert code == rp.REJECT_HOLD_TOO_SHORT


def test_daily_and_overall_limits():
    c = rp.get_policy("SLEEVE_C")
    code, _ = rp.check_policy_order(0.01, 450, 1800, 960, 1.08, SPEC, state(day_pnl=-60.0), c)
    assert code == rc.REJECT_DAILY_LIMIT
    code, _ = rp.check_policy_order(0.01, 450, 1800, 960, 1.08, SPEC, state(total_pnl=-260.0), c)
    assert code == rc.REJECT_OVERALL_LIMIT


def test_tampered_seal_refused(tmp_path, monkeypatch):
    fake = tmp_path / "pre.md"
    fake.write_text("edited limits")
    monkeypatch.setattr(rp, "SLEEVE_C_PRE", str(fake))
    with pytest.raises(RuntimeError):
        rp.get_policy("SLEEVE_C")
