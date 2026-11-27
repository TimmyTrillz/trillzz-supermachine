"""Compare the frozen candidates and v1 with the same USD trade accounting."""
import argparse
import csv
import json
import statistics
import sys
from collections import Counter, defaultdict
from datetime import date, datetime
from pathlib import Path

folder = Path(__file__).resolve().parent
sys.path.insert(0, str(folder.parent))
import analyze_replay as replay


def rounded(value):
    return round(value, 4) if value is not None else None


def stats(trades):
    closed = list(trades)
    pnls = [trade.pnl for trade in closed]
    gross_profit = sum(max(0, pnl) for pnl in pnls)
    gross_loss = -sum(min(0, pnl) for pnl in pnls)
    top_wins = sorted((pnl for pnl in pnls if pnl > 0), reverse=True)[:5]
    balance = peak = drawdown = 0.0
    longest = consecutive = 0
    for trade in closed:
        drawdown = max(drawdown, peak - balance - trade.low, trade.intraday_dd)
        peak = max(peak, balance + trade.high)
        balance += trade.pnl
        consecutive = consecutive + 1 if trade.pnl < 0 else 0
        longest = max(longest, consecutive)
    return {
        "trades": len(closed),
        "net_usd": rounded(sum(pnls)),
        "expectancy_usd": rounded(statistics.mean(pnls) if pnls else None),
        "profit_factor": rounded(gross_profit / gross_loss if gross_loss else None),
        "win_rate": rounded(sum(pnl > 0 for pnl in pnls) / len(pnls) if pnls else None),
        "intraday_drawdown_usd": rounded(drawdown),
        "consecutive_losses": longest,
        "top_five_gross_win_fraction": rounded(sum(top_wins) / gross_profit if gross_profit else None),
        "net_without_top_five_usd": rounded(sum(pnls) - sum(top_wins)),
    }


def audit(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return [row for row in csv.reader(stream) if len(row) >= 4]


def scenario(path, start, end, stress=False, disruptions=False):
    rows = audit(path)
    trades = replay.read_audit(path, stress, 14) if any(r[2] == "closed" for r in rows) else {}
    days = [(day, trades.get(day)) for day in replay.weekdays(start, end)]
    disruption_counts = None
    if disruptions:
        days, disruption_counts = replay.stress_fill_outages(days)
    daily = dict(days)
    years, quarters, sides = defaultdict(list), defaultdict(list), defaultdict(list)
    for day, trade in days:
        if trade is not None:
            years[str(day.year)].append(trade)
            quarters[f"{day.year}-Q{(day.month-1)//3+1}"].append(trade)
    exits, flags, skipped = Counter(), Counter(), Counter()
    exit_breakdown = defaultdict(list)
    price_pnl = 0.0
    for row in rows:
        session = datetime.strptime(row[1], replay.STAMP).date()
        if not start <= session < end:
            continue
        flags[row[2]] += 1
        if row[2] == "closed" and daily.get(session) is not None:
            exit_kind = {"3": "ea_exit", "4": "stop", "5": "target"}.get(row[13], row[13])
            exits[exit_kind] += 1
            trade = daily[session]
            sides["long" if row[4] == "1" else "short"].append(trade)
            exit_breakdown[exit_kind].append(trade)
            price_pnl += float(row[12])
        if row[2] == "skip":
            skipped[row[3]] += 1
    result = stats(trade for _, trade in days if trade is not None)
    result.update(
        years={key: stats(values) for key, values in years.items()},
        quarters={key: stats(values) for key, values in quarters.items()},
        directions={key: stats(values) for key, values in sides.items()},
        exits=dict(exits),
        exit_breakdown={key: stats(values) for key, values in exit_breakdown.items()},
        historical_price_pnl_before_modeled_fees_usd=rounded(price_pnl),
        audit_counts=dict(flags), skip_reasons=dict(skipped),
        disruptions=disruption_counts,
    )
    return result, days


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start", type=date.fromisoformat, default=date(2025, 1, 1))
    parser.add_argument("--end", type=date.fromisoformat, default=date(2026, 11, 1))
    parser.add_argument("--output", type=Path, default=folder / "artifacts/comparison.json")
    parser.add_argument("--candidate-audits", type=Path, default=folder / "artifacts/ipc")
    args = parser.parse_args()
    start, end = args.start, args.end
    if start >= end or end > date(2026, 11, 1):
        parser.error("Development comparison must finish by the frozen validation boundary")
    local = args.candidate_audits
    control = folder.parent / "artifacts"
    paths = {
        "v1": (control / "stellar-filtered-audit.csv", control / "stellar-stress-audit.csv"),
        "pullback": (local / "pullback-baseline.csv", local / "pullback-stress.csv"),
        "reversal": (local / "reversal-baseline.csv", local / "reversal-stress.csv"),
    }
    comparison = {}
    for key, (base_path, stress_path) in paths.items():
        baseline, days = scenario(base_path, start, end)
        stress, _ = scenario(stress_path, start, end, stress=True)
        disruption, _ = scenario(stress_path, start, end, stress=True, disruptions=True)
        gross_factor = baseline["profit_factor"]
        credible = (baseline["expectancy_usd"] is not None and baseline["expectancy_usd"] > 0
                    and stress["expectancy_usd"] is not None and stress["expectancy_usd"] > 0
                    and (gross_factor is None or gross_factor >= 1.20))
        item = {"baseline": baseline, "stress": stress, "stress_missed_fills": disruption,
                "verdict": "gather more evidence" if credible else "reject"}
        if credible:
            item["challenge_and_funded_development_replay"] = replay.summarize(days)
        comparison[key] = item
    result = {"window": {"start": str(start), "end_exclusive": str(end)},
              "classification": "development", "candidate_audit_directory": local.name,
              "comparisons": comparison}
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print("strategy         trades   expectancy    PF     drawdown   streak   stress E   missed E   verdict")
    for key, item in comparison.items():
        b, s, d = (item[field] for field in ("baseline", "stress", "stress_missed_fills"))
        fmt = lambda value: f"{value:.2f}" if value is not None else "n/a"
        print(f"{key:16} {b['trades']:6}   {fmt(b['expectancy_usd']):>10}  {fmt(b['profit_factor']):>5}"
              f" {fmt(b['intraday_drawdown_usd']):>12} {b['consecutive_losses']:8}"
              f" {fmt(s['expectancy_usd']):>10} {fmt(d['expectancy_usd']):>10}   {item['verdict']}")


if __name__ == "__main__":
    main()
