"""Audit development-only EUR/USD movement and executable round-trip costs."""

from collections import Counter, defaultdict
from datetime import date
import importlib.util
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
ART = HERE / "artifacts"
TAPE = ROOT / "cash-open-study/collect.py"
spec = importlib.util.spec_from_file_location("cash_tape", TAPE)
common = importlib.util.module_from_spec(spec)
spec.loader.exec_module(common)
from replay_ticks import epoch_ms, london_stamp, read_events, server_clock


CALENDAR = ROOT / "cash-open-study/artifacts/calendar-opportunities.csv"
NEWS = ROOT / "artifacts/stellar-news.csv"
INPUTS = (HERE / "PROTOCOL.md", HERE / "run.py", TAPE, ROOT / "v4/replay_ticks.py", CALENDAR, NEWS)
CLOCKS = (9, 12, 15)
YEARS = (2023, 2024, 2025, 2026)
SEALED = date(2026, 11, 1)
HORIZON = 1_800_000
np = common.np


def read_window(day, hour, coverage):
    minute = hour * 60
    utc = epoch_ms(london_stamp(day, minute))
    broker = server_clock(day, minute)
    left, right = utc - 900_000, utc + 2_735_000
    first, last, news = coverage
    base = {"date": str(day), "london_clock": f"{hour:02}:00", "utc_clock_ms": utc}
    skip = None
    if left < first or right > last:
        skip = "calendar_uncovered"
    elif np.searchsorted(news, left) < np.searchsorted(news, right, side="right"):
        skip = "high_impact_news"
    else:
        # A missing or spread-ineligible entry never needs a later tape query.
        times, bid, ask = common.tape(broker, broker + 29_999)
        entries = {}
        for scenario, limit in common.LIMITS.items():
            valid = np.flatnonzero(ask-bid <= limit)
            if valid.size:
                i = valid[0]
                entries[scenario] = (int(times[i]), int(bid[i]), int(ask[i]))
        if entries:
            first_entry = min(q[0] for q in entries.values())
            last_exit = max(q[0] for q in entries.values()) + HORIZON + 5_000
            holding_times, holding_bid, holding_ask = common.tape(first_entry, last_exit)
    for scenario in common.LIMITS:
        row = {**base, "scenario": scenario}
        if skip:
            yield {**row, "status": skip}
            continue
        if scenario not in entries:
            reason = "entry_spread_ineligible" if times.size else "entry_quote_missing"
            yield {**row, "status": reason}
            continue
        start, entry_bid, entry_ask = entries[scenario]
        row.update(entry_ms=start, entry_bid=entry_bid, entry_ask=entry_ask)
        horizon = start + HORIZON
        i = int(np.searchsorted(holding_times, horizon))
        if i == len(holding_times) or holding_times[i] > horizon + 5_000:
            yield {**row, "status": "exit_quote_missing"}
            continue
        finish = int(holding_times[i])
        path = holding_times[np.searchsorted(holding_times, start, side="right"):i+1]
        max_gap = int(np.diff(path, prepend=start).max())
        row.update(exit_ms=finish, max_gap_ms=max_gap)
        if max_gap > 60_000:
            yield {**row, "status": "path_gap_over_60s"}
            continue
        exit_bid, exit_ask = int(holding_bid[i]), int(holding_ask[i])
        # Twenty units per pip preserves half-pipette precision for midpoints.
        spread_in, spread_out = entry_ask-entry_bid, exit_ask-exit_bid
        cost_units = spread_in + spread_out + 28 + (20 + spread_in if scenario == "stress" else 0)
        move_units = abs(exit_bid + exit_ask - entry_bid - entry_ask)
        yield {
            **row, "status": "usable", "exit_bid": exit_bid, "exit_ask": exit_ask,
            "entry_spread_pips": spread_in/10, "exit_spread_pips": spread_out/10,
            "break_even_pips": cost_units/20, "absolute_midpoint_move_pips": move_units/20,
            "move_to_cost": move_units/cost_units,
            "at_least_one_cost": move_units >= cost_units, "at_least_two_cost": move_units >= 2*cost_units,
        }


def describe(rows):
    usable = [row for row in rows if row["status"] == "usable"]
    n = len(usable)
    result = {"scheduled": len(rows), "usable": n, "usable_rate": n/len(rows),
              "statuses": dict(Counter(row["status"] for row in rows))}
    if n:
        for key in ("entry_spread_pips", "exit_spread_pips", "break_even_pips",
                    "absolute_midpoint_move_pips", "move_to_cost"):
            result[key] = dict(zip(("p25", "median", "p75"),
                                   map(float, np.percentile([r[key] for r in usable], [25, 50, 75]))))
    for key in ("at_least_one_cost", "at_least_two_cost"):
        count = sum(r[key] for r in usable)
        result[key] = {"count": count, "rate": count/n if n else 0.0}
    return result


def summarize(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[row["london_clock"], row["scenario"]].append(row)
    out = {}
    for (clock, scenario), group in groups.items():
        all_dates = describe(group)
        annual = {str(y): describe([r for r in group if r["date"].startswith(str(y))]) for y in YEARS}
        info = {"pooled": all_dates, "by_year": annual}
        if scenario == "stress":
            gates = {
                "min_50_usable_every_year": all(a["usable"] >= 50 for a in annual.values()),
                "pooled_min_50_percent_at_two_cost": all_dates["at_least_two_cost"]["rate"] >= .50,
                "each_year_min_40_percent_at_two_cost": all(
                    a["at_least_two_cost"]["rate"] >= .40 for a in annual.values()
                ),
            }
            info.update(gates=gates, clears_feasibility=all(gates.values()))
        out.setdefault(clock, {})[scenario] = info
    return out


def main():
    pins = (HERE / "frozen-inputs.sha256").read_text().splitlines()
    if pins != [f"{common.checksum(p)}  {p.relative_to(ROOT).as_posix()}" for p in INPUTS]:
        raise RuntimeError("Frozen inputs or code changed")
    dates = [date.fromisoformat(row["date"]) for row in common.read_csv(CALENDAR)]
    if len(dates) != 961 or sorted(set(dates)) != dates or not date(2023, 1, 2) <= dates[0] <= dates[-1] < SEALED:
        raise RuntimeError("Calendar outside the frozen sample")
    coverage = read_events(NEWS)
    if not common.mt5.initialize("C:/Program Files/MetaTrader 5/terminal64.exe", timeout=30000):
        raise RuntimeError(common.mt5.last_error())
    try:
        account, symbol = common.mt5.account_info(), common.mt5.symbol_info("EURUSD")
        if not account or account.server != "MetaQuotes-Demo":
            raise RuntimeError("Expected MetaQuotes-Demo history")
        if symbol is None or symbol.digits != 5 or symbol.trade_contract_size != 100_000:
            raise RuntimeError("Unexpected EUR/USD contract")
        rows = []
        for hour in CLOCKS:
            rows.extend(row for day in dates for row in read_window(day, hour, coverage))
            print(f"Finished {hour:02}:00 London", flush=True)
    finally:
        common.mt5.shutdown()
    ART.mkdir(exist_ok=True)
    log = ART / "windows.jsonl"
    log.write_text("".join(json.dumps(row)+"\n" for row in rows), encoding="utf-8")
    report = {"sealed_from": str(SEALED), "calendar_dates": len(dates),
              "windows_log_sha256": common.checksum(log), "windows": summarize(rows)}
    (ART / "summary.json").write_text(json.dumps(report, indent=2)+"\n", encoding="utf-8")
    for clock, group in report["windows"].items():
        stress = group["stress"]
        print(clock, stress["pooled"]["usable"], stress["pooled"]["at_least_two_cost"], stress["gates"])


if __name__ == "__main__":
    main()
