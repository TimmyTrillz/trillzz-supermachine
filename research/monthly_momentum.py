"""Causal signal for the preregistered AUDUSD monthly research candidate."""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal as D

from execution_offline import require_numbers


@dataclass(frozen=True)
class ClosedSession:
    session: date
    high_mid: D
    low_mid: D
    close_mid: D


@dataclass(frozen=True)
class MonthlyDecision:
    signal_session: date
    earliest_entry_session: date
    direction: int
    stop_distance: D


def monthly_decision(history, calendar, observed_through):
    """Use closed, ordered session aggregates and an independently sourced calendar.

    The data intake must build midpoint bars from synchronized Bid/Ask ticks.
    This function emits research intentions. Tick execution and account policy
    require separate evidence and must evaluate the earliest entry session.
    """
    dates = tuple(bar.session for bar in history)
    if not dates:
        return None
    if not date(2017, 1, 1) <= dates[0] <= dates[-1] <= date(2023, 12, 31):
        raise ValueError('history outside the preregistered research range')
    if dates[-1] > observed_through:
        raise ValueError('session has not closed')
    if any(left >= right for left, right in zip(calendar, calendar[1:])):
        raise ValueError('calendar must be chronological and unique')
    expected = tuple(day for day in calendar if dates[0] <= day <= dates[-1])
    if dates != expected:
        raise ValueError('history and verified session calendar disagree')
    for bar in history:
        require_numbers(bar.high_mid, bar.low_mid, bar.close_mid, positive=True)
        if not bar.low_mid <= bar.close_mid <= bar.high_mid:
            raise ValueError('invalid closed-session price range')

    last = dates[-1]
    upcoming = next((day for day in calendar if day > last), None)
    if upcoming is None:
        raise ValueError('next verified session is unknown')
    if upcoming > date(2023, 12, 31) or upcoming.month == last.month:
        return None
    baseline = [bar for bar in history if (bar.session.year, bar.session.month)
                == (last.year - 1, last.month)]
    if not baseline or len(history) < 21:
        return None
    current = history[-1].close_mid
    prior = baseline[-1].close_mid
    direction = int(current > prior) - int(current < prior)
    if direction == 0:
        return MonthlyDecision(last, upcoming, 0, D(0))
    true_ranges = (
        max(bar.high_mid - bar.low_mid, abs(bar.high_mid - previous.close_mid),
            abs(bar.low_mid - previous.close_mid))
        for previous, bar in zip(history[-21:-1], history[-20:])
    )
    stop = 3 * sum(true_ranges, D(0)) / 20
    if stop <= 0:
        raise ValueError('nonpositive protective distance')
    return MonthlyDecision(last, upcoming, direction, stop)
