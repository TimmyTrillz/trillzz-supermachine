"""Tests for the batch-5 carry study: point-in-time lag, sign rule, return components, bootstrap behaviour."""
import os
import sys
from datetime import date

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import carry_study_v10 as C


def test_lag_uses_rate_three_business_days_before_observation():
    # observation Fri 2024-05-31 -> rate as of Tue 2024-05-28 (3 business days back)
    assert C.bd_back(date(2024, 5, 31), 3) == date(2024, 5, 28)
    # a change in force on 2024-05-30 is NOT visible to the 2024-05-31 signal
    rates = {date(2024, 5, 28): {"USD": 5.0, "AUD": 4.0, "EUR": 4.0, "GBP": 5.25, "NZD": 5.5},
             date(2024, 5, 30): {"USD": 5.0, "AUD": 6.0, "EUR": 4.0, "GBP": 5.25, "NZD": 5.5}}
    assert C.signal_rates(rates, date(2024, 5, 31))["AUD"] == 4.0


def _row(d_by_ccy, spot_by_ccy, days=30, price=1.0):
    legs = {}
    for x in C.CCY:
        d = d_by_ccy[x]
        legs[x] = {"s": 0 if d == 0 else (1 if d > 0 else -1), "d": d, "spot": spot_by_ccy[x], "fin_long": d * days / 365 / 100, "p0": price}
    return {"t0": date(2020, 1, 31), "t1": date(2020, 2, 29), "days": days, "legs": legs}


def test_components_and_sign_rule():
    # AUD +2pp (long), EUR -1pp (short), GBP 0 (neutral), NZD +1pp (long); spots +1%, +1%, +5%, -2%
    r = _row({"AUD": 2.0, "EUR": -1.0, "GBP": 0.0, "NZD": 1.0}, {"AUD": 0.01, "EUR": 0.01, "GBP": 0.05, "NZD": -0.02}, days=365)
    S = C.series([r])
    # A = (0.01 - 0.01 + 0 - 0.02)/4 = -0.005 ; B = (0.02 + 0.01 + 0 + 0.01)/4 = 0.01
    assert abs(S["A_spot"][0] + 0.005) < 1e-12 and abs(S["B_gross_diff"][0] - 0.01) < 1e-12
    assert abs(S["TR_theoretical"][0] - 0.005) < 1e-12 and S["active_legs"][0] == 3
    # net foreign exposure (1 - 1 + 0 + 1)/4 = 0.25 ; control = 0.25 x EW total return
    ew = (0.01 + 0.02 + 0.01 - 0.01 + 0.05 + 0 - 0.02 + 0.01) / 4
    assert abs(S["USD_matched_control"][0] - 0.25 * ew) < 1e-12


def test_conservative_swap_is_a_charge_regardless_of_side():
    r = _row({"AUD": 2.0, "EUR": -1.0, "GBP": 3.0, "NZD": 1.0}, {x: 0.0 for x in C.CCY}, days=30, price=1.0)
    S = C.series([r])
    # S3: 0.5 pip x 30 nights = 15 pips = 0.0015 per leg (price 1.0), 4 active legs / 4 -> -0.0015 minus costs
    cost = S["cost"][0]
    assert abs(S["E_S3_conservative"][0] - (-0.0015 - cost)) < 1e-12 and S["E_S0_proxy"][0] > S["E_S3_conservative"][0]


def test_block_bootstrap_is_deterministic_and_sensible():
    pos = [0.01 + 0.001 * ((i * 7) % 5 - 2) for i in range(120)]
    zero = [0.001 * ((i * 7) % 5 - 2) for i in range(120)]
    p1, p2 = C.block_boot_p(pos, reps=500), C.block_boot_p(pos, reps=500)
    assert p1 == p2 and p1 < 0.01 and C.block_boot_p(zero, reps=500) > 0.2
