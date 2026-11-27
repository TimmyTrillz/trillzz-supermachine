"""Summarize the single preregistered H1 gate and compare native fills if available."""
import csv
import json
import sys
from datetime import date
from pathlib import Path

folder = Path(__file__).resolve().parent
sys.path.insert(0, str(folder.parent / "v2"))
from compare import replay, scenario

START, SLICE, END = date(2023, 1, 2), date(2025, 1, 1), date(2026, 11, 1)
out = folder / "artifacts"


def trade_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return {row[0][:10]: row for row in csv.reader(stream) if len(row) >= 14 and row[2] == "closed"}


def run_window(start):
    baseline, days = scenario(out / "h1-pullback-baseline.csv", start, END)
    stress, _ = scenario(out / "h1-pullback-stress.csv", start, END, stress=True)
    missed, _ = scenario(out / "h1-pullback-stress.csv", start, END, stress=True, disruptions=True)
    pace = baseline["trades"] * 365.2425 / (END-start).days
    result = {"baseline": baseline, "stress": stress, "stress_missed_fills": missed,
              "start": str(start), "end_exclusive": str(END),
              "fills_annualized": round(pace, 2), "years_for_100_fills": round(100/pace, 2) if pace else None}
    if start == SLICE:
        passed = (
            baseline["expectancy_usd"] is not None and baseline["expectancy_usd"] > 0
            and stress["expectancy_usd"] is not None and stress["expectancy_usd"] > 0
            and (baseline["profit_factor"] is None or baseline["profit_factor"] >= 1.20)
        )
        result["development_gate_passed"] = passed
        if passed:
            result["challenge_and_funded_development_replay"] = replay.summarize(days)
    return result


def reconcile():
    path = out/"native-baseline.csv"
    if not path.exists():
        return {"status": "native audit unavailable"}
    native, raw = trade_rows(path), trade_rows(out/"h1-pullback-baseline.csv")
    shared = sorted(native.keys() & raw.keys())
    field_names = ("entry_timestamp", "direction", "entry_price", "exit_price", "stop_price", "volume")
    samples = [{"date": d.replace(".","-"),
                "native_values": native[d][3:9], "replay_values": raw[d][3:9],
                "native_price_pnl": float(native[d][12]), "replay_price_pnl": float(raw[d][12])}
               for d in shared]
    return {
        "status": "compared",
        "native_closed_trade_dates": len(native),
        "replay_closed_trade_dates": len(raw),
        "shared_trade_dates": len(shared),
        "matching_entry_stop_volume": sum(
            [row["native_values"][i] for i in (0,1,2,4,5)] == [row["replay_values"][i] for i in (0,1,2,4,5)]
            for row in samples),
        "matching_price_pnl_to_one_cent": sum(
            abs(row["native_price_pnl"] - row["replay_price_pnl"]) < 0.01001 for row in samples),
        "native_only_dates": sorted(native.keys()-raw.keys()),
        "replay_only_dates": sorted(raw.keys()-native.keys()),
        "value_fields": field_names,
        "shared_trades": samples,
    }


def main():
    full, comparable = run_window(START), run_window(SLICE)
    v2 = scenario(folder.parent/"v2/artifacts/ipc/pullback-baseline.csv", SLICE, END)[0]
    data = {"full_development": full, "comparable_development": comparable, "v2_pullback_comparable": v2,
            "native_reconciliation": reconcile(), "final_validation": "sealed from 2026-11-01"}
    history = out/"native-history-reconciliation.json"
    if history.exists():
        report = json.loads(history.read_text())
        data["archived_native_fill_and_h1_reconciliation"] = {
            field: report[field] for field in
            ("v3_replay_trades", "h1_gates_verified", "same_entry_as_native_v2",
             "entry_stop_volume_matches", "pnl_matches_within_one_cent")
        }
    (out/"summary.json").write_text(json.dumps(data,indent=2)+"\n",encoding="utf-8")
    for name, result in (("2023–2026",full),("2025–2026",comparable)):
        print(name,{k: [result[k][x] for x in
              ("trades","net_usd","expectancy_usd","profit_factor","intraday_drawdown_usd")]
              for k in ("baseline","stress","stress_missed_fills")})
    print("Pace",full["fills_annualized"],"fills per year")
    print("Native check",{k:v for k,v in data["native_reconciliation"].items() if k != "shared_trades"})


if __name__ == "__main__":
    main()
