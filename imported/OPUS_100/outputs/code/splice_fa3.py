"""FA3 (owner decision 2026-11-27, made AFTER seeing the full-history overlap results; disclosed): for ONS UK CPI and ABS
Australia CPI only, judge the overlap on 2000-01 onwards with the same rule (m/m changes within 0.15 pp in >= 90% of months).
A source is used only if it passes. Writes derived/<CUR>_cpi_FA3_extension.csv and FA3_OVERLAP_CHECK.json."""
import os, sys, csv, json
sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, "splice_official_inputs.py"), encoding="utf-8").read().split("REP = {}; EXT = {}")[0]
src = src.replace("os.chmod(zp, 0o666); os.remove(zp)", "pass")            # zip already removed; reuse the extracted CSV
g = {"__file__": os.path.join(HERE, "splice_official_inputs.py"), "__name__": "fa3"}; exec(compile(src, "splice_defs", "exec"), g)
OLD, NEW, STEP, mi, mstr, DER, D = g["OLD"], g["NEW"], g["STEP"], g["mi"], g["mstr"], g["DER"], g["D"]
K0 = mi(2000, 1); REP = {}
for key in ("GBP_cpi", "AUD_cpi"):
    o, n, st = OLD[key], NEW[key], STEP[key]
    common = sorted(set(o) & set(n)); diffs = [abs(100 * (n[k] / n[k - st] - 1) - 100 * (o[k] / o[k - st] - 1)) for k in common if k >= K0 and k - st in o and k - st in n]
    share = sum(1 for d in diffs if d <= 0.15) / len(diffs); ok = len(diffs) >= 12 and share >= 0.90
    T = max(common); ratio = o[T] / n[T]; ext = {k: n[k] * ratio for k in n if k > T}
    REP[key] = dict(rule="FA3: overlap from 2000-01", overlap_points=len(diffs), share_within_0_15pp=round(share, 4), max_diff=round(max(diffs), 3), PASS=ok,
                    last_common=mstr(T), splice_ratio=round(ratio, 6), extension=f"{mstr(min(ext))}..{mstr(max(ext))}" if ext else "none")
    with open(os.path.join(DER, f"{key.split('_')[0]}_cpi_FA3_extension.csv"), "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["month", "value", f"PASS={ok}", "FA3"]); [w.writerow([mstr(k), round(v, 6)]) for k, v in sorted(ext.items())]
json.dump(REP, open(os.path.join(D, "FA3_OVERLAP_CHECK.json"), "w"), indent=1)
print(json.dumps(REP, indent=1))
