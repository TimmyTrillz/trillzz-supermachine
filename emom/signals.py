"""Synthetic-testable signal construction for the EMOM reference strategy."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import date, datetime
import math


ACTIVITY_COMPONENTS = ("IP", "RETAIL", "UNEMP")
INFLATION_COMPONENTS = ("CPI", "PPI")
LOOKBACKS = range(1, 61)


def _as_date(value: date | datetime | str) -> date:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return date.fromisoformat(value[:10])


def _add_months(value: date, months: int) -> date:
    month_index = value.year * 12 + value.month - 1 + months
    year, month_zero = divmod(month_index, 12)
    month = month_zero + 1
    next_month = date(year + (month == 12), 1 if month == 12 else month + 1, 1)
    return date(year, month, min(value.day, (next_month - date.resolution).day))


def _released_value(series: Mapping, decision_date: date) -> float | None:
    frequency = str(series["frequency"]).lower()
    values = series["values"]
    candidates = []
    for raw_date, raw_value in values.items():
        observation_date = _as_date(raw_date)
        if raw_value is None:
            continue
        if frequency in {"quarterly", "q"}:
            available_date = _add_months(observation_date, 3)
        elif frequency in {"monthly", "m"}:
            available_date = _add_months(observation_date, 3)
        else:
            raise ValueError(f"Unsupported macro frequency: {frequency}")
        if available_date <= decision_date:
            candidates.append((observation_date, float(raw_value)))
    return max(candidates, default=(None, None), key=lambda item: item[0])[1]


def _component_growth(country_data: Mapping, component: str, decision_date: date,
                      lookback: int) -> float | None:
    series = country_data.get(component)
    if series is None:
        return None
    current = _released_value(series, decision_date)
    prior_date = _add_months(decision_date, -lookback)
    prior = _released_value(series, prior_date)
    if current is None or prior is None or current <= 0 or prior <= 0:
        return None
    growth = math.log(current) - math.log(prior)
    if component == "UNEMP":
        growth = -growth
    return growth


def _standardize(values: Mapping[str, float]) -> dict[str, float]:
    if len(values) < 2:
        return {country: 0.0 for country in values}
    mean = sum(values.values()) / len(values)
    variance = sum((value - mean) ** 2 for value in values.values()) / len(values)
    if variance == 0:
        return {country: 0.0 for country in values}
    standard_deviation = math.sqrt(variance)
    return {country: (value - mean) / standard_deviation
            for country, value in values.items()}


def _rank_weights(scores: Mapping[str, float]) -> dict[str, float]:
    ordered = sorted(scores, key=lambda country: (scores[country], country))
    count = len(ordered)
    if count < 2:
        return {country: 0.0 for country in ordered}
    rank_scores = {country: rank - (count - 1) / 2
                   for rank, country in enumerate(ordered)}
    positive_total = sum(max(weight, 0.0) for weight in rank_scores.values())
    negative_total = sum(max(-weight, 0.0) for weight in rank_scores.values())
    if positive_total == 0 or negative_total == 0:
        return {country: 0.0 for country in ordered}
    return {country: (weight / positive_total if weight > 0
                      else weight / negative_total if weight < 0 else 0.0)
            for country, weight in rank_scores.items()}


def build_scores(macro_by_country: Mapping[str, Mapping],
                 month_ends: Sequence[date | datetime | str]
                 ) -> dict[date, dict[str, dict[str, float]]]:
    """Return month -> strategy name -> country dollar-neutral rank weights.

    ``macro_by_country`` maps country to component to a series mapping with
    ``frequency`` (monthly or quarterly) and ``values`` (observation date to
    value). Both frequencies become usable three calendar months after the
    observation/quarter-end date, without interpolation.
    """
    output = {}
    for raw_month_end in month_ends:
        month_end = _as_date(raw_month_end)
        component_growth = {
            component: {
                country: growth
                for country, country_data in macro_by_country.items()
                if (growth := _component_growth(country_data, component,
                                                month_end, lookback)) is not None
            }
            for component in (*ACTIVITY_COMPONENTS, *INFLATION_COMPONENTS)
            for lookback in ()
        }
        sub_strategies = {}
        for index_name, components in (("activity", ACTIVITY_COMPONENTS),
                                       ("inflation", INFLATION_COMPONENTS)):
            for lookback in LOOKBACKS:
                raw_by_component = {
                    component: {
                        country: growth
                        for country, country_data in macro_by_country.items()
                        if (growth := _component_growth(country_data, component,
                                                        month_end, lookback)) is not None
                    }
                    for component in components
                }
                standardized = {component: _standardize(values)
                                for component, values in raw_by_component.items()}
                country_scores = {}
                for country in macro_by_country:
                    available = [values[country] for values in standardized.values()
                                 if country in values]
                    if available:
                        country_scores[country] = sum(available) / len(available)
                sub_strategies[f"{index_name}_{lookback}"] = _rank_weights(country_scores)
        output[month_end] = sub_strategies
    return output
