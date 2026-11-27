"""Preflight NDX-TREND-VOL-V1 on Dukascopy daily bars only.

This is not a scored backtest. It reports indicator/sizing/frequency gates and
an explicitly optimistic, path-based MFE ceiling. The source bars are not
16:00 New York bars; no 2021+ files are loaded.
"""
from __future__ import annotations

import csv
import hashlib
import json
import lzma
import math
import statistics
import struct
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "data" / "daily_approximation"
REC = struct.Struct(">IIIIIf")
SCALE = 1000.0
CONTRACT = 10.0
LOT_MIN = 0.01
LOT_STEP = 0.01
RISK_CAP = 25.0
AGG_RISK = 50.0
NOTIONAL_CAP = 10_000.0
MARGIN_CAP = 1_250.0
CHALLENGE_LEVERAGE = 25.0
DAILY_LOSS = 100.0
EQUITY_FLOOR = 4_700.0
SPREAD_POINTS_PER_SIDE = 2.0
SLIPPAGE_POINTS_PER_SIDE = 1.0
COMMISSION_RATE_PER_SIDE = 0.00004  # 0.004%, owner-stipulated stress
FINANCE_BASE = 0.08
FINANCE_STRESS = 0.16
MAX_HOLD_TRADING_DAYS = 20
FINANCE_EQUIVALENT_DAYS_AT_MAX_HOLD = 28  # 20 weekdays with Friday x3


def read_year(year: int, side: str) -> tuple[dict[date, dict], dict]:
    path = DATA / str(year) / f"{side}.bi5"
    packed = path.read_bytes()
    raw = lzma.decompress(packed)
    if not raw or len(raw) % REC.size:
        raise ValueError(f"Bad candle record length: {path}")
    rows = {}
    for off, op, cl, lo, hi, vol in (REC.unpack_from(raw, i) for i in range(0, len(raw), REC.size)):
        day = date(year, 1, 1) + timedelta(seconds=off)
        rows[day] = {
            "open": op / SCALE, "close": cl / SCALE, "low": lo / SCALE,
            "high": hi / SCALE, "volume": float(vol),
        }
    meta = {"path": str(path.relative_to(HERE)), "sha256": hashlib.sha256(packed).hexdigest(),
            "records": len(rows), "first": min(rows).isoformat(), "last": max(rows).isoformat()}
    return rows, meta


def load_bars():
    sides = {"BID": {}, "ASK": {}}
    metadata = []
    for year in range(2014, 2021):
        for side in ("BID", "ASK"):
            rows, meta = read_year(year, side)
            sides[side].update(rows)
            metadata.append(meta)
    common = sorted(sides["BID"].keys() & sides["ASK"].keys())
    bars = []
    for d in common:
        b, a = sides["BID"][d], sides["ASK"][d]
        # Daily file carries calendar dates, including closed days. Do not
        # treat zero-volume/flat weekends and exchange holidays as sessions.
        active = d.weekday() < 5 and (b["volume"] > 0 or a["volume"] > 0) and (
            b["high"] > b["low"] or a["high"] > a["low"])
        if not active:
            continue
        bars.append({
            "date": d,
            "open": (b["open"] + a["open"]) / 2,
            "high": (b["high"] + a["high"]) / 2,
            "low": (b["low"] + a["low"]) / 2,
            "close": (b["close"] + a["close"]) / 2,
            "bid_low": b["low"], "ask_open": a["open"],
            "observed_spread_close": a["close"] - b["close"],
        })
    return bars, metadata, sides


def rolling_indicators(bars):
    closes = [x["close"] for x in bars]
    tr = []
    rets = [None]
    for i, bar in enumerate(bars):
        prev = closes[i - 1] if i else bar["close"]
        tr.append(max(bar["high"] - bar["low"], abs(bar["high"] - prev), abs(bar["low"] - prev)))
        if i:
            rets.append(math.log(closes[i] / closes[i - 1]))
    atr = [None] * len(bars)
    if len(bars) >= 20:
        atr[19] = sum(tr[:20]) / 20
        for i in range(20, len(bars)):
            atr[i] = (atr[i - 1] * 19 + tr[i]) / 20
    vol20 = [None] * len(bars)
    for i in range(20, len(bars)):
        sample = [rets[j] for j in range(i - 19, i + 1)]
        vol20[i] = statistics.stdev(sample)
    med252 = [None] * len(bars)
    for i in range(251, len(bars)):
        vals = [vol20[j] for j in range(i - 251, i + 1) if vol20[j] is not None]
        if len(vals) == 252:
            med252[i] = statistics.median(vals)
    sma100 = [None] * len(bars)
    for i in range(99, len(bars)):
        sma100[i] = sum(closes[i - 99:i + 1]) / 100
    signal = [bool(sma100[i] is not None and med252[i] is not None and
                   closes[i] > sma100[i] and vol20[i] < med252[i])
              for i in range(len(bars))]
    return atr, vol20, med252, sma100, signal


def cost_per_lot(entry: float, stop_distance: float, hold_days: int, rate: float = FINANCE_STRESS) -> float:
    notional = entry * CONTRACT
    movement = stop_distance * CONTRACT
    execution = 2 * (SPREAD_POINTS_PER_SIDE + SLIPPAGE_POINTS_PER_SIDE) * CONTRACT
    commission = notional * 2 * COMMISSION_RATE_PER_SIDE
    finance_days = max(0, hold_days + math.floor(hold_days / 5) * 2)
    finance = notional * rate * finance_days / 365.0
    return movement + execution + commission + finance


def volume_at_risk(entry: float, stop_distance: float, hold_days: int = 20) -> tuple[float, dict]:
    # Build the conservative sizing loss per one full lot; include 16% finance
    # for the maximum scheduled hold, Friday triple swap, execution, and fees.
    per_lot = cost_per_lot(entry, stop_distance, hold_days, FINANCE_STRESS)
    notional_lot = entry * CONTRACT
    risk_lots = RISK_CAP / per_lot if per_lot > 0 else 0
    notional_lots = NOTIONAL_CAP / notional_lot if notional_lot > 0 else 0
    margin_lots = MARGIN_CAP * CHALLENGE_LEVERAGE / notional_lot if notional_lot > 0 else 0
    aggregate_lots = AGG_RISK / per_lot if per_lot > 0 else 0
    raw = min(risk_lots, notional_lots, margin_lots, aggregate_lots)
    lots = math.floor((raw + 1e-12) / LOT_STEP) * LOT_STEP
    feasible = lots + 1e-9 >= LOT_MIN
    return (lots if feasible else 0.0), {
        "loss_per_lot_to_stop_usd": per_lot,
        "min_lot_risk_usd": per_lot * LOT_MIN,
        "min_lot_notional_usd": notional_lot * LOT_MIN,
        "min_lot_margin_usd": notional_lot * LOT_MIN / CHALLENGE_LEVERAGE,
        "max_lots_risk": risk_lots, "max_lots_notional": notional_lots,
        "max_lots_margin": margin_lots, "max_lots_aggregate": aggregate_lots,
        "feasible": feasible,
    }


def block_preflight(name, start, end, bars, atr, vol20, med252, signal, estimate_ceiling=True):
    idx_by_date = {b["date"]: i for i, b in enumerate(bars)}
    weekdays = sum(1 for d in (start + timedelta(days=n) for n in range((end - start).days + 1)) if d.weekday() < 5)
    signal_indices = [i for i, b in enumerate(bars)
                      if start <= b["date"] <= end and signal[i] and i + 1 < len(bars) and bars[i + 1]["date"] <= end]
    # Track an optimistic schedule from the frozen filter/time exits only;
    # stop hits are deliberately not used as trading outcomes in this preflight.
    signal_set = set(signal_indices)
    entry_records = []
    next_allowed = -1
    candidate_signal_count = len(signal_indices)
    for si in signal_indices:
        ei = si + 1
        if ei < next_allowed:
            continue
        if not (start <= bars[ei]["date"] <= end):
            continue
        if atr[si] is None or not math.isfinite(atr[si]):
            continue
        entry = bars[ei]["ask_open"]
        stop_distance = 2.0 * atr[si]
        lots, size = volume_at_risk(entry, stop_distance)
        if lots < LOT_MIN:
            entry_records.append({"signal": bars[si]["date"], "entry": bars[ei]["date"],
                                  "lots": 0.0, "size_infeasible": True, "size": size,
                                  "stop_points": stop_distance})
            continue
        # Approximate schedule length: first filter-false close after entry,
        # exited at following daily open; else time stop after 20 sessions.
        exit_i = min(ei + MAX_HOLD_TRADING_DAYS, len(bars) - 1)
        exit_reason = "time_20d"
        for j in range(ei, min(ei + MAX_HOLD_TRADING_DAYS + 1, len(bars))):
            if not signal[j]:
                exit_i = min(j + 1, len(bars) - 1)
                exit_reason = "filter_false_next_open"
                break
        hold = max(1, exit_i - ei)
        record = {"signal": bars[si]["date"], "entry": bars[ei]["date"],
                  "exit_approx": bars[exit_i]["date"], "lots": round(lots, 8),
                  "size_infeasible": False, "stop_points": stop_distance,
                  "hold_trading_days_approx": hold, "exit_reason_schedule_only": exit_reason,
                  "size": size}
        if estimate_ceiling:
            # Deliberately optimistic preflight ceiling: maximum midpoint high
            # over the planned window, ignoring stop path order. This is not
            # candidate P&L and can only screen impossibility, not establish edge.
            hi_i = min(ei + MAX_HOLD_TRADING_DAYS, len(bars) - 1)
            max_high = max(bars[j]["high"] for j in range(ei, hi_i + 1))
            entry_ask = bars[ei]["ask_open"]
            max_move_points = max(0.0, max_high - entry_ask)
            # Ceiling cost uses maximum holding period, regardless of schedule
            # exit; this is intentionally cost-adverse.
            costs = cost_per_lot(entry_ask, 0.0, MAX_HOLD_TRADING_DAYS, FINANCE_STRESS)
            gross = max_move_points * CONTRACT * lots
            cost_usd = costs * lots
            record["mfe_ceiling_net_usd"] = gross - cost_usd
            record["mfe_ceiling_gross_usd"] = gross
            record["max_hold_stress_cost_usd"] = cost_usd
        entry_records.append(record)
        next_allowed = exit_i + 1  # no re-entry on exit session

    feasible = [r for r in entry_records if not r["size_infeasible"]]
    infeasible = [r for r in entry_records if r["size_infeasible"]]
    projected = len(feasible) / weekdays * 180 if weekdays else 0.0
    ceiling_values = [r["mfe_ceiling_net_usd"] for r in feasible if estimate_ceiling]
    med_hold = statistics.median([r["hold_trading_days_approx"] for r in feasible]) if feasible else None
    avg_entry = statistics.median([bars[idx_by_date[r["entry"]]]["ask_open"] for r in feasible]) if feasible else None
    finance_base = avg_entry * CONTRACT * LOT_MIN * FINANCE_BASE * FINANCE_EQUIVALENT_DAYS_AT_MAX_HOLD / 365 if avg_entry else None
    finance_stress = avg_entry * CONTRACT * LOT_MIN * FINANCE_STRESS * FINANCE_EQUIVALENT_DAYS_AT_MAX_HOLD / 365 if avg_entry else None
    projected_180_floor = math.floor(projected)
    return {
        "block": name, "start": start.isoformat(), "end": end.isoformat(),
        "calendar_weekdays": weekdays, "signal_days_with_next_entry_in_block": candidate_signal_count,
        "executable_scheduled_fills_upper_bound": len(feasible),
        "size_infeasible": len(infeasible),
        "size_infeasible_share_of_entry_qualified_signals": len(infeasible) / candidate_signal_count if candidate_signal_count else None,
        "fills_per_180_weekdays_upper_bound": projected,
        "projected_booked_fills_180_floor": projected_180_floor,
        "400_target_hurdle_per_fill_usd": 400 / projected_180_floor if projected_180_floor else None,
        "monthly_fills_approx": len(feasible) / ((end.year - start.year + 1) * 12),
        "net_per_trade_needed_for_1pct_month_usd": 50 / (len(feasible) / ((end.year - start.year + 1) * 12)) if feasible else None,
        "net_per_trade_needed_for_2pct_month_usd": 100 / (len(feasible) / ((end.year - start.year + 1) * 12)) if feasible else None,
        "median_stop_points": statistics.median([r["stop_points"] for r in feasible]) if feasible else None,
        "median_stop_dollars_at_min_lot": statistics.median([r["stop_points"] * CONTRACT * LOT_MIN for r in feasible]) if feasible else None,
        "median_hold_trading_days_schedule_only": med_hold,
        "swap_per_max_20day_hold_at_min_lot_8pct_usd": finance_base,
        "swap_per_max_20day_hold_at_min_lot_16pct_usd": finance_stress,
        "best_case_mean_net_per_trade_ceiling_usd": statistics.mean(ceiling_values) if ceiling_values else None,
        "best_case_median_net_per_trade_ceiling_usd": statistics.median(ceiling_values) if ceiling_values else None,
        "best_case_ceiling_clears_400_hurdle": bool(ceiling_values and projected_180_floor and statistics.mean(ceiling_values) >= 400 / projected_180_floor),
        "drawdown_assessment": "not measured without scoring actual outcomes; $300 floor equals 12 x $25 initial-risk units",
        "trade_records": entry_records,
    }


def main():
    bars, metadata, sides = load_bars()
    atr, vol20, med252, sma100, signal = rolling_indicators(bars)
    blocks = [
        ("A_2015_2017", date(2015, 1, 1), date(2017, 12, 31)),
        ("B_2018_2020", date(2018, 1, 1), date(2020, 12, 31)),
    ]
    reports = [block_preflight(n, s, e, bars, atr, vol20, med252, signal) for n, s, e in blocks]
    # Signal-independent 20-session RMS of log returns for the power/cost gate.
    closes = [b["close"] for b in bars]
    dates = [b["date"] for b in bars]
    rms_rows = []
    for _, start, end in blocks:
        vals = []
        for i, d in enumerate(dates):
            if start <= d <= end and i + MAX_HOLD_TRADING_DAYS < len(closes):
                vals.append(math.log(closes[i + MAX_HOLD_TRADING_DAYS] / closes[i]))
        rms = math.sqrt(sum(x * x for x in vals) / len(vals)) if vals else None
        rms_rows.append({"block": start.isoformat() + ".." + end.isoformat(),
                         "20_session_log_return_rms": rms, "observations": len(vals)})
    weekdays = 0
    missing_calendar = []
    for year in range(2015, 2021):
        for d in (date(year, 1, 1) + timedelta(days=n) for n in range(366 if year % 4 == 0 else 365)):
            if d.year == year and d.weekday() < 5:
                weekdays += 1
                if d not in sides["BID"] or d not in sides["ASK"]:
                    missing_calendar.append(d.isoformat())
    out = {
        "label": "daily-bar research approximation: daily candles, not 16:00 New York bars",
        "symbol": "USATECHIDXUSD", "price_scale_assumption": SCALE,
        "source": "Dukascopy BID/ASK daily candles, one annual file per side",
        "owner_risk": {"equity_floor": EQUITY_FLOOR, "daily_loss": DAILY_LOSS,
                       "risk_per_trade": RISK_CAP, "aggregate_open_risk": AGG_RISK,
                       "gross_notional": NOTIONAL_CAP, "margin": MARGIN_CAP,
                       "lot_min_step_assumption": [LOT_MIN, LOT_STEP]},
        "costs": {"spread_points_per_side": SPREAD_POINTS_PER_SIDE,
                  "slippage_points_per_side": SLIPPAGE_POINTS_PER_SIDE,
                  "commission_rate_per_side": COMMISSION_RATE_PER_SIDE,
                  "financing_annual_base": FINANCE_BASE,
                  "financing_annual_stress": FINANCE_STRESS,
                  "triple_swap": "Friday; max 20 trading-day hold approximated as 28 charge-days"},
        "coverage": {"file_metadata": metadata, "missing_weekdays_in_2015_2020": missing_calendar,
                     "active_bid_ask_sessions": len(bars),
                     "closed_or_flat_dates_excluded": len(set(sides["BID"]) & set(sides["ASK"])) - len(bars)},
        "power_proxy": {"family_tests_lower_bound": 1000,
                        "K_alpha_0_05_bonferroni_plus_0_84": 4.72,
                        "rms_rows": rms_rows},
        "blocks": reports,
        "preregistration_status": "not sealed; development preflight only; 2021+ not loaded",
    }
    (HERE / "PREFLIGHT-DAILY.json").write_text(json.dumps(out, indent=2, default=str) + "\n", encoding="utf-8")
    with (HERE / "PREFLIGHT-TRADES-CEILING.csv").open("w", newline="", encoding="utf-8") as f:
        fields = sorted({k for r in reports for t in r["trade_records"] for k in t})
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in reports:
            for t in r["trade_records"]:
                w.writerow({k: (v.isoformat() if hasattr(v, "isoformat") else v) for k, v in t.items()})
    for r in reports:
        summary = {k: v for k, v in r.items() if k != "trade_records"}
        print(json.dumps(summary, sort_keys=True))
    print(f"wrote {HERE / 'PREFLIGHT-DAILY.json'}")


if __name__ == "__main__":
    main()
