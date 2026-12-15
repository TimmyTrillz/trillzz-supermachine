from datetime import timedelta
import json
from pathlib import Path
import sys

import numpy as np

from daily_breakout import (
    BEGIN, COHORTS, END, OUTPUT, WARMUP, Trade, UNITS_PER_PIP,
    digest, drawdown_and_days, load_tick_days, model_combine, paired_fill,
    spot_mid, summarize_bar, utc, weekdays,
)

MODELS = {
    "spread_only": (0, 0.0, 0.0, 0.0),
    "base_no_swap": (250, 0.7, 0.2, 0.0),
    "base": (250, 0.7, 0.2, 0.5),
    "stress": (1000, 0.7, 0.5, 1.0),
    "severe": (1000, 0.7, 1.0, 1.5),
}
SYMBOLS = ("USDCHF", "USDCAD")
SPEC = OUTPUT/"daily-fx-mean-reversion-spec.txt"
STAGE = Path(__file__).resolve().parent


def signals(feeds, bars, days, start, end):
    terminal = max(weekdays(start, end))
    history = []
    previous = None
    position, pending = None, None
    trades, diagnostics, missed = [], {}, []
    for i, day in enumerate(days):
        if day > terminal:
            break
        if day >= start:
            if position:
                fill, opened_i, signal_day, target = position
                if pending is None and previous is not None:
                    s = previous[1]
                    target_hit = s >= target if fill.side > 0 else s <= target
                    if target_hit:
                        pending = "mean reached at daily close"
                if pending is None and i-opened_i >= 5:
                    pending = "five-weekday cap"
                if pending:
                    close = paired_fill(day, 8, -fill.side, feeds, MODELS)
                    if close:
                        trades.append(Trade(fill, close, signal_day, pending))
                        position, pending = None, None
                    else:
                        missed.append({"date": day.isoformat(), "reason": "pending exit retry"})
            elif previous is not None and len(history) >= 21:
                signal_day, value = previous
                preceding = history[-21:-1]
                closes = np.asarray([p[1] for p in preceding], dtype=float)
                mean, std = float(closes.mean()), float(closes.std(ddof=0))
                if std > 0:
                    z = (value-mean)/std
                    if abs(z) >= 2:
                        side = 1 if z < 0 else -1
                        opening = paired_fill(day, 8, side, feeds, MODELS)
                        if opening:
                            position = opening, i, signal_day, mean
                            diagnostics[day] = {
                                "z_score": z, "mean": mean/2e6, "stdev": std/2e6,
                                "signal_mid_close": value/2e6,
                                "lookback_closes": [[d.isoformat(), q/2e6] for d,q in preceding],
                            }
                        else:
                            missed.append({"date": day.isoformat(), "reason": "unfilled entry"})
            if day == terminal and position:
                fill, _, signal_day, _ = position
                close = paired_fill(day, 16, -fill.side, feeds, MODELS)
                if close is None:
                    raise ValueError(f"Missing mandatory terminal fill on {day}")
                trades.append(Trade(fill, close, signal_day, "period end"))
        bar = bars[day][0]
        previous = (day, bar[2]) if bar is not None else None
        if previous is not None:
            history.append(previous)
    return trades, diagnostics, missed


def analyze(symbol):
    all_days = list(weekdays(WARMUP, END))
    feeds, source = load_tick_days(symbol, all_days)
    bars = {day: summarize_bar(day, feed, monday_feed=True) for day, feed in feeds.items()}
    meta = {}
    for label,(start,end) in COHORTS.items():
        dates = list(weekdays(start,end))
        trades, setups, missed = signals(feeds, bars, all_days, start, end)
        ledger, groups = [], {}
        for t in trades:
            gross_mid = (spot_mid(feeds[t.exit.day],t.exit.indices["spread_only"]) -
                         spot_mid(feeds[t.enter.day],t.enter.indices["spread_only"]))
            ledger.append({
                "entry_day": t.enter.day.isoformat(), "exit_day": t.exit.day.isoformat(),
                "signal_day": t.signal_bar.isoformat(), "intended_entry_utc": utc(t.enter.stamp),
                "intended_exit_utc": utc(t.exit.stamp), "side": t.enter.side,
                "reason": t.exit_reason, "calendar_days_held": (t.exit.day-t.enter.day).days,
                "midquote_net": gross_mid*t.enter.side/UNITS_PER_PIP,
                "signal": setups[t.enter.day], "models": {},
            })
        for model in MODELS:
            groups[model], marks = drawdown_and_days(
                trades, feeds, dates, model, MODELS, commission_from_usd=True)
            for item, mark in zip(ledger, marks):
                item["models"][model] = mark
        meta[label] = {"start": start.isoformat(), "end": end.isoformat(),
                       "trades": len(trades), "ledger": ledger, "models": groups,
                       "midquote_net_pips": sum(t["midquote_net"] for t in ledger),
                       "invalid_bars": {d.isoformat(): bars[d][1] for d in dates if bars[d][1]},
                       "unfilled_orders": missed, "scheduled_weekdays": len(dates)}
    full = model_combine(*[b["models"] for b in meta.values()], MODELS)
    gates = {
        "base_stress_positive_both_blocks": all(
            b["models"][m]["net_pips"]>0 for b in meta.values() for m in ("base","stress")),
        "five_trades_every_block": all(b["trades"]>=5 for b in meta.values()),
        "stressed_max_drawdown_300_pips": full["stress"]["max_drawdown_pips"]<=300,
        "stressed_95pct_bootstrap_lower_above_zero": full["stress"]["bootstrap_daily_mean_ci95"][0]>0,
    }
    return {"archive_provenance":source,"cohorts":meta,"full":full,
            "gates":gates,"passes":all(gates.values())}


def assemble():
    result = {"spec_sha256":digest(SPEC), "cost_model":MODELS, "symbols":{}}
    for s in SYMBOLS:
        result["symbols"][s] = json.loads((STAGE/f"mean-reversion-{s}.json").read_text())
    (OUTPUT/"daily-fx-mean-reversion-results.json").write_text(
        json.dumps(result,indent=2,allow_nan=False),encoding="utf-8")


if __name__=="__main__":
    symbol = sys.argv[1]
    if symbol == "assemble":
        assemble()
    else:
        assert symbol in SYMBOLS
        result = analyze(symbol)
        print(symbol,result["gates"],result["full"]["stress"],flush=True)
        (STAGE/f"mean-reversion-{symbol}.json").write_text(
            json.dumps(result,indent=2,allow_nan=False),encoding="utf-8")

