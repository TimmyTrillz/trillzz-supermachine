"""TRILLZZ batch close-out: checkpoint hashes + handoff zip + clean-copy verification.

Usage (from the project root):
  python -I handoff.py <LABEL> [--model claude-opus-5-5] [--dry-run]

Writes outputs/CHECKPOINT_<LABEL>_SHA256.txt (refuses if it exists) and
HANDOFF_TRILLZZ_TRUE_OPUS_<LABEL>_<YYYYMMDD>.zip (+ .sha256) in the project root, then extracts the zip to a temp
folder and re-hashes every file against the checkpoint.

Excluded (local only; their hashes live in the round manifests): raw ticks, raw external data, literature, MT5
history chunks and pilot files, previous handoff zips, caches, images.
"""
import hashlib
import os
import sys
import tempfile
import zipfile
from datetime import datetime, timezone

EXCLUDE_DIRS = (
    "external_data/raw_ticks/histdata", "external_data/raw", "external_data/literature",
    "external_data/mt5_demo/hist", "external_data/mt5_demo/pilot",
)
EXCLUDE_NAMES = {"__pycache__", ".pytest_cache", ".git"}
EXCLUDE_EXT = {".pyc", ".png", ".jpg"}


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def included(rel):
    r = rel.replace("\\", "/")
    if any(r == d or r.startswith(d + "/") for d in EXCLUDE_DIRS):
        return False
    parts = r.split("/")
    if any(p in EXCLUDE_NAMES for p in parts):
        return False
    base = parts[-1]
    if base.startswith("HANDOFF_") or base.startswith("HISTORICAL_DEVELOPMENT_DATA_") or base == "outputs.zip":
        return False
    return os.path.splitext(base)[1].lower() not in EXCLUDE_EXT


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 1:
        sys.exit("usage: handoff.py <LABEL> [--model ID] [--dry-run]")
    label = args[0].upper()
    model = "claude-opus-5-5"
    if "--model" in sys.argv:
        model = sys.argv[sys.argv.index("--model") + 1]
    dry = "--dry-run" in sys.argv
    root = os.getcwd()
    if not os.path.isfile(os.path.join(root, "CHALLENGE.md")):
        sys.exit("run from the TRILLZZ project root (CHALLENGE.md not found)")
    now = datetime.now(timezone.utc)
    ckpt = os.path.join(root, "outputs", f"CHECKPOINT_{label}_SHA256.txt")
    zname = f"HANDOFF_TRILLZZ_TRUE_OPUS_{label}_{now:%Y%m%d}.zip"
    zpath = os.path.join(root, zname)
    if os.path.exists(ckpt) or os.path.exists(zpath):
        sys.exit(f"REFUSED: {ckpt} or {zname} already exists (labels are immutable; pick a new label)")

    files = []
    for d, dirs, names in os.walk(root):
        dirs[:] = [x for x in dirs if x not in EXCLUDE_NAMES]
        for n in names:
            rel = os.path.relpath(os.path.join(d, n), root).replace("\\", "/")
            if included(rel):
                files.append(rel)
    files.sort()
    total = sum(os.path.getsize(os.path.join(root, f)) for f in files)
    print(f"{len(files)} files, {total / 1e6:.1f} MB")
    if dry:
        for f in files[:50]:
            print("  ", f)
        print("dry run: nothing written")
        return

    lines = [f"# SHA256 at {label} checkpoint ({now:%Y-%m-%dT%H:%M:%SZ}), model {model}. "
             f"Excluded (local only; hashes in manifests): {', '.join(EXCLUDE_DIRS)}, images, earlier handoff zips."]
    lines += [f"{sha(os.path.join(root, f))} *{f}" for f in files]
    with open(ckpt, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines) + "\n")
    files.append(os.path.relpath(ckpt, root).replace("\\", "/"))

    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for f in files:
            z.write(os.path.join(root, f), f)
    zsha = sha(zpath)
    with open(zpath + ".sha256", "w", encoding="utf-8", newline="\n") as fh:
        fh.write(f"{zsha} *{zname}\n")

    expected = {l.split(" *", 1)[1]: l.split(" *", 1)[0] for l in lines[1:]}
    bad = 0
    with tempfile.TemporaryDirectory() as tmp:
        with zipfile.ZipFile(zpath) as z:
            z.extractall(tmp)
        for rel, h in expected.items():
            p = os.path.join(tmp, rel)
            if not os.path.isfile(p) or sha(p) != h:
                bad += 1
                print("MISMATCH", rel)
    print(f"checkpoint: {ckpt}\nzip: {zname} ({os.path.getsize(zpath) / 1e6:.1f} MB) sha {zsha[:8]}")
    print("clean-copy verification:", "OK" if bad == 0 else f"FAILED ({bad})")
    if bad:
        sys.exit(1)


if __name__ == "__main__":
    main()
