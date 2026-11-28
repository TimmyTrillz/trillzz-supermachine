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
            # FRED timestamps quarterly observations at quarter start.
            # Quarter-end + 3 months is quarter-start + 6 months - 1 day.
            available_date = _add_months(observation_date, 6) - date.resolution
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
    value). Monthly observations become usable after three calendar months.
    FRED quarterly dates are quarter starts, so they become usable at
    quarter-end plus three months. USD is excluded from the cross-section.
    """
    output = {}
    for raw_month_end in month_ends:
        month_end = _as_date(raw_month_end)
        countries = [country for country in macro_by_country
                     if country.upper() not in {"US", "USD"}]
        sub_strategies = {}
        for index_name, components in (("activity", ACTIVITY_COMPONENTS),
                                       ("inflation", INFLATION_COMPONENTS)):
            for lookback in LOOKBACKS:
                raw_by_component = {}
                for component in components:
                    raw_by_component[component] = {}
                    for country in countries:
                        growth = _component_growth(
                            macro_by_country[country], component, month_end, lookback)
                        if growth is not None:
                            raw_by_component[component][country] = growth
                standardized = {component: _standardize(values)
                                for component, values in raw_by_component.items()}
                country_scores = {}
                for country in countries:
                    available = [values[country] for values in standardized.values()
                                 if country in values]
                    if available:
                        country_scores[country] = sum(available) / len(available)
                sub_strategies[f"{index_name}_{lookback}"] = _rank_weights(country_scores)
        output[month_end] = sub_strategies
    return output


def aggregate_scores(sub_strategy_weights: Mapping[str, Mapping[str, float]],
                     daily_substrategy_returns: Mapping[str, Sequence[float | None]],
                     burn_in_days: int = 756,
                     decay: float = 0.94) -> tuple[dict[str, float], dict[str, float]]:
    """Inverse-EWMA-vol aggregate sub-strategy weights and return Score_c.

    A strategy is eligible only when it has a nonzero current signal and at
    least one active-period daily return. ``None`` marks days before its signal
    exists. Its EWMA variance is seeded by its first active return squared, then
    updated over active returns only. During the global burn-in, eligible
    strategies receive equal weights; afterward they receive inverse-EWMA-vol
    weights. The function returns (strategy weights, currency Score_c).
    """
    strategies = sorted(sub_strategy_weights)
    if not strategies:
        return {}, {}
    if set(strategies) != set(daily_substrategy_returns):
        raise ValueError("Daily return series must match sub-strategy weights")
    lengths = {len(daily_substrategy_returns[name]) for name in strategies}
    if len(lengths) != 1:
        raise ValueError("Daily sub-strategy return series must be aligned")
    observations = lengths.pop()
    variances = {}
    for name in strategies:
        values = [float(value) for value in daily_substrategy_returns[name]
                  if value is not None]
        if not values:
            variances[name] = None
            continue
        variance = values[0] ** 2
        for value in values[1:]:
            variance = decay * variance + (1.0 - decay) * value ** 2
        variances[name] = variance
    eligible = [name for name in strategies
                if variances[name] is not None
                and any(float(weight) != 0.0
                        for weight in sub_strategy_weights[name].values())]
    if not eligible:
        return {}, {}
    if observations < burn_in_days:
        aggregation = {name: 1.0 / len(eligible) for name in eligible}
    else:
        inverse_vol = {name: (1.0 / math.sqrt(variances[name])
                              if variances[name] > 0 else 0.0)
                       for name in eligible}
        total = sum(inverse_vol.values())
        aggregation = ({name: value / total for name, value in inverse_vol.items()}
                       if total else {name: 1.0 / len(eligible) for name in eligible})
    score = {}
    for name, weight in aggregation.items():
        for country, country_weight in sub_strategy_weights[name].items():
            score[country] = score.get(country, 0.0) + weight * country_weight
    return aggregation, score
