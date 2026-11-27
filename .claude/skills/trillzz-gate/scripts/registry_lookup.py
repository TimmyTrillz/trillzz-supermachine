"""Search the TRILLZZ shared registry for a mechanism before gating a new idea.

Usage: python -I registry_lookup.py <keyword> [<keyword> ...]
All keywords must match (case-insensitive) somewhere in the row.
"""
import csv
import os
import sys

REG = os.environ.get("TRILLZZ_REGISTRY", r"C:/Users/joshp/Downloads/TRILLZZ_SHARED_REGISTRY")


def rows(name):
    p = os.path.join(REG, name)
    if not os.path.isfile(p):
        return []
    with open(p, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def hit(row, kws):
    text = " ".join(str(v) for v in row.values()).lower()
    return all(k in text for k in kws)


def main():
    kws = [k.lower() for k in sys.argv[1:]]
    if not kws:
        sys.exit("usage: registry_lookup.py <keyword> [...]")
    closed = {r.get("master_mechanism_id") for r in rows("DO_NOT_RETEST.csv")}
    mech = [r for r in rows("MECHANISMS.csv") if hit(r, kws)]
    print(f"== MECHANISMS matching {kws}: {len(mech)}")
    for r in mech:
        mid = r.get("master_mechanism_id", "?")
        flag = "  <<< DO_NOT_RETEST: STOP" if mid in closed else ""
        print(f"{mid} | {r.get('mechanism','')} | {r.get('overall_verdict','')} | {r.get('ids','')}{flag}")
    tests = [r for r in rows("SHARED_REGISTRY.csv") if hit(r, kws)]
    print(f"\n== SHARED_REGISTRY tests matching: {len(tests)}")
    for r in tests[:40]:
        short = {k: r[k] for k in list(r)[:6]}
        print(" | ".join(f"{v}" for v in short.values()))
    if len(tests) > 40:
        print(f"... {len(tests) - 40} more")
    if not mech and not tests:
        print("\nNo match. Try synonyms before calling it new; if still nothing, it gets the next M61+ ID.")


if __name__ == "__main__":
    main()
