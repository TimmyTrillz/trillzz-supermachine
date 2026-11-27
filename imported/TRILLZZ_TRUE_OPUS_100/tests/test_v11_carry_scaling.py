"""Guards against the S019 scaling error found by the independent referee: equal-dollar research returns must never be
multiplied by a notional to obtain fixed-lot account dollars."""
import os
import sys
from datetime import date

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from fxlab.carry_accounting import fixed_lot_leg_usd, scale_percent_to_dollars, EQUAL_DOLLAR, FIXED_LOT
import carry_fixed_lot_v11 as FL
import carry_study_v10 as C10


def test_scaling_percent_returns_to_a_fixed_lot_account_is_refused():
    with pytest.raises(ValueError):
        scale_percent_to_dollars(0.01, 3463.16, FIXED_LOT)
    assert scale_percent_to_dollars(0.01, 1000.0, EQUAL_DOLLAR) == 10.0


def test_fixed_lot_leg_hand_calculation():
    # long AUD 0.01 lot, 0.7000 -> 0.6900 (-100 pips = -$10), diff +3pp for 30 days on $700 notional = $1.7260
    leg = fixed_lot_leg_usd(1, 0.70, 0.69, 3.0, 30, 1.2, 0.1, 0.07)
    assert abs(leg["spot"] + 10.0) < 1e-9 and abs(leg["fin"] - 700 * 0.03 * 30 / 365) < 1e-9
    assert abs(leg["cost"] - (1.3 * 0.10 + 0.07)) < 1e-12 and abs(leg["s3"] - 1.5) < 1e-12 and leg["notional"] == 700.0
    assert fixed_lot_leg_usd(0, 0.7, 0.69, 0.0, 30, 1.2, 0.1, 0.07)["notional"] == 0.0


def test_equal_dollar_and_fixed_lot_differ_on_synthetic_book():
    # Two legs: EUR 1.10 -> 1.21 (+10%), NZD 0.60 -> 0.54 (-10%), both long. Equal-dollar return = 0%.
    # Fixed lot: +$110 - $60 = +$50. Scaling the 0% return by any notional gives $0, which is wrong for the account.
    eq_ret = (0.10 + (-0.10)) / 2
    fl = sum(fixed_lot_leg_usd(1, p0, p1, 0.0, 30, 0, 0, 0)["spot"] for p0, p1 in ((1.10, 1.21), (0.60, 0.54)))
    assert eq_ret == 0.0 and abs(fl - 50.0) < 1e-9


def test_fixed_lot_reconstruction_matches_referee_verified_figures():
    rates = C10.load_rates(); fx, obs, _ = C10.h10_monthly()
    rows = FL.run_sample(rates, fx, obs, C10.PRE_LAST_EXIT, 0.07)
    s = FL.summarise(rows, ((rows[-1]["t1"] - rows[0]["t0"]).days) / 365.25)
    assert abs(s["TR_usd_per_year"] - 75.04) < 0.01 and abs(s["S1_usd_per_year"] - 24.58) < 0.01
    assert abs(s["S3_usd_per_year"] + 66.09) < 0.01 and abs(s["worst_TR_month"]["usd"] + 511.79) < 0.01
    assert s["worst_TR_month"]["opened"] == "2008-09-30" and s["worst_TR_month"]["closed"] == "2008-10-31"
    assert s["months_notional_above_P1_5000"] == 13 and abs(s["max_notional_usd"] - 5282.50) < 1e-6
    # every month: components add up
    for r in rows:
        assert abs(r["TR"] - r["spot"] - r["fin"]) < 1e-9 and abs(r["S1"] - (r["TR"] - r["markup"] - r["cost"])) < 1e-9
        assert abs(r["S3"] - (r["spot"] - r["s3"] - r["cost"])) < 1e-9
