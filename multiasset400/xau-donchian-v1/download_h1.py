"""Download raw Dukascopy XAUUSD hourly bid/ask candles with backoff and hashes."""
from __future__ import annotations
import hashlib, json, lzma, pathlib, struct, time, urllib.error, urllib.request
from datetime import datetime, timezone

ROOT = pathlib.Path(__file__).parent
DATA = ROOT / "data" / "dukascopy-h1"
DATA.mkdir(parents=True, exist_ok=True)
BASE = "https://www.dukascopy.com/datafeed/XAUUSD/{year}/{month:02d}/{side}_candles_hour_1.bi5"
manifest = {"source": "Dukascopy XAUUSD H1 BID/ASK BI5", "period": "2015-01-01 through 2020-12-31 UTC", "files": [], "missing_or_empty": [], "errors": [], "retries": []}

for year in range(2015, 2021):
    for month in range(1, 13):
        for side in ("BID", "ASK"):
            name = f"{year}-{month:02d}-{side}.bi5"
            path = DATA / name
            url = BASE.format(year=year, month=month-1, side=side)
            if path.exists():
                raw = path.read_bytes()
            else:
                raw = None
                for attempt in range(8):
                    try:
                        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; research-preflight/1.0)"})
                        with urllib.request.urlopen(req, timeout=45) as resp:
                            raw = resp.read()
                        if not raw:
                            manifest["missing_or_empty"].append(name)
                        else:
                            path.write_bytes(raw)
                        break
                    except urllib.error.HTTPError as e:
                        if e.code == 429 or 500 <= e.code < 600:
                            wait = min(300, 2 ** attempt * 3)
                            manifest["retries"].append({"file":name,"status":e.code,"retry":attempt+1,"backoff_seconds":wait})
                            print(f"rate/server limit {e.code}: {name}; retry {attempt+1}/8 after {wait}s", flush=True)
                            time.sleep(wait)
                            continue
                        if e.code == 404:
                            manifest["missing_or_empty"].append(name)
                            raw = b""
                            break
                        manifest["errors"].append({"file": name, "error": f"HTTP {e.code}"})
                        raw = b""
                        break
                    except Exception as e:
                        wait = min(300, 2 ** attempt * 3)
                        print(f"download error: {name}: {e}; retry {attempt+1}/8 after {wait}s", flush=True)
                        time.sleep(wait)
                if raw is None:
                    manifest["errors"].append({"file": name, "error": "retry budget exhausted"})
                    continue
                # Respect the endpoint between successful calls as well.
                time.sleep(0.35)
            sha = hashlib.sha256(raw).hexdigest()
            rec = {"file": name, "url": url, "bytes": len(raw), "sha256": sha, "hours": 0}
            if raw:
                try:
                    dec = lzma.decompress(raw)
                    if len(dec) % 24:
                        rec["decode_error"] = f"decompressed length {len(dec)} not divisible by 24"
                    else:
                        rec["hours"] = len(dec) // 24
                        rec["first_utc"] = datetime.fromtimestamp(struct.unpack_from(">I", dec, 0)[0] + int(datetime(year, month, 1, tzinfo=timezone.utc).timestamp()), timezone.utc).isoformat()
                except Exception as e:
                    rec["decode_error"] = repr(e)
            manifest["files"].append(rec)
            if rec.get("decode_error"):
                manifest["errors"].append({"file": name, "error": rec["decode_error"]})
            print(f"{name} {rec['bytes']} bytes {rec['hours']} hours", flush=True)

(ROOT / "download-manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
print(f"Done: {len(manifest['files'])} files, {sum(x['hours'] for x in manifest['files'])} bars, {len(manifest['errors'])} errors")
