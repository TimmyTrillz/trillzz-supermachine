"""Replay saved recent Nasdaq signals at $25 planned risk without changing entries."""
from datetime import date
import json

import run as prior

HERE = prior.HERE


def run_sensitivity():
    output = {}
    for feed in ("HISTDATA", "METAQUOTES"):
        for year in (2025, 2026):
            key = f"{feed}-{year}"
            path = HERE / f"RECENT-FADE-{key}.json"
            original = json.loads(path.read_text(encoding="utf-8"))
            days = [date.fromisoformat(row["date"]) for row in original["day_log"][-original["rows"]:]]
            checks = {}
            for variant in ("original", "combined"):
                rows = [row | {"margin_per_lot": row["margin_per_lot"] * 10 / 25}
                        for row in original["fill_ledger"][variant] if row["mode"] == "stress"]
                baseline = prior.account_runs(rows, days, .01)
                if baseline != original["results"][variant]["stress_0.01_25"]["accounts"]:
                    raise ValueError(f"The $50 reference no longer reproduces for {key} {variant}")
                checks[variant] = prior.account_runs(rows, days, .01, risk_budget=25.)
            output[key] = dict(ledger_sha256=prior.sha(path), **checks)
    return output


if __name__ == "__main__":
    result = run_sensitivity()
    path = HERE / "RECENT-FADE-RISK25.json"
    path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
