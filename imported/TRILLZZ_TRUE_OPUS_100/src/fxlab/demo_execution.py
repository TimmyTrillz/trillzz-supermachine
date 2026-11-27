"""Demo-server execution arithmetic (read-only; no orders). Used with C_OWNER_DEMO specifications.

Conventions for 5-digit USD-quoted majors: point = 10^-digits; pip = 0.0001; points per pip = 10^(digits-4) = 10.
Swap 'in points' is charged per lot per rollover as points * point * contract_size in the PROFIT currency (USD here),
multiplied by the weekday multiplier (Wednesday 3 on the owner's demo). Account-currency conversion is NOT done: the
demo account's deposit currency is unknown, so results are labelled USD (profit currency).
"""
WEEKDAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
FILL_FOK, FILL_IOC = "FOK", "IOC"


def points_per_pip(digits):
    if digits not in (3, 5):
        raise ValueError("points-per-pip defined here only for 3/5-digit quotes")
    return 10


def points_to_pips(points, digits):
    return points / points_per_pip(digits)


def pips_to_points(pips, digits):
    return pips * points_per_pip(digits)


def swap_usd_per_rollover(swap_points, lots, contract_size=100000, digits=5):
    """Profit-currency (USD) swap for one ordinary (1x) rollover."""
    point = 10.0 ** -digits
    return swap_points * point * contract_size * lots


def parse_multipliers(text):
    """'Mon1 Tue1 Wed3 Thu1 Fri1' -> {'Mon':1,...}; weekend days absent mean no rollover."""
    out = {}
    for tok in text.split():
        out[tok[:3]] = int(tok[3:])
    if set(out) - set(WEEKDAYS):
        raise ValueError(text)
    return out


def swap_usd_over_hold(swap_points, lots, entry_weekday, nights, multipliers, contract_size=100000, digits=5):
    """Sum of rollovers held from entry_weekday ('Mon'..'Sun') for `nights` consecutive nights, using the server's
    weekday multipliers (e.g. Wed 3 covers the weekend)."""
    d = WEEKDAYS.index(entry_weekday); total_mult = 0
    for k in range(nights):
        total_mult += multipliers.get(WEEKDAYS[(d + k) % 7], 0)
    return swap_usd_per_rollover(swap_points, lots, contract_size, digits) * total_mult, total_mult


def choose_filling(allowed):
    """Pick an order filling policy supported by the symbol (preference FOK, then IOC). Raises if none supported:
    an order with an unsupported filling mode would be rejected by the server."""
    allowed = {a.strip().upper() for a in allowed}
    for f in (FILL_FOK, FILL_IOC):
        if f in allowed:
            return f
    raise ValueError(f"no supported market filling mode in {sorted(allowed)}")


def filling_accepted(requested, allowed):
    return requested.strip().upper() in {a.strip().upper() for a in allowed}
