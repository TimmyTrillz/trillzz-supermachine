"""Immutable snapshot of the sealed Opus batch-6 handoff. Reads the zip only; never writes to the Opus folder."""
import hashlib, json, zipfile, shutil, os, stat, sys
from pathlib import Path
O = Path(r"C:/Users/joshp/Downloads/TRILLZZ_TRUE_OPUS_CLEAN_START_20261120/TRILLZZ_TRUE_OPUS_100")
Z = O / "HANDOFF_TRILLZZ_TRUE_OPUS_BATCH6_S004_20261120.zip"
D = Path(__file__).resolve().parent / "opus_batch6_20261120T2219Z"
sha = lambda b: hashlib.sha256(b).hexdigest()
zb = Z.read_bytes(); expected = (O / (Z.name + ".sha256")).read_text().split()[0]
assert sha(zb) == expected, "handoff zip hash mismatch"
ck = {}
for line in (O / "outputs/CHECKPOINT_BATCH6_SHA256.txt").read_text(encoding="utf-8").splitlines():
    if line.startswith("#") or not line.strip(): continue
    h, p = line.split(maxsplit=1); ck[p.lstrip("*")] = h
if D.exists(): sys.exit("snapshot exists; immutable, not overwriting")
D.mkdir(parents=True); shutil.copy2(Z, D / Z.name); rows = []
with zipfile.ZipFile(Z) as zf:
    for n in zf.namelist():
        rel = n.split("/", 1)[1] if n.startswith("TRILLZZ_TRUE_OPUS_100/") else n
        if not (rel.startswith("outputs/") and rel.count("/") == 1 and rel.rsplit(".", 1)[-1] in ("csv", "md", "json", "txt")): continue
        b = zf.read(n); h = sha(b); out = D / rel; out.parent.mkdir(parents=True, exist_ok=True); out.write_bytes(b)
        os.chmod(out, stat.S_IREAD)
        rows.append(dict(path=rel, sha256=h, checkpoint_sha256=ck.get(rel), matches_checkpoint=(ck.get(rel) == h)))
m = dict(source_zip=Z.name, source_zip_sha256=expected, checkpoint="outputs/CHECKPOINT_BATCH6_SHA256.txt (2026-11-20T22:19:07Z)",
         files=len(rows), all_match=all(r["matches_checkpoint"] for r in rows), mismatches=[r for r in rows if not r["matches_checkpoint"]], entries=rows)
(D / "SNAPSHOT_MANIFEST.json").write_text(json.dumps(m, indent=1)); os.chmod(D / "SNAPSHOT_MANIFEST.json", stat.S_IREAD)
print(m["files"], "files; all match checkpoint:", m["all_match"], "; mismatches:", [r["path"] for r in m["mismatches"]])
