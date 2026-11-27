"""Print TRILLZZ status facts for a plain-English summary. Run from the project root. Read-only."""
import csv
import glob
import hashlib
import json
import os

REG = os.environ.get("TRILLZZ_REGISTRY", r"C:/Users/joshp/Downloads/TRILLZZ_SHARED_REGISTRY")


def section(t):
    print(f"\n== {t}")


def main():
    if not os.path.isfile("CHALLENGE.md"):
        raise SystemExit("run from the TRILLZZ project root")
    section("Shared registry (all projects)")
    p = os.path.join(REG, "COUNTS.json")
    if os.path.isfile(p):
        c = json.load(open(p, encoding="utf-8"))
        print(f"built {c.get('built_utc')}: executed {c.get('executed_tests_all_projects')}, "
              f"closed {c.get('mechanisms_closed_do_not_retest')}, blocked by data {c.get('mechanisms_blocked_by_data')}, "
              f"VALIDATED {c.get('independently_validated_candidates')}")
        for m in c.get("mechanisms_open", []):
            print("  open:", m)
    else:
        print("registry COUNTS.json not found")

    section("Last 8 ledger rows (outputs/TRIAL_LEDGER.csv)")
    with open("outputs/TRIAL_LEDGER.csv", newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    print(f"{len(rows)} rows total")
    for r in rows[-8:]:
        print(f"  {r.get('run_utc','')[:10]} {r.get('strategy_id')} | {r.get('decision')} | {r.get('reason','')[:110]}")

    section("Risk policies")
    pre = "outputs/risk_sleeve_c/RISK_SLEEVE_C_PREREGISTRATION.md"
    seal = "outputs/risk_sleeve_c/RISK_SLEEVE_C_SEAL_SHA256.txt"
    print("  P0: baseline ($12.50/trade, $50 daily, $150 overall, $1,000 notional)")
    if os.path.isfile(pre) and os.path.isfile(seal):
        h = hashlib.sha256(open(pre, "rb").read()).hexdigest()
        ok = h in open(seal, encoding="utf-8").read()
        print(f"  SLEEVE_C: $50/trade, 3 open, $100 daily, $300 overall, target >= 3R; seal {h[:8]} {'OK' if ok else 'MISMATCH!'}")
    else:
        print("  SLEEVE_C: not set up")

    section("Seals (newest 6)")
    seals = sorted(glob.glob("outputs/**/*SEAL*.txt", recursive=True), key=os.path.getmtime)[-6:]
    for s in seals:
        print("  ", s.replace("\\", "/"), open(s, encoding="utf-8").read().split()[0][:8])

    section("Forward tests")
    fw = sorted(glob.glob("outputs/forward/*"))
    print("  none started" if not fw else "\n".join("  " + x for x in fw))

    section("Latest handoff")
    z = sorted(glob.glob("HANDOFF_*.zip"), key=os.path.getmtime)
    print("  ", z[-1] if z else "none")


if __name__ == "__main__":
    main()
