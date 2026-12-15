"""Recheck the attached original bundle, and optionally its local commit tree."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import zipfile

PIN = "2d615408fd7e62be0fb8241bfd9cb618d74caf2df41bba8b959891a91a656cd7"
COMMIT = "27a0650c9f1ce6a4f2879cb41817c5e3fe81069f"
BASE = "live/strategy-research/shared/"
BLOBS = {
    "risk_engine/risk_engine.py": "68e9ce23fc796ae4f6431ca24ed413ebf9ad4306",
    "ea/Include/TRZ/Strategy.mqh": "e5f315fc0da9acf7a76ba919a2b881cbb2e99dec",
    "risk_engine/state_store.py": "b67c17455f484e8b0adc7e574efd70cbc1843141",
    "risk_engine/test_exposure.py": "2e17f0cdcf253b73787bad1ba0abca5eb0830b83",
    "ea/Experts/TRZ_PaperShell.mq5": "0a82841eb260dce9800aef3eb8cb1b14403714b0",
    "risk_engine/test_state_store.py": "e13ff32e45d7f878eccb9a661734a781af46da35",
    "risk_engine/exposure.py": "fbe9f982c1bd9be64aba722634e36a37bfd8bd97",
    "ea/Include/TRZ/RiskEngine.mqh": "6f119abc45e18e71ff5fe7d3bc86f27b2838fb12",
    "ea/Include/TRZ/PaperBroker.mqh": "5e7dde65b7b9a0693eb49adc1f311dced73f938b",
    "risk_engine/test_risk_engine.py": "9d82141fad45864fcde839243dfd6980e4d5b298",
}

archive, extracted = map(Path, sys.argv[1:3])
checkout = sys.argv[3] if len(sys.argv) > 3 else None
assert hashlib.sha256(archive.read_bytes()).hexdigest() == PIN, "Archive digest mismatch"
with zipfile.ZipFile(archive) as bundle:
    assert sorted(bundle.namelist()) == sorted([*BLOBS, "SOURCE.txt", "SHA256SUMS"]), "Unexpected members"
    assert bundle.read("SOURCE.txt").decode().splitlines()[1] == COMMIT
    recorded = {}
    for line in bundle.read("SHA256SUMS").decode().splitlines():
        value, name = line.split("  ", 1)
        assert name not in recorded
        recorded[name] = value
    assert set(recorded) == set(BLOBS)
    for name, blob in BLOBS.items():
        content = bundle.read(name)
        assert hashlib.sha256(content).hexdigest() == recorded[name], name
        assert hashlib.sha1(f"blob {len(content)}\0".encode()+content).hexdigest() == blob, name
        assert (extracted/name).read_bytes() == content, name
        if checkout:
            git_path = f"{COMMIT}:{BASE}{name}"
            stored = subprocess.check_output(["git","-C",checkout,"cat-file","blob",git_path],
                env=dict(os.environ,GIT_NO_LAZY_FETCH="1",GIT_TERMINAL_PROMPT="0"),stderr=subprocess.DEVNULL)
            assert stored == content, name
print(json.dumps({"archivePinMatched":True,"checkedOriginals":len(BLOBS),"postRunCopiesUnchanged":True,
  "commit":COMMIT,"localCommitTreeVerified":bool(checkout),"offline":True}))
