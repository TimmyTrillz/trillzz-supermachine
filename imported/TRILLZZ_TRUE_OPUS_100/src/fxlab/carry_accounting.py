"""Two DISTINCT carry portfolios. Never convert one into the other by multiplying by a notional.

EQUAL_DOLLAR_RESEARCH  : academic portfolio, 1/4 of capital per currency, returns in % (outputs/v10). Dollar figures
                         exist only as "% x a stated capital", labelled as such.
FIXED_LOT_0.01         : the physical account book, 1,000 base-currency units (0.01 lot) per ACTIVE leg. All P&L is
                         computed position by position in USD from prices (XXXUSD quote currency = USD).
"""
EQUAL_DOLLAR = "EQUAL_DOLLAR_RESEARCH"
FIXED_LOT = "FIXED_LOT_0.01"
UNITS = 1000
USD_PER_PIP_001 = 0.10


def fixed_lot_leg_usd(s, p0, p1, diff_pp, days, spread_pips, slip_pips, comm_rt_usd, markup_pp=1.0, swap_pips_night=0.5):
    """USD P&L of ONE 0.01-lot leg held from p0 to p1 (s = +1 long XXX, -1 short, 0 flat). Returns a dict of components."""
    if s == 0:
        return {"spot": 0.0, "fin": 0.0, "markup": 0.0, "cost": 0.0, "s3": 0.0, "notional": 0.0}
    notional = UNITS * p0
    return {"spot": s * UNITS * (p1 - p0),
            "fin": notional * abs(diff_pp) / 100 * days / 365,          # theoretical financing earned by the carry side
            "markup": notional * markup_pp / 100 * days / 365,
            "cost": (spread_pips + slip_pips) * USD_PER_PIP_001 + comm_rt_usd,
            "s3": swap_pips_night * days * USD_PER_PIP_001,              # flat charge per calendar night (replaces fin)
            "notional": notional}


def scale_percent_to_dollars(ret, capital, portfolio):
    """Only legitimate for the equal-dollar research portfolio with an explicitly stated capital."""
    if portfolio != EQUAL_DOLLAR:
        raise ValueError("percentage returns of the equal-dollar research portfolio cannot be scaled to a fixed-lot account; "
                         "use fixed_lot_leg_usd position by position")
    return ret * capital
