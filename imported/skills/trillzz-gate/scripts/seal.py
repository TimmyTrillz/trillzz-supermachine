"""Seal a TRILLZZ preregistration: write <stem-without-_PREREGISTRATION>_SEAL_SHA256.txt beside it.

Usage: python -I seal.py path/to/NAME_PREREGISTRATION.md
Refuses to overwrite an existing seal file (seals are immutable; amendments get a new file).
"""
import hashlib
import os
import sys
from datetime import datetime, timezone


def main():
    if len(sys.argv) != 2:
        sys.exit("usage: seal.py <NAME_PREREGISTRATION.md>")
    pre = sys.argv[1]
    if not os.path.isfile(pre):
        sys.exit(f"not found: {pre}")
    folder, base = os.path.split(pre)
    stem = os.path.splitext(base)[0]
    stem = stem[: -len("_PREREGISTRATION")] if stem.endswith("_PREREGISTRATION") else stem
    seal = os.path.join(folder, f"{stem}_SEAL_SHA256.txt")
    if os.path.exists(seal):
        sys.exit(f"REFUSED: seal already exists: {seal} (write an amendment instead)")
    h = hashlib.sha256(open(pre, "rb").read()).hexdigest()
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    rel = pre.replace("\\", "/")
    with open(seal, "w", encoding="utf-8", newline="\n") as f:
        f.write(f"{h} *{rel}\nsealed {now} before any number from this test was computed\n")
    print(f"sealed {h[:8]}  -> {seal}")


if __name__ == "__main__":
    main()
