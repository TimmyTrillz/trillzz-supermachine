"""Recover whole sessions under fixed quality-only source priority."""
import argparse
from datetime import date
import json
from pathlib import Path
import sys

from sp500_retest import HERE, OPEN, EXIT, NEWS_FILES, allowed_news, bars, clock, execute
from sp500_retest import quote_coverage, replay, screen, sha, signal_for


def mirrored(path):
    import duckdb

    results = {}
    news = [screen.sealed_news(NEWS_FILES["2021"])]
    connection = duckdb.connect()
    for stamp in ("2021-06-10", "2021-06-15"):
        day = date.fromisoformat(stamp)
        utc, broker = clock(day, OPEN)
        end = clock(day, EXIT + 1)[0]
        quote = connection.execute(
            """SELECT epoch_ms(timestamp) AS ts,bid_price,ask_price FROM read_parquet(?)
               WHERE timestamp>=make_timestamp_ms(?) AND timestamp<make_timestamp_ms(?)
                 AND bid_price>0 AND isfinite(bid_price) AND isfinite(ask_price)
                 AND ask_price>=bid_price ORDER BY timestamp""", (str(path), utc, end)).fetchnumpy()
        q = quote["ts"] + broker - utc, quote["bid_price"], quote["ask_price"]
        b = bars(q, OPEN, day) if len(q[0]) else None
        defects = quote_coverage(q, b, day)
        fill = None
        if not defects:
            _, signal = signal_for("sp500", q, b, day)
            if signal is not None:
                minute, side, stop = signal
                if allowed_news(day, minute, news, exit_minute=EXIT) == "clear":
                    result = execute("US500", q, clock(day, minute)[1], clock(day, EXIT)[1], side, stop, "stress")
                    if result:
                        fill = dict(date=stamp, leg="sp500", minute=minute, stop=stop, **result)
        results[stamp] = dict(defects=defects, ticks=len(q[0]), fill=fill)
    connection.close()
    return results


def recover(year, third):
    paths = [HERE / f"SP500-RETEST-{year}{suffix}-RESULTS.json" for suffix in ("", "-METAQUOTES")]
    primary, alternate = (json.loads(path.read_text(encoding="utf-8")) for path in paths)
    histories = [result["coverage"]["sessions"] for result in (primary, alternate)]
    days = [row["date"] for row in histories[0]]
    if days != [row["date"] for row in histories[1]]:
        raise ValueError(f"Mismatched fixed dates for {year}")
    indexed = [{row["date"]: row for row in result["fills"]} for result in (primary, alternate)]
    fills, used_alternate, used_mirror, missing = [], [], [], []
    for main, backup in zip(*histories):
        day = main["date"]
        if main["defects"] and not backup["defects"]:
            used_alternate.append(day)
            fill = indexed[1].get(day)
        elif main["defects"] and day in third and not third[day]["defects"]:
            used_mirror.append(day)
            fill = third[day]["fill"]
        else:
            if main["defects"] and backup["defects"]:
                missing.append(day)
            fill = indexed[0].get(day)
        if fill is not None:
            fills.append(fill)
    return dict(scheduled=len(days), complete=len(days)-len(missing), alternate=used_alternate, mirror=used_mirror,
                unverified=missing, source_hashes={p.name: sha(p) for p in paths}, fills=fills,
                fixed={f"{minimum:.2f}": replay(fills, days, minimum) for minimum in (.01, .10)})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dukascopy-parquet", type=Path)
    parser.add_argument("--parquet-lib", type=Path)
    args = parser.parse_args()
    if args.parquet_lib:
        sys.path.insert(0, str(args.parquet_lib))
    third = mirrored(args.dukascopy_parquet) if args.dukascopy_parquet else {}
    output = {year: recover(year, third) for year in (2020, 2021, 2022, 2025, 2026)}
    record = dict(cohorts=output, protocol=sha(HERE / "SP500-COVERAGE-RECOVERY.md"),
                  mirror_hash=sha(args.dukascopy_parquet) if args.dukascopy_parquet else None,
                  mirror_checks=third)
    (HERE / "SP500-RETEST-RECOVERED.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    for year, data in output.items():
        print(year, data["complete"], data["unverified"], data["fixed"]["0.01"]["status"],
              data["fixed"]["0.01"]["net"], flush=True)
