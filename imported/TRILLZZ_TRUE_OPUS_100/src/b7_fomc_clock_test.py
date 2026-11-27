"""Batch 7: independent clock test of HistData raw stamps on FOMC statement days that fall in US-summer / EU-winter
mismatch weeks (2018-2022, cached March files only; no new download).

FOMC March statement dates 2018-2022: federalreserve.gov fomchistorical2018/2019/2020 and fomccalendars pages (read
2026-11-20). Release time 14:00 New York (project verification outputs/v2/TIMEZONE_VERIFICATION.md, S011).
In these weeks 14:00 New York (EDT) = 18:00 UTC. If HistData raw stamps are New York local, the reaction spike sits at raw
14:00; if they follow EU daylight-saving dates (raw = UTC-5 while the EU is on winter time), at raw 13:00.
2020 is excluded: its March actions were unscheduled (3 Mar statement before US DST; 15 Mar on a Sunday) and the pages
state no release time. Writes outputs/b7/FOMC_CLOCK_TEST.csv and fomc_clock_test.json.
"""
import csv
import hashlib
import io
import json
import os
import sys
import zipfile
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "outputs", "b7")
FOMC_MISMATCH = {"20180321": 201803, "20190320": 201903, "20210317": 202103, "20220316": 202203}
SYM = ("AUDUSD", "EURUSD", "GBPUSD", "NZDUSD")


def manifest():
    m = {}
    for line in open(os.path.join(ROOT, "external_data", "raw_ticks", "HISTDATA_MANIFEST.jsonl")):
        r = json.loads(line); m[(r["pair"], r["month"])] = r
    return m


def minute_moves(path, day):
    """Absolute change in mid between the last quotes of consecutive raw minutes on one raw day (11:00-17:00 raw)."""
    z = zipfile.ZipFile(path); name = [n for n in z.namelist() if n.endswith(".csv")][0]
    last = {}
    with z.open(name) as f:
        for line in io.TextIOWrapper(f, encoding="ascii"):
            if not line.startswith(day):
                continue
            hhmm = line[9:13]
            if "1100" <= hhmm < "1700":
                _, b, a, _v = line.rstrip().split(",")
                last[hhmm] = (float(b) + float(a)) / 2
    keys = sorted(last)
    return {k2: abs(last[k2] - last[k1]) / 0.0001 for k1, k2 in zip(keys, keys[1:])}


def main():
    os.makedirs(OUT, exist_ok=True)
    man = manifest(); rows = []; votes = defaultdict(lambda: defaultdict(int))
    for day, ym in FOMC_MISMATCH.items():
        for s in SYM:
            r = man[(s, ym)]; p = os.path.join(ROOT, r["local_path"])
            assert hashlib.sha256(open(p, "rb").read()).hexdigest() == r["sha256"]
            mv = minute_moves(p, day)
            top = sorted(mv.items(), key=lambda kv: -kv[1])[:3]
            h13 = max((v for k, v in mv.items() if "1300" <= k < "1305"), default=0)
            h14 = max((v for k, v in mv.items() if "1400" <= k < "1405"), default=0)
            med = sorted(mv.values())[len(mv) // 2]
            verdict = "NY_LOCAL (spike at raw 14:00)" if h14 > 3 * max(h13, med) else ("EU_DST (spike at raw 13:00)" if h13 > 3 * max(h14, med) else "INCONCLUSIVE")
            votes[day[:4]][verdict] += 1
            rows.append([day, s, r["sha256"][:16], top[0][0], f"{top[0][1]:.1f}", top[1][0], f"{top[1][1]:.1f}", f"{h13:.1f}", f"{h14:.1f}", f"{med:.2f}", verdict])
    with open(os.path.join(OUT, "FOMC_CLOCK_TEST.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["fomc_statement_day", "pair", "file_sha256_16", "largest_move_raw_minute", "pips", "second_raw_minute", "pips2",
                    "max_move_raw_13:00-13:04", "max_move_raw_14:00-14:04", "median_minute_move", "verdict"])
        w.writerows(rows)
    json.dump({y: dict(v) for y, v in votes.items()}, open(os.path.join(OUT, "fomc_clock_test.json"), "w"), indent=1)
    for r in rows:
        print(r)
    print({y: dict(v) for y, v in votes.items()})


if __name__ == "__main__":
    main()
