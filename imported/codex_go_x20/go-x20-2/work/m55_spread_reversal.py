import argparse
from datetime import date
import json
from pathlib import Path
import sys
from types import SimpleNamespace

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
ENGINE = ROOT.parent / "go-x20" / "work"
sys.path.insert(0, str(ENGINE))
from daily_breakout import Quotes, load_month
from followup_replay import settle
from session_replay import NEW_YORK, at, digest, utc, weekdays

OUT = ROOT / "outputs"
SPEC = OUT / "m55-audusd-spread-spec.txt"
STARTS = ("May–July 2026", "August–October 2026")
MODELS = {"base": (250, 1.4, 0.2), "stress": (1000, 1.4, 0.5)}
CLOCKS = 12_600


def causal(ticks, timestamps, tolerance):
    index = np.searchsorted(ticks.t, timestamps, side="right") - 1
    safe = np.maximum(index, 0)
    return safe, (index >= 0) & (timestamps - ticks.t[safe] <= tolerance)


def scan(day, ticks):
    opening = at(day, 8, NEW_YORK)
    grid = opening + 1000 * np.arange(CLOCKS + 30)
    current, fresh = causal(ticks, grid, 2000)
    anchor, anchor_ok = causal(ticks, grid - 10_000, 5000)
    minute_grid = opening + 60_000 * np.arange(-5, 211)
    ref, ref_ok = causal(ticks, minute_grid, 5000)
    refs = np.lib.stride_tricks.sliding_window_view(ref, 5)[(grid-opening)//60_000]
    refs_ok = np.lib.stride_tricks.sliding_window_view(ref_ok, 5)[(grid-opening)//60_000]
    spread = ticks.ask - ticks.bid
    twice_mid = ticks.ask + ticks.bid
    baseline = np.median(spread[refs], axis=1)
    causal_ok = fresh & anchor_ok & refs_ok.all(axis=1)
    move = twice_mid[current] - twice_mid[anchor]
    spike = causal_ok & (spread[current] >= np.maximum(120, 3*baseline)) & (abs(move) >= 400)
    covered = int(np.count_nonzero(causal_ok[:CLOCKS]))
    shock_indices = np.flatnonzero(spike[:CLOCKS])
    signal = None
    resume = 0
    for i in shock_indices:
        if i < resume:
            continue
        resume = i + 31
        seconds = np.arange(i+1, resume)
        normal = seconds[fresh[seconds] & (spread[current[seconds]] <= max(1.25*baseline[i], 50))]
        if not len(normal):
            continue
        j = normal[0]
        direction = 1 if move[i] > 0 else -1
        residual = int(twice_mid[current[j]] - twice_mid[anchor[i]]) * direction
        if residual >= 300:
            signal = {"index": int(j), "side": -direction, "spike_utc": utc(grid[i]),
                      "decision_utc": utc(grid[j]), "spike_spread_pips": float(spread[current[i]]/100),
                      "baseline_spread_pips": float(baseline[i]/100),
                      "spike_displacement_pips": float(move[i]/200),
                      "remaining_displacement_pips": residual/200,
                      "decision_spread_pips": float(spread[current[j]]/100)}
            break
    return SimpleNamespace(grid=grid, usable=covered, spike=spike,
                           valid=causal_ok, spread=spread[current], signal=signal,
                           raw_spike_clocks=len(shock_indices))


def bounds(ticks, enter):
    exit_at = enter + 115_000
    result = {}
    for model, (latency, *_rest) in MODELS.items():
        a, b = np.searchsorted(ticks.t, [enter+latency, exit_at+latency])
        if (b >= len(ticks) or a >= b or ticks.t[a] > enter+5000
                or ticks.t[b] > exit_at+5000 or ticks.t[b]-ticks.t[a] > 120_000):
            return None, f"{model} fill deadline or holding cap"
        if np.diff(ticks.t[a:b+1]).max() > 15_000:
            return None, f"{model} quote gap over 15 seconds"
        result[model] = [int(a), int(b)]
    return result, None


def preflight(days, ticks):
    scans = {day: scan(day, ticks[day]) for day in days if day in ticks}
    ledger = []
    for day in days:
        period = STARTS[int(day.month >= 8)]
        s = scans.get(day)
        eligible = s is not None and s.usable >= 11_340
        row = {"date": day.isoformat(), "period": period, "coverage_pass": eligible,
               "causal_clocks": s.usable if s else 0, "raw_spike_clocks": s.raw_spike_clocks if s else 0,
               "signal": s.signal if s else None, "controls": []}
        ledger.append(row)
        if not eligible or s.signal is None:
            row["status"] = "session coverage" if not eligible else "no signal"
            continue
        j = s.signal["index"]
        fills, reason = bounds(ticks[day], s.grid[j])
        if reason:
            row["status"] = reason
            continue
        row["bounds"] = fills
        ordered = sorted(days, key=lambda d: (abs(d-day), d))
        for other in ordered:
            if (other == day or other.weekday() != day.weekday()
                    or (other.month >= 8) != (day.month >= 8) or other not in scans):
                continue
            c = scans[other]
            if (c.usable < 11_340 or not c.valid[j] or c.spike[max(0, j-30):j+1].any()
                    or abs(int(c.spread[j]) - int(s.spread[j])) > 20):
                continue
            control_fills, reason = bounds(ticks[other], c.grid[j])
            if not reason:
                row["controls"].append({"date": other.isoformat(), "bounds": control_fills,
                                        "decision_utc": utc(c.grid[j]),
                                        "decision_spread_pips": float(c.spread[j]/100)})
                if len(row["controls"]) == 3:
                    break
        row["status"] = "matched" if row["controls"] else "no covered matched control"
    return ledger


def play(rows, ticks):
    def leg(row, side):
        quotes = ticks[date.fromisoformat(row["date"])]
        bid, ask = quotes.bid / 1e6, quotes.ask / 1e6
        market = SimpleNamespace(t=quotes.t, bid=bid, ask=ask, mid=(bid+ask)/2)
        return {model: settle(market, side, *row["bounds"][model], fee, slip)
                for model, (_, fee, slip) in MODELS.items()}

    matched = [row for row in rows if row["status"] == "matched"]
    for row in matched:
        side = row["signal"]["side"]
        row["models"] = leg(row, side)
        for control in row["controls"]:
            control["models"] = leg(control, side)
        for model, result in row["models"].items():
            control_pips = np.mean([control["models"][model]["net"] for control in row["controls"]])
            result["paired_control_pips"] = float(control_pips)
            result["paired_uplift_pips"] = float(result["net"] - control_pips)
    return matched


def outcome(rows, model):
    equity = high = drawdown = 0.0
    legs = [row["models"][model] for row in rows]
    for result in legs:
        drawdown = max(drawdown, high-equity-result["equity_min"], result["within_drawdown"])
        high = max(high, equity+result["equity_max"])
        equity += result["net"]
    best = max(range(len(legs)), key=lambda i: legs[i]["net"])
    uplift = sum(leg["paired_uplift_pips"] for leg in legs)
    return {"days": len(rows), "net_usd": equity/10, "paired_uplift_usd": uplift/10,
            "matched_control_usd": (equity-uplift)/10, "tick_drawdown_usd": drawdown/10,
            "best_signal_date": rows[best]["date"], "best_signal_usd": legs[best]["net"]/10,
            "net_without_best_usd": (equity-legs[best]["net"])/10,
            "uplift_without_best_usd": (uplift-legs[best]["paired_uplift_pips"])/10}


def save(name, data):
    path = OUT / f"m55-audusd-{name}.json"
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False)+"\n", encoding="utf-8")
    temporary.replace(path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--replay", action="store_true")
    args = parser.parse_args()
    days = list(weekdays(date(2026, 5, 1), date(2026, 10, 31)))
    ticks, provenance = {}, []
    frozen = {p.name: digest(p) for p in (SPEC, Path(__file__), ENGINE/"daily_breakout.py",
                                           ENGINE/"followup_replay.py", ENGINE/"session_replay.py")}
    for month in range(5, 11):
        raw, metadata = load_month("AUDUSD", 2026, month)
        provenance.append(metadata)
        for day in (d for d in days if d.month == month):
            opening = at(day, 8, NEW_YORK)
            a, b = np.searchsorted(raw.t, [opening-360_000, opening+12_810_000])
            if a < b:
                ticks[day] = Quotes(raw.t[a:b].copy(), raw.bid[a:b].copy(), raw.ask[a:b].copy())
        print(metadata["archive"], metadata["raw_rows"], "raw rows", flush=True)
    ledger = preflight(days, ticks)
    data = {"mechanism": "SON-SCR-M12 / M55 v1", "m23_status": "BLOCKED", "holdout_opened": False,
            "returns_opened": False, "hashes": frozen, "sources": provenance,
            "reproduction": "python work/m55_spread_reversal.py --replay",
            "preflight": {}, "daily_ledger": ledger}
    for period in STARTS:
        rows = [row for row in ledger if row["period"] == period]
        covered = sum(row["coverage_pass"] for row in rows)
        matched = sum(row["status"] == "matched" for row in rows)
        data["preflight"][period] = {
            "weekdays": len(rows), "covered_days": covered,
            "spike_days": sum(row["coverage_pass"] and row["raw_spike_clocks"] > 0 for row in rows),
            "signal_days_on_covered_sessions": sum(row["coverage_pass"] and row["signal"] is not None
                                                   for row in rows),
            "executable_signal_days": sum("bounds" in row for row in rows), "matched_days": matched,
            "covered_days_shortfall": max(0, 45-covered), "matched_days_shortfall": max(0, 20-matched)}
    passes = all(not (p["covered_days_shortfall"] or p["matched_days_shortfall"])
                 for p in data["preflight"].values())
    data["decision"] = "PREFLIGHT PASS" if passes else "BLOCKED"
    save("preflight", data)
    print(data["decision"], json.dumps(data["preflight"], ensure_ascii=False), flush=True)
    if not (passes and args.replay):
        return
    matched = play(ledger, ticks)
    groups = {period: [row for row in matched if row["period"] == period] for period in STARTS}
    groups["pooled"] = matched
    results = {period: {model: outcome(rows, model) for model in MODELS} for period, rows in groups.items()}
    passes = (all(results[p]["base"]["net_usd"] > 0 and results[p]["stress"]["net_usd"] > 0
                  and results[p]["stress"]["paired_uplift_usd"] > 0 for p in STARTS)
              and results["pooled"]["stress"]["tick_drawdown_usd"] <= 30)
    data.update(returns_opened=True, results=results, decision="PASS" if passes else "FAIL")
    save("results", data)
    print(data["decision"], json.dumps(results, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
