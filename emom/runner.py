"""Hash-gated EMOM runner with synthetic and explicitly gated offline paths.

Synthetic mode uses invented inputs only. Real-data mode is gated by both an
explicit authorization flag and reviewer-readiness flag.
"""

from __future__ import annotations

import argparse
from datetime import date, timedelta
import hashlib
import json
import math
from pathlib import Path
import statistics

from emom.data import (
    common_spot_calendar, instrument_pair_prices, load_emom_pack,
    month_end_dates, usd_per_currency_rates,
)
from emom.execution import (
    admit_positions, load_swap_rates, make_instruments, make_position,
    select_basket,
)
from emom.signals import aggregate_scores, build_scores
from emom.twins import (
    _risk_breaches, generate_direction_twins, simulate_position_path,
)


EXPECTED_PREREG_SHA256 = "ABE369B3B77988528385F89C0BC05C99BF118258A920E3BD3E6FDA41036D8747"
EXPECTED_MANIFEST_SHA256 = "A207C31C3595D1EF81BE43D80CC164A464D7411827EF71944D0851429D8B56A6"
EXPECTED_SWAP_EXPORT_SHA256 = "3EC94C194E31B4E32424928890670E03189527DC33A0BAD126735A5137B8C453"
TWIN_COUNT = 10_000
TWIN_SEED = 20261127
DEFAULT_SWAP_SPEC = Path(
    r"C:\Users\joshp\Downloads\TRILLZZ_CLAUDE_DUEL_PRO_STARTER_20261119"
    r"\TRILLZZ_CLAUDE_DUEL_PRO_STARTER_20261119\OPUS_100\DATA_EXT"
    r"\mt5_spec_20261126\TRILLZZ_OPUS100_spec_all_1795722238.csv"
)


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest().upper()


def verify_hash_values(prereg_sha256: str, manifest_sha256: str) -> None:
    if prereg_sha256.upper() != EXPECTED_PREREG_SHA256:
        raise ValueError("Refusing to run: preregistration SHA-256 mismatch")
    if manifest_sha256.upper() != EXPECTED_MANIFEST_SHA256:
        raise ValueError("Refusing to run: MANIFEST.csv SHA-256 mismatch")


def verify_sealed_files(prereg_path: str | Path,
                        manifest_path: str | Path) -> tuple[str, str]:
    prereg_hash = sha256_file(prereg_path)
    manifest_hash = sha256_file(manifest_path)
    verify_hash_values(prereg_hash, manifest_hash)
    return prereg_hash, manifest_hash


def verify_swap_export_hash(path: str | Path) -> str:
    actual = sha256_file(path)
    if actual != EXPECTED_SWAP_EXPORT_SHA256:
        raise ValueError("Refusing to run: MT5 swap export SHA-256 mismatch")
    return actual


def _month_start(year: int, month: int) -> date:
    return date(year, month, 1)


def _synthetic_macro() -> tuple[dict, list[date]]:
    currencies = ("AUD", "CAD", "CHF", "EUR", "GBP", "JPY", "NOK", "NZD", "SEK")
    macro = {}
    for rank, currency in enumerate(currencies):
        slope = (rank - 4) * 0.00018
        components = {}
        for component in ("IP", "RETAIL", "UNEMP", "CPI", "PPI"):
            component_values = {}
            for index in range(156):
                month_index = index + 1
                month0 = month_index + 1
                year = 2000 + (month0 - 1) // 12
                month = (month0 - 1) % 12 + 1
                trend_sign = -1.0 if component == "UNEMP" else 1.0
                component_values[_month_start(year, month)] = (
                    100.0 * math.exp(trend_sign * slope * month_index)
                )
            components[component] = {"frequency": "monthly",
                                     "values": component_values}
        macro[currency] = components
    # USD is included in the synthetic input to exercise base-currency exclusion.
    macro["US"] = macro["EUR"]
    return macro, [date(2012, 12, 31)]


def _synthetic_daily_returns(strategy_names) -> dict[str, list[float]]:
    returns = {}
    for index, strategy in enumerate(sorted(strategy_names), start=1):
        amplitude = index / 100_000.0
        returns[strategy] = [amplitude if day % 2 == 0 else -amplitude
                             for day in range(756)]
    return returns


def _synthetic_trades(positions, instruments) -> list[dict]:
    entry_date = date(2013, 1, 31)
    days = (date(2013, 2, 4), date(2013, 2, 6), date(2013, 2, 28))
    trade_rows = []
    prices = {"EURUSD": 1.10, "USDJPY": 150.0, "GBPUSD": 1.30,
              "USDCHF": 0.90, "USDCAD": 1.35, "USDSEK": 10.50,
              "AUDUSD": 0.65, "NZDUSD": 0.60, "USDNOK": 10.00}
    fx_prices = {entry_date: 1.10, days[0]: 1.101, days[1]: 1.102,
                 days[2]: 1.103}
    for index, position in enumerate(positions):
        entry = prices[position.symbol]
        signed_change = position.stop_distance * 0.10
        pair_change = signed_change if position.pair_side == "long" else -signed_change
        closes = {day: entry + pair_change * ((offset + 1) / 3.0)
                  for offset, day in enumerate(days)}
        trade_rows.append({
            "trade_id": f"synthetic-{index}-{position.currency}",
            "currency": position.currency,
            "symbol": position.symbol,
            "entry_date": entry_date,
            "entry_price": entry,
            "actual_side": position.pair_side,
            "lots": position.lots,
            "stop_distance": position.stop_distance,
            "month_end_date": days[-1],
            "daily_closes": closes,
            "eurusd_daily_closes": fx_prices,
            "swap_roll_dates": [days[1]],
        })
    return trade_rows


def run_synthetic_pipeline(prereg_sha256: str,
                           manifest_sha256: str) -> dict:
    """Exercise signal→aggregation→basket→risk→path-twins on invented data."""
    verify_hash_values(prereg_sha256, manifest_sha256)
    macro, month_ends = _synthetic_macro()
    monthly_weights = build_scores(macro, month_ends)
    weights = monthly_weights[month_ends[0]]
    strategy_returns = _synthetic_daily_returns(weights)
    aggregate_weights, scores = aggregate_scores(
        weights, strategy_returns, burn_in_days=756, decay=0.94)
    instruments = make_instruments()
    entry_prices = {"EUR": 1.10, "JPY": 150.0, "GBP": 1.30, "CHF": 0.90,
                    "CAD": 1.35, "SEK": 10.50, "AUD": 0.65, "NZD": 0.60,
                    "NOK": 10.00}
    monthly_returns = [0.0003 if index % 2 == 0 else -0.0003
                       for index in range(12)]
    candidates = {}
    risk_by_currency = {}
    for currency, score in scores.items():
        position, reason = make_position(
            currency, score, entry_prices[currency], monthly_returns, instruments,
            eurusd_price=entry_prices["EUR"])
        candidates[currency] = position
        risk_by_currency[currency] = (position.stop_risk_usd
                                       if position is not None else math.inf)
    selected, basket_skips = select_basket(scores, risk_by_currency)
    planned = [candidates[currency] for currency, _ in selected
               if candidates.get(currency) is not None]
    admitted, risk_skips = admit_positions(planned, 10_000.0, 10_000.0)
    if not admitted:
        raise RuntimeError("Synthetic end-to-end pipeline admitted no positions")
    trade_rows = _synthetic_trades(admitted, instruments)
    twins = generate_direction_twins(
        trade_rows, instruments, n_twins=TWIN_COUNT, seed=TWIN_SEED,
        starting_equity=10_000.0)
    return {
        "synthetic_only": True,
        "real_data_read": False,
        "substrategy_count": len(weights),
        "aggregation_weight_count": len(aggregate_weights),
        "currency_score_count": len(scores),
        "basket_skips": basket_skips,
        "risk_skips": risk_skips,
        "opened_position_count": len(admitted),
        "twin_count": twins["n_twins"],
        "twin_seed": twins["seed"],
        "twin_result_count": len(twins["twin_net_distribution"]),
        "twin_flagged_share": twins["flagged_twins_share"],
    }


def _weekdays_between(entry: date, exit_day: date) -> list[date]:
    """Broker rollover dates, including dropped DEX weekdays, before exit."""
    output = []
    day = entry
    while day < exit_day:
        if day.weekday() < 5:
            output.append(day)
        day += timedelta(days=1)
    return output


def _latest_marks(series: dict[date, float], dates: list[date]) -> dict[date, float]:
    available = sorted(series)
    result = {}
    pointer = -1
    for day in sorted(dates):
        while pointer + 1 < len(available) and available[pointer + 1] <= day:
            pointer += 1
        if pointer < 0:
            raise ValueError(f"No common quote available on or before swap date {day}")
        result[day] = series[available[pointer]]
    return result


def simple_spot_return(current: float, previous: float) -> float:
    return current / previous - 1.0


def annualized_sharpe(monthly_returns: list[float]) -> float | None:
    if len(monthly_returns) < 2:
        return None
    deviation = statistics.stdev(monthly_returns)
    if deviation == 0:
        return None
    return statistics.mean(monthly_returns) / deviation * math.sqrt(12.0)


def _percentile(values, p: float) -> float:
    ordered = sorted(values)
    if len(ordered) == 1:
        return float(ordered[0])
    position = (len(ordered) - 1) * p / 100.0
    low = int(position)
    high = min(low + 1, len(ordered) - 1)
    fraction = position - low
    return ordered[low] * (1 - fraction) + ordered[high] * fraction


def effective_sample_size(values: list[float], max_lag: int = 12) -> float:
    """Bartlett-weighted autocorrelation-adjusted monthly effective N."""
    count = len(values)
    if count < 2:
        return float(count)
    mean = sum(values) / count
    centered = [value - mean for value in values]
    denominator = sum(value * value for value in centered)
    if denominator == 0:
        return float(count)
    lag_limit = min(max_lag, count - 1)
    inflation = 1.0
    for lag in range(1, lag_limit + 1):
        autocorrelation = sum(centered[index] * centered[index - lag]
                              for index in range(lag, count)) / denominator
        bartlett = 1.0 - lag / (lag_limit + 1.0)
        inflation += 2.0 * bartlett * autocorrelation
    return min(float(count), max(1.0, count / max(inflation, 1e-12)))


def _period_summary(trades: list[dict], start_year: int, end_year: int,
                    monthly_series: list[dict]) -> dict:
    selected = [row for row in trades if start_year <= row["exit_date"].year <= end_year]
    pnl = [float(row["net_usd"]) for row in selected]
    pnl_1x = [float(row.get("net_1x_swaps_usd", row["net_usd"])) for row in selected]
    no_top_five = sum(pnl) - sum(sorted((value for value in pnl if value > 0),
                                        reverse=True)[:5])
    monthly = {}
    for row in selected:
        key = row["exit_date"]
        monthly[key] = monthly.get(key, 0.0) + float(row["net_usd"])
    running = peak = 10_000.0
    max_drawdown = 0.0
    for day in sorted(monthly):
        running += monthly[day]
        peak = max(peak, running)
        max_drawdown = max(max_drawdown, peak - running)
    net_by_year = {}
    for row in selected:
        net_by_year[row["exit_date"].year] = (
            net_by_year.get(row["exit_date"].year, 0.0) + float(row["net_usd"]))
    costs = {name: sum(float(row["costs"][name]) for row in selected)
             for name in ("spread", "commission", "swap", "slippage")}
    monthly_selected = [row for row in monthly_series
                        if start_year <= date.fromisoformat(row["exit_date"]).year <= end_year]
    monthly_returns = [float(row["net_usd"]) / 10_000.0 for row in monthly_selected]
    return {
        "years": f"{start_year}-{end_year}",
        "trade_count": len(selected),
        "stressed_net_usd": sum(pnl),
        "net_with_1x_swaps_usd": sum(pnl_1x),
        "stressed_net_without_top_5_positive_usd": no_top_five,
        "cash_benchmark_uplift_usd": sum(pnl),
        "stop_hit_count": sum(row["exit_reason"] == "protective_stop" for row in selected),
        "stop_hit_share": (sum(row["exit_reason"] == "protective_stop" for row in selected)
                           / len(selected) if selected else 0.0),
        "size_infeasible_count": sum(row.get("size_infeasible", False) for row in selected),
        "worst_drawdown_usd": max_drawdown,
        "annual_net_usd": net_by_year,
        "stressed_cost_breakdown_usd": costs,
        "monthly_observation_count": len(monthly_returns),
        "annualized_sharpe": annualized_sharpe(monthly_returns),
    }


def run_real_research(data_dir: str | Path, swaps_csv: str | Path,
                      prereg_path: str | Path | None = None,
                      manifest_path: str | Path | None = None,
                      real_run_authorised: bool = False,
                      reviewer_ready: bool = False) -> dict:
    """Full offline replay implementation. Do not call before reviewer readiness."""
    real_run_allowed(real_run_authorised, reviewer_ready)
    if prereg_path is None or manifest_path is None:
        raise PermissionError("Real run requires sealed preregistration and manifest files")
    verify_sealed_files(prereg_path, manifest_path)
    swap_hash = verify_swap_export_hash(swaps_csv)
    macro, fx_series = load_emom_pack(data_dir, EXPECTED_MANIFEST_SHA256,
                                     verify_series_hashes=True)
    observed_spot = usd_per_currency_rates(fx_series)
    observed_calendar = sorted(set().union(*(set(series) for series in observed_spot.values())))
    if not observed_calendar or observed_calendar[0] > date(2005, 1, 1):
        raise ValueError("FX warm-up does not reach 2005")
    calendar, dropped_quote_dates, spot = common_spot_calendar(observed_spot)
    if not calendar:
        raise ValueError("No fully synchronized DEX dates")
    pair_prices = instrument_pair_prices(spot)
    month_ends = month_end_dates(calendar)
    if any(day.year > 2024 for day in month_ends):
        raise ValueError("Refusing 2025+ FX dates")
    signal_weights = build_scores(macro, month_ends)
    strategy_names = sorted(next(iter(signal_weights.values())))

    # Each day's strategy return uses weights known before that day's close.
    daily_strategy_returns = {name: [] for name in strategy_names}
    strategy_return_dates = []
    active = {name: {} for name in strategy_names}
    signal_by_date = signal_weights
    previous = None
    for day in calendar:
        if previous is not None and day >= date(2005, 1, 1):
            currency_returns = {currency: simple_spot_return(
                                    spot[currency][day], spot[currency][previous])
                               for currency in spot}
            for name in strategy_names:
                current_weights = active[name]
                if any(float(weight) != 0.0 for weight in current_weights.values()):
                    daily_strategy_returns[name].append(sum(
                        float(weight) * currency_returns[currency]
                        for currency, weight in current_weights.items()))
                else:
                    daily_strategy_returns[name].append(None)
            strategy_return_dates.append(day)
        # The signal calculated at this close can only affect subsequent days.
        if day in signal_by_date:
            active = signal_by_date[day]
        previous = day
    return_index = {day: index for index, day in enumerate(strategy_return_dates)}
    monthly_spot = {currency: [spot[currency][day] for day in month_ends]
                    for currency in spot}
    swap_rates = load_swap_rates(str(swaps_csv))
    instruments = make_instruments(swap_rates)
    symbols_by_currency = {
        "AUD": "AUDUSD", "CAD": "USDCAD", "CHF": "USDCHF",
        "EUR": "EURUSD", "GBP": "GBPUSD", "JPY": "USDJPY",
        "NOK": "USDNOK", "NZD": "NZDUSD", "SEK": "USDSEK",
    }
    all_trade_results = []
    ledger = []
    monthly_pnl = []
    skips = []
    equity = 10_000.0
    size_candidates = 0
    size_skips = 0
    risk_halted = False
    evaluation_start = date(2010, 1, 1)
    evaluation_end = date(2024, 12, 31)
    for entry_index in range(len(month_ends) - 1):
        entry_day = month_ends[entry_index]
        exit_day = month_ends[entry_index + 1]
        if exit_day < evaluation_start or exit_day > evaluation_end:
            continue
        if risk_halted:
            skips.append({"date": entry_day.isoformat(), "reason": "risk_stop"})
            monthly_pnl.append({"entry_date": entry_day.isoformat(),
                                "exit_date": exit_day.isoformat(),
                                "exit_month": exit_day.strftime("%Y-%m"),
                                "trade_count": 0, "net_usd": 0.0,
                                "equity": equity})
            continue
        strat_weights = signal_weights[entry_day]
        return_count = return_index.get(entry_day, -1) + 1
        if return_count <= 0:
            skips.append({"date": entry_day.isoformat(), "reason": "no_daily_history"})
            monthly_pnl.append({"entry_date": entry_day.isoformat(),
                                "exit_date": exit_day.isoformat(),
                                "exit_month": exit_day.strftime("%Y-%m"),
                                "trade_count": 0, "net_usd": 0.0,
                                "equity": equity})
            continue
        asof_returns = {name: values[:return_count]
                        for name, values in daily_strategy_returns.items()}
        _, scores = aggregate_scores(strat_weights, asof_returns,
                                     burn_in_days=756, decay=0.94)
        if entry_index < 12:
            skips.append({"date": entry_day.isoformat(), "reason": "stop_warmup"})
            monthly_pnl.append({"entry_date": entry_day.isoformat(),
                                "exit_date": exit_day.isoformat(),
                                "exit_month": exit_day.strftime("%Y-%m"),
                                "trade_count": 0, "net_usd": 0.0,
                                "equity": equity})
            continue
        monthly_log_returns = {}
        for currency, prices in monthly_spot.items():
            monthly_log_returns[currency] = [
                math.log(prices[j] / prices[j - 1])
                for j in range(entry_index - 11, entry_index + 1)
            ]
        candidates = {}
        risk_by_currency = {}
        eurusd_entry = pair_prices["EURUSD"][entry_day]
        for currency, score in scores.items():
            if currency not in symbols_by_currency:
                continue
            symbol = symbols_by_currency[currency]
            position, _reason = make_position(
                currency, score, pair_prices[symbol][entry_day],
                monthly_log_returns[currency], instruments,
                lots=0.01, eurusd_price=eurusd_entry,
            )
            candidates[currency] = position
            risk_by_currency[currency] = (
                position.stop_risk_usd if position is not None else math.inf)
        selected, basket_skips = select_basket(scores, risk_by_currency)
        infeasible_from_basket = sum(item.get("reason") == "size_infeasible"
                                     for item in basket_skips)
        size_candidates += len(selected) + infeasible_from_basket
        size_skips += infeasible_from_basket
        for item in basket_skips:
            skips.append({"date": entry_day.isoformat(), **item})
        planned = [candidates[currency] for currency, _ in selected
                   if candidates.get(currency) is not None]
        admitted, risk_skips = admit_positions(planned, equity, equity)
        for item in risk_skips:
            skips.append({"date": entry_day.isoformat(), **item})
        price_dates = [day for day in calendar if entry_day <= day <= exit_day]
        swap_roll_dates = _weekdays_between(entry_day, exit_day)
        month_rows = []
        for position in admitted:
            pair_path = {day: pair_prices[position.symbol][day]
                         for day in price_dates if day > entry_day}
            eur_path = {day: pair_prices["EURUSD"][day] for day in price_dates}
            roll_pair_path = _latest_marks(pair_prices[position.symbol], swap_roll_dates)
            roll_eur_path = _latest_marks(pair_prices["EURUSD"], swap_roll_dates)
            trade = {
                "trade_id": f"{entry_day.isoformat()}-{position.currency}",
                "currency": position.currency, "symbol": position.symbol,
                "entry_date": entry_day,
                "entry_price": pair_prices[position.symbol][entry_day],
                "actual_side": position.pair_side, "lots": position.lots,
                "stop_distance": position.stop_distance,
                "month_end_date": exit_day,
                "daily_closes": pair_path,
                "eurusd_daily_closes": eur_path,
                "roll_pair_prices": roll_pair_path,
                "roll_eurusd_prices": roll_eur_path,
                "swap_roll_dates": swap_roll_dates,
            }
            result = simulate_position_path(trade, position.pair_side, instruments)
            one_x = simulate_position_path(trade, position.pair_side, instruments,
                                           swap_multiple=1.0)
            result.update({
                "entry_date": entry_day,
                "period_end": exit_day,
                "score": scores[position.currency],
                "stop_risk_usd": position.stop_risk_usd,
                "notional_usd": position.notional_usd,
                "margin_usd": position.margin_usd,
                "swap_source": instruments[position.symbol].swap_source,
                "size_infeasible": False,
                "net_1x_swaps_usd": one_x["net_usd"],
            })
            month_rows.append(result)
            all_trade_results.append(result)
            ledger.append(result)
        month_net = sum(row["net_usd"] for row in month_rows)
        equity += month_net
        monthly_pnl.append({"entry_date": entry_day.isoformat(),
                            "exit_date": exit_day.isoformat(),
                            "exit_month": exit_day.strftime("%Y-%m"),
                            "trade_count": len(month_rows), "net_usd": month_net,
                            "equity": equity})
        # Do not open another month's positions after a realized risk-limit breach.
        breaches_so_far = _risk_breaches(all_trade_results, 10_000.0)
        if breaches_so_far:
            risk_halted = True

    primary_trades = [row for row in ledger
                      if date(2010, 1, 1) <= row["period_end"] <= date(2022, 12, 31)]
    risk_breaches = sorted(_risk_breaches(all_trade_results, 10_000.0))
    twins = (generate_direction_twins(primary_trades, instruments,
                                       n_twins=TWIN_COUNT, seed=TWIN_SEED)
             if primary_trades else None)
    # Reconcile the primary twin's reconstructed observed-side net to the ledger.
    primary_net = sum(row["net_usd"] for row in primary_trades)
    if twins and not math.isclose(twins["actual_stressed_net"], primary_net,
                                  rel_tol=0, abs_tol=1e-7):
        raise RuntimeError("Path-twin observed side does not reconcile to actual ledger")
    primary_monthly_returns = [row["net_usd"] / 10_000.0 for row in monthly_pnl
                               if date(2010, 1, 1) <= date.fromisoformat(row["exit_date"])
                               <= date(2022, 12, 31)]
    return {
        "run_type": "offline_real_data",
        "manifest_sha256": EXPECTED_MANIFEST_SHA256,
        "prereg_sha256": EXPECTED_PREREG_SHA256,
        "primary": _period_summary(ledger, 2010, 2022, monthly_pnl),
        "diagnostic": _period_summary(ledger, 2023, 2024, monthly_pnl),
        "risk_breaches": risk_breaches,
        "risk_halted": risk_halted,
        "size_infeasible_share": (size_skips / size_candidates
                                   if size_candidates else 0.0),
        "dropped_unsynchronized_dex_dates": dropped_quote_dates,
        "swap_export_sha256": swap_hash,
        "primary_effective_sample_size": effective_sample_size(primary_monthly_returns),
        "primary_monthly_return_pct_on_10k": (
            primary_net / max(len(primary_monthly_returns), 1) / 100.0),
        "swap_sources": {symbol: spec.swap_source
                         for symbol, spec in instruments.items()},
        "twins": twins,
        "monthly_pnl": monthly_pnl,
        "ledger": ledger,
        "skips": skips,
    }


def real_run_allowed(real_run_authorised: bool, reviewer_ready: bool) -> None:
    if not real_run_authorised:
        raise PermissionError("Real-data run requires --real-run-authorised")
    if not reviewer_ready:
        raise PermissionError("Real-data run is held until reviewer readiness signoff")


def write_real_outputs(result: dict, output_dir: str | Path) -> None:
    """Persist the preregistered ledger, monthly series, and twin summary."""
    import csv

    target = Path(output_dir)
    target.mkdir(parents=True, exist_ok=True)
    ledger_fields = (
        "trade_id", "entry_date", "exit_date", "currency", "symbol", "side",
        "lots", "entry_price", "exit_price", "exit_reason", "gross_usd",
        "spread", "commission", "slippage", "swap", "net_usd",
        "net_1x_swaps_usd",
        "stressed_stop_risk_usd", "score", "swap_source",
    )
    with (target / "emom-trade-ledger.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=ledger_fields)
        writer.writeheader()
        for row in result["ledger"]:
            writer.writerow({**{key: row.get(key) for key in ledger_fields
                                if key not in {"spread", "commission", "slippage", "swap"}},
                             **{key: row["costs"][key]
                                for key in ("spread", "commission", "slippage", "swap")}})
    monthly_fields = ("entry_date", "exit_date", "exit_month", "trade_count", "net_usd", "equity")
    with (target / "emom-monthly-pnl.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=monthly_fields)
        writer.writeheader()
        writer.writerows(result["monthly_pnl"])
    twins = result.get("twins") or {}
    (target / "emom-twin-summary.json").write_text(
        json.dumps(twins, indent=2, default=str) + "\n", encoding="utf-8")
    summary = {key: value for key, value in result.items()
               if key not in {"ledger", "monthly_pnl", "twins"}}
    (target / "emom-results.json").write_text(
        json.dumps(summary, indent=2, default=str) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prereg", required=True, type=Path)
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--data-dir", type=Path)
    parser.add_argument("--swaps-csv", type=Path, default=DEFAULT_SWAP_SPEC)
    parser.add_argument("--output-dir", type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--synthetic", action="store_true")
    mode.add_argument("--real-run-authorised", action="store_true")
    parser.add_argument("--reviewer-ready", action="store_true",
                        help="Set only after explicit reviewer readiness signoff")
    args = parser.parse_args(argv)
    prereg_hash, manifest_hash = verify_sealed_files(args.prereg, args.manifest)
    if args.synthetic:
        print(json.dumps(run_synthetic_pipeline(prereg_hash, manifest_hash), indent=2))
        return 0
    real_run_allowed(args.real_run_authorised, args.reviewer_ready)
    if args.data_dir is None or args.output_dir is None:
        parser.error("real mode requires --data-dir and --output-dir")
    result = run_real_research(
        args.data_dir, args.swaps_csv, args.prereg, args.manifest,
        real_run_authorised=args.real_run_authorised,
        reviewer_ready=args.reviewer_ready,
    )
    write_real_outputs(result, args.output_dir)
    print(json.dumps({key: value for key, value in result.items()
                      if key not in {"ledger", "monthly_pnl", "twins"}},
                     indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
