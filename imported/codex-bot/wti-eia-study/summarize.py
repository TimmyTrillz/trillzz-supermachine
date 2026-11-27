"""Apply the frozen WTI screening gates to the dated replay artifacts."""
import importlib.util
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("wti_eia_replay", HERE / "replay.py")
source = importlib.util.module_from_spec(spec)
spec.loader.exec_module(source)


def mean(rows, key):
    return round(float(np.mean([r[key] for r in rows])), 6) if rows else None


def summary():
    years, matches = {}, []
    for y in source.YEARS:
        coverage = json.loads((HERE / f"{y}-COVERAGE.json").read_text())
        screen = json.loads((HERE / f"{y}-SCREEN.json").read_text())
        result = dict(coverage=coverage["release_coverage_gate"],
                      regular=coverage["regular_events"], covered=coverage["covered_regular"],
                      controls=coverage["covered_controls"])
        if screen:
            pairs = screen["pairs"]
            matches.extend(pairs)
            result.update(eligible_signals=screen["candidate_release_sessions"], matched=len(pairs),
                          event_o=mean(pairs,"event_response"), control_o=mean(pairs,"control_response"),
                          uplift_o=mean(pairs,"paired_o"), spread_blocked=len(screen["spread_blocked"]))
            result["costs"] = {
                key: dict(net=a["net"], fills=len(a["trades"]), max_gap=a["maximum_gap"],
                          equity_low=a["lowest_equity"], daily_low=a["worst_intraday"],
                          outcome=a["status"]) for key,a in screen["costs"].items()}
            primary = result["costs"]["14_0.01"]
            result["profit"] = primary["net"] > 0 and primary["outcome"] == "sample_ended"
            result["frequency"] = primary["max_gap"] is not None and primary["max_gap"]["days"] < 30
        years[y] = result
    band = source.bootstrap_interval(matches)
    matched_control = (band is not None and band[0] > 0 and all(
        v.get("matched",0) >= 15 and v.get("uplift_o",0) > 0 for v in years.values()))
    all_pass = matched_control and all(
        v["coverage"] and v.get("profit",False) and v.get("frequency",False) for v in years.values())
    return dict(years=years, pooled=dict(pairs=len(matches), uplift_o=mean(matches,"paired_o"),
                                       interval90=band), directional_gate=matched_control,
                earned_holdouts=all_pass)


if __name__ == "__main__":
    output = summary()
    rendered = json.dumps(output, indent=2)
    (HERE / "DECISION.json").write_text(rendered+"\n", encoding="utf-8")
    print(rendered, flush=True)
