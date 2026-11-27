"""Preflight and score the frozen same-clock midpoint-update comparison."""

import argparse
from collections import Counter, defaultdict, deque
from datetime import date, datetime, time
from fractions import Fraction
import importlib.util
import json
from pathlib import Path
from statistics import mean


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
ART = HERE / "artifacts"
ARCHIVE = ROOT / "london-fix-study/run.py"
spec = importlib.util.spec_from_file_location("london_fix", ARCHIVE)
london = importlib.util.module_from_spec(spec)
spec.loader.exec_module(london)
common = london.collect
common.ART = ART
CALENDAR, NEWS = london.CALENDAR, london.NEWS
INPUTS = (HERE / "PROTOCOL.md", HERE / "run.py", ARCHIVE, *london.INPUTS[2:])
SIGNAL_FIELDS = ("up_changes", "down_changes", "score", "threshold", "signal_group")
PRE_FIELDS = (*common.PRE_FIELDS, *SIGNAL_FIELDS)
common.OUT_FIELDS = (*common.OUT_FIELDS, *SIGNAL_FIELDS)
YEARS = (date.fromisoformat(common.END) - date.fromisoformat(common.START)).days / 365.2425


def clocks(day):
    local = datetime.combine(day, time(8, 30), london.LONDON)
    utc_ms = int(local.timestamp()) * 1000
    offset = 3 if local.astimezone(london.NEW_YORK).dst() else 2
    return utc_ms, utc_ms + offset * 3_600_000


def formation(day, coverage, history):
    utc, start = clocks(day)
    midpoint, entry = start + 900_000, start + 1_800_000
    shared = {"date": str(day), "quarter": f"{day.year}-Q{(day.month-1)//3+1}",
              "weekday": day.weekday()}
    first, last, events = coverage
    left, right = utc - 900_000, utc + 4_535_000
    np = common.np
    if left < first or right > last:
        return shared, "calendar_uncovered", None
    if np.searchsorted(events, left) < np.searchsorted(events, right, side="right"):
        return shared, "high_impact_news", None
    times, bid, ask = common.tape(start - 10_000, entry + 29_999)
    anchors = np.array([start, midpoint, entry])
    indexes = np.searchsorted(times, anchors) - 1
    if np.any(indexes < 0) or np.any(times[indexes] < anchors - 10_000):
        return shared, "formation_quote_missing", None
    a, b, c = indexes
    mids = bid + ask
    diffs = np.diff(mids[b:c+1])
    up, down = int(np.count_nonzero(diffs > 0)), int(np.count_nonzero(diffs < 0))
    shared.update(move_points2=int(mids[c]-mids[a]), up_changes=up, down_changes=down)
    if up + down < 30:
        return shared, "too_few_midpoint_changes", None
    score = Fraction(up-down, up+down)
    shared["score"] = str(score)
    status = "warmup"
    if len(history) == 40:
        threshold = sorted(history)[25]
        event = abs(score) > threshold
        shared.update(threshold=str(threshold), signal_group="event" if event else "control",
                      slot="open" if event else "control")
        if event:
            shared["direction"] = 1 if score > 0 else -1
        status = "eligible"
    history.append(abs(score))
    return shared, status, (times[c+1:], bid[c+1:], ask[c+1:])


def candidate_rows(dates, coverage):
    history = deque(maxlen=40)
    for day in dates:
        shared, status, tape = formation(day, coverage, history)
        for scenario, cap in common.LIMITS.items():
            row = {**shared, "scenario": scenario, "status": status}
            if status == "eligible":
                times, bid, ask = tape
                passed = common.np.flatnonzero(ask-bid <= cap)
                if passed.size:
                    i = passed[0]
                    row.update(entry_ms=int(times[i]), entry_bid=int(bid[i]), entry_ask=int(ask[i]))
                else:
                    row["status"] = "entry_quote_missing"
            yield row


def small(row):
    return abs(int(row["move_points2"])) < 40


def match(events, controls):
    pool = defaultdict(dict)
    for c in controls:
        pool[c["quarter"], small(c)][c["date"]] = c
    for e in events:
        candidates = pool[e["quarter"], small(e)]
        event_day = date.fromisoformat(e["date"])

        def rank(c):
            return (abs(c["move_points2"]-e["move_points2"]), c["weekday"] != e["weekday"],
                    abs((event_day-date.fromisoformat(c["date"])).days), c["date"])

        if not candidates:
            continue
        c = min(candidates.values(), key=rank)
        gap = rank(c)[0]
        if gap <= 30:
            candidates.pop(c["date"])
            c["direction"] = e["direction"]
            yield {"scenario": e["scenario"], "event_date": e["date"], "control_date": c["date"],
                   "quarter": e["quarter"], "move_gap_pips": gap/20}


def preflight():
    dates = [date.fromisoformat(r["date"]) for r in common.read_csv(CALENDAR)]
    if len(dates) != 961 or dates != sorted(set(dates)) or not (
        common.START <= str(dates[0]) <= str(dates[-1]) < common.END
    ):
        raise RuntimeError("Unexpected development calendar")
    rows = list(candidate_rows(dates, london.read_events(NEWS)))
    pairs = []
    manifest = {"calendar_dates": len(dates), "scenarios": {}}
    for scenario in common.LIMITS:
        eligible = [r for r in rows if r["scenario"] == scenario and r["status"] == "eligible"]
        events = [r for r in eligible if r["slot"] == "open"]
        controls = [r for r in eligible if r["slot"] == "control"]
        selected = list(match(events, controls))
        pairs.extend(selected)
        for control in controls:
            if "direction" not in control:
                control["status"] = "unused_control"
        manifest["scenarios"][scenario] = {
            "event_entries": len(events), "control_entries": len(controls), "pairs": len(selected),
            "match_rate": len(selected)/len(events) if events else 0,
            "annualized_event_entries": len(events)/YEARS, "events_by_year": london.counts_by_year(events),
            "small_move_events": sum(map(small, events)),
            "small_move_pairs": sum(small(r) and "direction" in r for r in controls),
        }
    pre, pairs_file = ART / "preflight.csv", ART / "frozen-matches.csv"
    common.save_csv(pre, PRE_FIELDS, rows)
    common.save_csv(pairs_file, common.PAIR_FIELDS, pairs)
    manifest["hashes"] = {p.name: common.checksum(p) for p in (pre, pairs_file)}
    (ART / "preflight-manifest.json").write_text(json.dumps(manifest, indent=2)+"\n")
    print(json.dumps(manifest, indent=2))


def verify_preflight():
    manifest = json.loads((ART / "preflight-manifest.json").read_text())
    for name in ("preflight.csv", "frozen-matches.csv"):
        if common.checksum(ART / name) != manifest["hashes"][name]:
            raise RuntimeError(f"Preflight hash mismatch for {name}")
    eligible = [r for r in common.read_csv(ART / "preflight.csv") if r["status"] == "eligible"]
    pairs = common.read_csv(ART / "frozen-matches.csv")
    for row in eligible:
        if not common.START <= row["date"] < common.END:
            raise RuntimeError("Entry date outside development")
        _, start = clocks(date.fromisoformat(row["date"]))
        decision = start + 1_800_000
        if not decision <= int(row["entry_ms"]) < decision+30_000:
            raise RuntimeError("Entry outside its frozen window")
    for scenario in common.LIMITS:
        events = [r for r in eligible if r["slot"] == "open" and r["scenario"] == scenario]
        coverage = sum(p["scenario"] == scenario for p in pairs)/len(events) if events else 0
        if coverage < .60 or (scenario == "stress" and min(london.counts_by_year(events).values()) < 50):
            raise RuntimeError(f"Frozen preflight gate failed for {scenario}. Forward quotes stay sealed.")


def summarize():
    summary = london.load_archived("summarize")
    summary.ART = ART
    summary.main()
    path = ART / "summary.json"
    report = json.loads(path.read_text())
    rows = summary.read("outcomes.csv")
    pair_rows = summary.read("paired-outcomes.csv")
    for scenario, metrics in report["scenarios"].items():
        eligible = [r for r in rows if r["status"] == "eligible" and r["scenario"] == scenario]
        events = {r["date"]: r for r in eligible if r["slot"] == "open"}
        controls = {r["date"]: r for r in eligible if r["slot"] == "control"}
        intact = [(events[p["event_date"]], controls[p["control_date"]], float(p["net_increment_pips"]))
                  for p in pair_rows if p["scenario"] == scenario and p["net_increment_pips"]]
        metrics["mean_absolute_formation_gap_pips"] = (
            mean(abs(int(e["move_points2"])-int(c["move_points2"]))/20 for e,c,_ in intact) if intact else None
        )
        metrics["mean_signed_event_minus_control_move_pips"] = (
            mean((int(e["move_points2"])-int(c["move_points2"]))/20 for e,c,_ in intact) if intact else None
        )
        metrics["by_direction"] = {
            label: summary.describe([r for r in events.values() if int(r["direction"]) == sign])
            for label, sign in (("long", 1), ("short", -1))
        }
        small_events = [r for r in events.values() if small(r)]
        small_pairs = [delta for e,_,delta in intact if small(e)]
        metrics["small_move"] = {"events": summary.describe(small_events), "pairs": len(small_pairs),
                                 "net_increment_pips": mean(small_pairs) if small_pairs else None}
    stress = report["scenarios"]["stress"]
    report["gates"]["at_least_50_stressed_outcomes_each_year"] = all(
        y["all_events"]["n"] >= 50 for y in stress["by_year"].values()
    )
    report["advance_to_ea_design"] = all(report["gates"].values())
    path.write_text(json.dumps(report, indent=2)+"\n")
    print(json.dumps(report["gates"], indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("preflight", "outcomes", "summarize"))
    parser.add_argument("--terminal", default="C:/Program Files/MetaTrader 5/terminal64.exe")
    args = parser.parse_args()
    pins = (HERE / "frozen-inputs.sha256").read_text().splitlines()
    if pins != [f"{common.checksum(p)}  {p.relative_to(ROOT).as_posix()}" for p in INPUTS]:
        raise RuntimeError("Frozen inputs or code changed")
    if args.stage != "preflight":
        verify_preflight()
    if args.stage == "summarize":
        summarize()
        return
    ART.mkdir(exist_ok=True)
    if not common.mt5.initialize(args.terminal, timeout=30000):
        raise RuntimeError(common.mt5.last_error())
    try:
        account = common.mt5.account_info()
        symbol = common.mt5.symbol_info("EURUSD")
        if not account or account.server != "MetaQuotes-Demo":
            raise RuntimeError("Expected MetaQuotes-Demo history")
        if symbol is None or symbol.digits != 5 or symbol.trade_contract_size != 100000:
            raise RuntimeError("Unexpected EUR/USD contract")
        (preflight if args.stage == "preflight" else common.outcomes)()
    finally:
        common.mt5.shutdown()


if __name__ == "__main__":
    main()
