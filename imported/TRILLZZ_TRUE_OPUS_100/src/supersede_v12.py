"""Batch-5 closure: mark every earlier carry page that uses the superseded equal-dollar account figures (+$119/yr, -$414
worst month) as SUPERSEDED, without losing the original bytes.

For each target: (1) copy the original, byte for byte, to outputs/archive_superseded_v12/ (only if not already archived),
(2) record its SHA-256, (3) insert a SUPERSEDED banner at the top of the live file. Idempotent: running twice changes
nothing. No result, gate or classification is recomputed; S019 stays RESEARCH ONLY.
Writes outputs/archive_superseded_v12/SUPERSEDED_ORIGINALS_SHA256.txt.
"""
import hashlib
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "outputs")
ARCH = os.path.join(OUT, "archive_superseded_v12")
MARK = "SUPERSEDED-v12"
TARGETS = ("CARRY_VISUAL_DASHBOARD.html", "CARRY_FINAL_VERDICT.md", "CARRY_RISK_AND_EXECUTION.md",
           "CARRY_FINANCING_FEASIBILITY.md", "CARRY_FINANCING_ERRATA.md")
TEXT = ("SUPERSEDED (account-dollar figures only). This page's dollar figures (+$119/yr textbook carry, -$414 worst month, "
        "and other amounts scaled from equal-dollar % returns) applied equal-dollar returns to a fixed-lot book and are "
        "WRONG for a 0.01-lot account. Corrected fixed-lot figures (2000-2022, unstopped, NOT risk-compliant): "
        "theoretical +$75.04/yr; S1 +$24.58/yr; S3 -$66.09/yr; worst position -$511.79 (opened 30 Sep 2008, closed "
        "31 Oct 2008). See CARRY_FINANCING_ERRATA_v2.md. The equal-dollar research % results, the gates and the "
        "classification S019 = RESEARCH ONLY are unchanged. Actual broker swaps remain UNKNOWN. "
        "Original bytes: outputs/archive_superseded_v12/.")


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def banner(name):
    if name.endswith(".html"):
        return (f'<div data-status="{MARK}" style="border:3px solid #b42318;background:#fef3f2;color:#7a271a;padding:12px 16px;'
                f'margin:0 0 16px;font-weight:600;border-radius:6px">{TEXT}</div>')
    return f"> **{MARK}:** {TEXT}\n"


def apply(path, name):
    s = open(path, encoding="utf-8").read()
    if MARK in s:
        return False
    b = banner(name)
    if name.endswith(".html"):
        i = s.find("<main>")
        i = s.find("<body>") + len("<body>") if i < 0 else i + len("<main>")
        assert i > 10, f"no body in {name}"
        s = s[:i] + b + s[i:]
    else:
        nl = s.find("\n")
        s = s[:nl + 1] + "\n" + b + s[nl + 1:]
    open(path, "w", encoding="utf-8", newline="").write(s)
    return True


def main(out=OUT, arch=ARCH):
    os.makedirs(arch, exist_ok=True)
    reg = os.path.join(arch, "SUPERSEDED_ORIGINALS_SHA256.txt")
    lines = open(reg).read().splitlines() if os.path.exists(reg) else []
    for name in TARGETS:
        p = os.path.join(out, name)
        a = os.path.join(arch, name)
        if not os.path.exists(a):
            if MARK in open(p, encoding="utf-8").read():
                sys.exit(f"{name} already bannered but no archived original")
            shutil.copy2(p, a)
            lines.append(f"{sha(a)}  {name}  (original, pre-banner)")
        changed = apply(p, name)
        print(name, "bannered" if changed else "already bannered")
    open(reg, "w").write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
