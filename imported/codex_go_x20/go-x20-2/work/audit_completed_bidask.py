"""Audit saved development artifacts, without opening any quote archives."""
from collections import Counter
import csv
from hashlib import sha256
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
REVIEW = ROOT.parent / "go-x20/outputs"
KIT = ROOT.parents[1] / "2026-11-25/new-chat/outputs/trillzz-autonomy-kit"
LEGACY = ROOT.parents[1] / "2026-11-20/trillzz-supermachine-local-windows-execution-first/outputs"


def read(path):
    return json.loads(path.read_bytes())


def same(a, b):
    if not math.isclose(a, b, abs_tol=1e-7):
        raise ValueError(f"ledger and report differ: {a} versus {b}")


def blocks(ledger, partitions, net, summaries, metric):
    values = {}
    for label, included in partitions.items():
        amount = math.fsum(net(row) for row in ledger if included(row))
        same(amount, summaries[label][metric])
        values[label] = amount
    return values


def add(reviewed, path, name, net, gates, **details):
    failed = [key for key, value in gates.items() if value is False]
    if not failed and min(net.values()) > 0:
        raise ValueError(f"{name} needs individual baseline/eligibility review")
    reviewed.append({"experiment": name, "artifact": str(path.relative_to(ROOT.parent)),
                     "sha256": sha256(path.read_bytes()).hexdigest(), "stressed_net": net,
                     "failed_gates": failed, **details})


def core():
    reviewed = []
    path = REVIEW / "backtest-results.json"
    data = read(path)
    trades = read(REVIEW / "trade-ledger.json")
    for name, result in data["strategies"].items():
        for exit_rule, passed in result["passes"].items():
            net = {k: result[k]["exits"][exit_rule]["stress"]["net_pips"]
                   for k in ("may_jul", "aug_oct")}
            if any(t["strategy"] == name for t in trades):
                for label, before_august in (("may_jul", True), ("aug_oct", False)):
                    values = [t["outcomes"][f"{exit_rule}/stress"]["net"] for t in trades
                              if t["strategy"] == name and (t["risk_date"] < "2026-08") == before_august]
                    same(math.fsum(values), net[label])
            add(reviewed, path, f"{name}, {exit_rule}", net, {"frozen_screen": passed}, currency="pips")
    for name in ("daily-fx-breakout-results.json", "daily-fx-mean-reversion-results.json",
                 "daily-fx-carry-results.json", "daily-fx-carry-trend-results.json"):
        path = REVIEW / name
        x = read(path)
        books = x.get("symbols") or {name: x.get("trend", x)}
        unit = "net_pips" if "symbols" in x else "net_usd"
        for book, record in books.items():
            net = {}
            for label, group in record["cohorts"].items():
                net[label] = math.fsum(r["models"]["stress"][unit] for r in group["ledger"] if "models" in r)
                same(net[label], group["models"]["stress"][unit])
            add(reviewed, path, book, net, record["gates"], currency=unit.removeprefix("net_"))
    for name in ("eurusd-us-short-confirmation.json", "eurusd-london-fix-test.json"):
        path = REVIEW / name
        x = read(path)
        periods = {k: x["primary"][k] for k in ("first", "second")}
        partitions = {k: lambda row, p=p: row["qualifies"] and p["start"] <= row["date"] <= p["end"]
                      for k, p in periods.items()}
        net = blocks(x["trade_ledger"], partitions, lambda row: row["models"]["stress_1000ms"]["net"],
                     {k: p["models"]["stress_1000ms"] for k, p in periods.items()}, "net_pips")
        add(reviewed, path, name, net, x["gate_details"], currency="pips")
    for name, split in (("eurusd-quote-tightening-results.json", "2026-08"),
                        ("eurusd-quote-confirmation-results.json", "2025-10")):
        path = REVIEW / name
        x = read(path)
        periods = {k: p for k, p in x["development_results"].items() if k != "pooled"}
        partitions = {p: lambda r, j=j: bool(r["candidate"]) and (r["date"] < split) == (j == 0)
                      for j, p in enumerate(periods)}
        net = blocks(x["signal_and_trade_ledger"], partitions,
                     lambda r: r["paths"][str(r["candidate"])]["stress"]["net"],
                     {k: p["candidate"]["stress"] for k, p in periods.items()}, "net_pips")
        add(reviewed, path, name, net, x["gates"], currency="pips")
    for name in ("fx-relative-strength-results.json", "fx-yen-shock-results.json"):
        path = REVIEW / name
        x = read(path)
        net, baseline, drawdown, trades_by_block, controls = {}, {}, {}, {}, {}
        for label, period in x["cohorts"].items():
            for book, target in (("candidate", net), ("baseline", baseline)):
                run = period[book]
                target[label] = math.fsum(t["models"]["stress"]["net_usd"] for t in run["trades"])
                same(target[label], run["models"]["stress"]["net_usd"])
            marked = period["candidate"]["models"]["stress"]
            drawdown[label] = max(v["path_peak_usd"]-v["low_usd"] for v in marked["daily"].values())
            same(drawdown[label], marked["max_drawdown_usd"])
            trades_by_block[label] = len(period["candidate"]["trades"])
            control = period["controls"]
            controls[label] = control.get("empirical_p", control.get("empirical_rank_p"))
        same(sum(net.values()), x["combined"]["candidate"]["stress"]["net_usd"])
        add(reviewed, path, name, net, x.get("development_gates", x.get("gates")),
            currency="USD", stressed_baseline_usd=baseline, stressed_tick_drawdown_usd=drawdown,
            stressed_pooled_drawdown_usd=x["combined"]["candidate"]["stress"]["max_drawdown_usd"],
            trades=trades_by_block, control_p=controls)
    return reviewed


def local(reviewed):
    for name in ("audusd-london-open-fade", "audusd-session-disagreement", "audusd-tbill-calendar"):
        path = OUT / f"{name}-results.json"
        x = read(path)
        net, baseline = {}, {}
        for year in ("2023", "2024"):
            group = [r for r in x["ledger"] if r["date"].startswith(year) and "results" in r]
            for method, target in (("strategy", net), ("baseline", baseline)):
                target[year] = math.fsum(r["results"][method]["stress"]["net"] for r in group)/10
                same(target[year], x["results"][year]["stress"][method]["net_usd"])
        add(reviewed, path, name, net, x.get("gates", {"frozen_screen": x["decision"] != "REJECTED"}),
            currency="USD", stressed_baseline_usd=baseline)
    for name, container, key, mode in (
        ("m01-usdchf-momentum-results.json", "results", "net_usd", "stress"),
        ("m14-eur-gbp-catchup-results.json", "blocks", "net_pips", "stress_1000ms"),
        ("vix-usdcad-development-results.json", None, "net_pips", "stress"),
    ):
        path = OUT / name
        x = read(path)
        groups = (x[container] if container else {k: x[k] for k in ("jan_may", "jun_oct")})
        net = {}
        ranges = {"mar_may": ("2026-03", "2026-06"), "feb_may": ("2026-02", "2026-06"),
                  "jan_may": ("2026-01", "2026-06"), "jun_oct": ("2026-06", "2026-11")}
        for label, group in groups.items():
            if label == "pooled":
                continue
            start, end = ranges[label]
            if container == "results":
                subset = [r for r in x["ledger"] if start <= r["trade_date"] < end and r.get("executions")]
                net[label] = math.fsum(r["executions"][str(r["direction"])][mode]["net_usd"]
                                       for r in subset if r.get("direction")
                                       and "net_usd" in r["executions"][str(r["direction"])][mode])
                same(net[label], group[mode][key])
            elif container == "blocks":
                net[label] = math.fsum(r["models"][mode]["net"] for r in x["ledger"] if start <= r["date"] < end)
                same(net[label], group["candidate"][mode][key])
            else:
                net[label] = math.fsum(r["models"][mode]["net"] for r in x["ledger"]
                                       if start <= r["date"] < end and r.get("signal") and "models" in r)
                same(net[label], group["metrics"][mode][key])
        add(reviewed, path, name, net, x["gates"], currency=key.removeprefix("net_"))


def main():
    reviewed = core()
    local(reviewed)
    reports = [read(p) for p in (KIT / "evidence/research-candidates").rglob("report.json")]
    report_counts = Counter(r["decision"] for r in reports)
    both_positive = [r["candidate_id"] for r in reports
                     if all(r.get("results", {}).get(b, {}).get("net_pips", 0) > 0 for b in ("is", "oos"))]
    assert not both_positive and set(report_counts) <= {"RESEARCH_ONLY_NOT_VALIDATED", "NO_GO"}
    legacy = read(LEGACY / "issue27-multi-mechanism-screen.json")
    assert legacy["funded_deployment"] == "NO_GO"
    assert all(float(row["net_overlapping_shadow_event_sum_usd_NOT_PORTFOLIO_PNL"]) < 0
               for row in legacy["runs"])
    registry_path = Path.home() / "Downloads/TRILLZZ_SHARED_REGISTRY/SHARED_REGISTRY.csv"
    with registry_path.open(encoding="utf-8-sig", newline="") as handle:
        registry = list(csv.DictReader(handle))
    cpi = read(REVIEW / "eurusd-cpi-release-manifest-2018-2023.json")
    evidence = {
        "decision": "NO QUALIFYING CANDIDATE", "holdout_opened": False, "new_replay_run": False,
        "treasury_bill_calendar_rule": "CLOSED",
        "audit_scope": "Completed local Codex bid/ask results, kit report index, legacy screen and shared registry context.",
        "completed_comparisons": reviewed, "kit_report_statuses": dict(report_counts),
        "kit_positive_both_reported_periods": both_positive,
        "shared_registry": {"sha256": sha256(registry_path.read_bytes()).hexdigest(),
                            "records": len(registry),
                            "independently_validated": sum(r["independently_validated"] == "YES" for r in registry)},
        "legacy_screen": {"comparisons": len(legacy["runs"]), "source_type": "bid/ask OHLC",
                          "verdict": legacy["funded_deployment"]},
        "single_next_input_gap": {"description": "Timestamped pre-release U.S. headline CPI-U MoM survey medians",
                                  "development": "2018–2023 EUR/USD CPI release manifest",
                                  "checks": cpi["checks"],
                                  "export_schema": "go-x20/outputs/eurusd-cpi-consensus-export-request.txt"},
        "reproduce": "python -B work/audit_completed_bidask.py",
    }
    (OUT / "completed-bidask-audit.json").write_text(json.dumps(evidence, indent=2)+"\n", encoding="utf-8")
    print(evidence["decision"], len(reviewed), "comparison rows", dict(report_counts))


if __name__ == "__main__":
    main()
