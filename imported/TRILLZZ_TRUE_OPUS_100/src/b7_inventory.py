"""Batch 7: inventory of cached HistData 2018-2022 files vs what S004 would need (one monthly tick file per pair per month,
because each month-end fix hour lies inside that month's file). Re-verifies cached hashes. No download.
Writes outputs/b7/HISTDATA_2018_2022_INVENTORY.csv and inventory.json."""
import csv, hashlib, json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "outputs", "b7")
SYM = ("AUDUSD", "EURUSD", "GBPUSD", "NZDUSD")


def main():
    os.makedirs(OUT, exist_ok=True)
    man = {}
    for line in open(os.path.join(ROOT, "external_data", "raw_ticks", "HISTDATA_MANIFEST.jsonl")):
        r = json.loads(line); man[(r["pair"], r["month"])] = r
    rows = []; cached = needed = ok = 0; mb = []
    for y in range(2018, 2023):
        for m in range(1, 13):
            ym = y * 100 + m
            for s in SYM:
                needed += 1; r = man.get((s, ym))
                if r:
                    p = os.path.join(ROOT, r["local_path"]); good = os.path.exists(p) and hashlib.sha256(open(p, "rb").read()).hexdigest() == r["sha256"]
                    cached += 1; ok += good; mb.append(r["bytes"])
                    rows.append([s, ym, "CACHED", r["sha256"], r["bytes"], "hash verified" if good else "HASH MISMATCH", r["retrieved_utc"]])
                else:
                    rows.append([s, ym, "NOT_CACHED", "", "", "not downloaded (S004 data gate Q3 fails; no other approved use)", ""])
    with open(os.path.join(OUT, "HISTDATA_2018_2022_INVENTORY.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["pair", "month", "status", "sha256", "bytes", "check", "retrieved_utc"]); w.writerows(rows)
    res = {"pair_months_needed_for_S004_2018_2022": needed, "cached": cached, "cached_hash_ok": ok, "missing": needed - cached,
           "cached_mean_mb": sum(mb) / len(mb) / 1e6, "est_missing_download_gb": (needed - cached) * sum(mb) / len(mb) / 1e9}
    json.dump(res, open(os.path.join(OUT, "inventory.json"), "w"), indent=1); print(res)


if __name__ == "__main__":
    main()
