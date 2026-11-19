"""Immutable evidence inventory (read-only). Hashes every file under a root,
compares against PACKAGE_SHA256.txt, and checks for the owner artifacts that
PROJECT_STATE.md / README.md say must be imported. Never modifies inputs.

Usage: python research/evidence_inventory.py [ROOT] [--json OUT.json]
Exit code 0 always (an inventory is a report, not a gate); gate status is in output.
"""
import hashlib, json, os, sys, datetime

# Artifacts the scaffold docs say exist elsewhere and must be imported unmodified.
# Patterns are case-insensitive substrings of the relative path.
EXPECTED_OWNER_ARTIFACTS = {
    "R21 complete original archive (ZIP)": ["r21"],
    "R21 frozen strategy source": ["r21"],
    "R21 complete trade ledger": ["r21"],
    "TRILLZZ_R21_RECOVERY_GATE_20261118.json": ["recovery_gate"],
    "AUDUSD October 2026 user-exported quotes (~3,373,787 rows)": ["audusd"],
    "TRZ_RESEARCH_R01 multi-FX research archives": ["trz_research_r01", "r01"],
    "MT5/MT4 tester logs / journals": [".log", "journal", "tester"],
    "Broker trade history / symbol specification snapshot": ["history", "symbol_spec", "contract"],
    "R26 tick-value snapshot (0.743389)": ["r26"],
    "GOLD02 source trades (35)": ["gold02"],
}
SKIP_DIRS = {".git", "__pycache__"}


def sha256(path, bufsize=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(bufsize), b""):
            h.update(chunk)
    return h.hexdigest()


def walk(root):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for fn in sorted(filenames):
            p = os.path.join(dirpath, fn)
            yield os.path.relpath(p, root).replace(os.sep, "/"), p


def read_manifest(root):
    mpath = os.path.join(root, "PACKAGE_SHA256.txt")
    out = {}
    if not os.path.exists(mpath):
        return None
    with open(mpath, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            digest, name = line.split(None, 1)
            out[name.strip()] = digest.lower()
    return out


def inventory(root):
    files = []
    for rel, p in walk(root):
        st = os.stat(p)
        files.append({"path": rel, "bytes": st.st_size, "sha256": sha256(p)})
    by_path = {f["path"]: f for f in files}
    manifest = read_manifest(root)
    manifest_check = []
    if manifest is not None:
        for name, digest in sorted(manifest.items()):
            f = by_path.get(name)
            status = "MISSING" if f is None else ("OK" if f["sha256"] == digest else "HASH_MISMATCH")
            manifest_check.append({"path": name, "expected": digest, "status": status})
        for f in files:
            if f["path"] not in manifest and f["path"] != "PACKAGE_SHA256.txt":
                manifest_check.append({"path": f["path"], "expected": None, "status": "NOT_IN_MANIFEST"})
    owner = []
    lower_paths = [f["path"].lower() for f in files]
    for label, pats in EXPECTED_OWNER_ARTIFACTS.items():
        hits = sorted({p for p in lower_paths for pat in pats if pat in p
                       and not p.startswith(("docs/", "research/", "tests/", "evidence/", "prompts/"))
                       and not p.endswith((".md", ".py"))})
        owner.append({"artifact": label, "status": "CANDIDATE_PRESENT" if hits else "ABSENT", "matches": hits})
    return {
        "generated_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "root": os.path.abspath(root),
        "file_count": len(files),
        "total_bytes": sum(f["bytes"] for f in files),
        "files": files,
        "manifest_check": manifest_check,
        "owner_artifacts": owner,
        "g0_artifact_chain": "FAIL" if any(o["status"] == "ABSENT" for o in owner) else "REVIEW_REQUIRED",
    }


def main(argv):
    root = "."
    out = None
    args = list(argv)
    if "--json" in args:
        i = args.index("--json"); out = args[i + 1]; del args[i:i + 2]
    if args:
        root = args[0]
    rep = inventory(root)
    print(f"files={rep['file_count']} bytes={rep['total_bytes']}")
    for m in rep["manifest_check"]:
        print(f"MANIFEST {m['status']:<16} {m['path']}")
    for o in rep["owner_artifacts"]:
        print(f"OWNER    {o['status']:<16} {o['artifact']}")
    print(f"G0 artifact chain: {rep['g0_artifact_chain']}")
    if out:
        with open(out, "w", encoding="utf-8") as f:
            json.dump(rep, f, indent=2)
            f.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
