"""Build the CVM EA input file: history (FRED to 2024) + live rows (DATA_EXT/fred_inputs_2025_26) with the sealed lag rule,
then independently re-check every row. Writes outputs/forward/CVM/cvm_inputs.csv and copies it to the MT5 Files folder.
Live inputs only: never used to evaluate any strategy."""
import os, sys, csv, hashlib, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
H = os.path.join(ROOT, "DATA_EXT", "fred_20261126"); L = os.path.join(ROOT, "DATA_EXT", "fred_inputs_2025_26")
for d in (H, L):
    for line in open(os.path.join(d, "SHA256.txt")):
        h, f = line.split(); f = f.lstrip("*"); assert hashlib.sha256(open(os.path.join(d, f), "rb").read()).hexdigest() == h, f
CUR = ["USD", "AUD", "NZD", "GBP", "JPY", "CHF", "CAD", "EUR"]
RID = dict(USD="IR3TIB01USM156N", AUD="IR3TIB01AUM156N", NZD="IR3TIB01NZM156N", GBP="IR3TIB01GBM156N", JPY="IR3TIB01JPM156N", CHF="IR3TIB01CHM156N", CAD="IR3TIB01CAM156N", EUR="IR3TIB01EZM156N")
CID = dict(USD=("CPIAUCNS", "M"), AUD=("AUSCPIALLQINMEI", "Q"), NZD=("NZLCPIALLQINMEI", "Q"), GBP=("GBRCPIALLMINMEI", "M"), JPY=("JPNCPIALLMINMEI", "M"),
           CHF=("CHECPIALLMINMEI", "M"), CAD=("CANCPIALLMINMEI", "M"), EUR=("CP0000EZ19M086NEST", "M"))
mi = lambda s: int(s[:4]) * 12 + int(s[5:7]) - 1
mstr = lambda k: f"{k // 12:04d}-{k % 12 + 1:02d}"
def series(id_):
    out = {}
    for d in (H, L):                                   # live file values override nothing: history first, live adds later months
        p = os.path.join(d, id_ + ".csv")
        for r in list(csv.reader(open(p, encoding="utf-8")))[1:]:
            if r[1].strip() not in ("", "."):
                k = mi(r[0])
                if d == L and k in out and abs(out[k] - float(r[1])) > 1e-9: out.setdefault("_revised", []).append((r[0], out[k], float(r[1])))
                if d == H or k not in out: out[k] = float(r[1])
    return out
RATE = {c: series(i) for c, i in RID.items()}; CPI = {c: (fq, series(i)) for c, (i, fq) in CID.items()}
# Option A extensions (owner approved D1-D4, 2026-11-27): only sources that PASSED the overlap check, only months after the old
# series ends (spliced onto the old base). FA2: UK rate continues with BoE SONIA monthly average from 2026-02.
EXT_DIR = os.path.join(ROOT, "DATA_EXT", "official_inputs_20261127", "derived"); EXT_USED = {}
if os.path.isdir(EXT_DIR):
    for f in sorted(os.listdir(EXT_DIR)):
        rows_ = list(csv.reader(open(os.path.join(EXT_DIR, f))))
        if not rows_ or "PASS=True" not in rows_[0]: continue
        c, kind = f.split("_")[0], f.split("_")[1]
        tgt = RATE[c] if kind == "rate" else CPI[c][1]
        n0 = 0
        for m, v in rows_[1:]:
            k = mi(m)
            if k not in tgt: tgt[k] = float(v); n0 += 1
        EXT_USED[f] = n0
def cpi_at(c, k):
    fq, s = CPI[c]
    if fq == "M": return s.get(k - 2)
    q = [s0 for s0 in s if isinstance(s0, int) and s0 + 2 <= k - 4]
    return s[max(q)] if q else None
LIVE0 = mi("2024-12"); LAST = mi(os.environ.get("CVM_INPUTS_LAST", "2026-11"))
def rate_live(c, k):
    """Live rows (forward-test implementation note, disclosed): the latest rate PUBLISHED by month-end k is the latest month <= k
    with a value, carried forward at most 3 months; the backtest diagnostic with 1-2 month rate lags stayed PASS-like."""
    if k < LIVE0: return RATE[c].get(k)
    for j in range(0, 4):
        if RATE[c].get(k - j) is not None: return RATE[c][k - j]
    return None
rows = []
for k in range(mi("1971-01"), LAST + 1):
    rows.append([mstr(k)] + [("" if rate_live(c, k) is None else rate_live(c, k)) for c in CUR] + [("" if cpi_at(c, k) is None else cpi_at(c, k)) for c in CUR])
out = os.path.join(ROOT, "outputs", "forward", "CVM", "cvm_inputs.csv")
with open(out, "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["month"] + [f"rate_{c}" for c in CUR] + [f"cpi_{c}" for c in CUR]); w.writerows(rows)
# independent re-check against the history file (must be identical up to 2024-11) and the lag rule for live rows
hist = list(csv.reader(open(os.path.join(ROOT, "outputs", "forward", "CVM", "cvm_inputs_history_to_2024.csv"))))[1:]
new = list(csv.reader(open(out)))[1:]
same = all(a == b for a, b in zip(hist, new[:len(hist)]))
lagbad = 0
for r in new:
    k = mi(r[0])
    for j, c in enumerate(CUR):
        fq, s = CPI[c]
        if fq == "M": exp = s.get(k - 2)
        else:
            cands = [s0 for s0 in s if isinstance(s0, int) and (s0 + 2) <= k - 4]; exp = s[max(cands)] if cands else None
        got = r[9 + j]
        if (exp is None) != (got == "") or (exp is not None and abs(float(got) - exp) > 1e-9): lagbad += 1
gaps = {r[0]: [c for j, c in enumerate(CUR) if r[1 + j] == ""] + [f"cpi_{c}" for j, c in enumerate(CUR) if r[9 + j] == ""] for r in new if mi(r[0]) >= mi("2024-12")}
T = os.path.join(os.environ["APPDATA"], "MetaQuotes", "Terminal", "D0E8209F77C8CF37AD8BF550E51FF075", "MQL5", "Files", "TRILLZZ_OPUS", "forward", "CVM")
os.makedirs(T, exist_ok=True); shutil.copy(out, os.path.join(T, "cvm_inputs.csv"))
print("extensions used:", EXT_USED); print(f"rows {len(new)} ({new[0][0]} .. {new[-1][0]}); history identical: {same}; lag-rule mismatches: {lagbad}")
for m in ("2025-01", "2025-06", "2025-12", "2026-03", "2026-06", "2026-10", "2026-11"):
    if m in gaps: print(m, "missing:", gaps[m])
print("revisions in live files vs history:", {c: CPI[c][1].get("_revised") for c in CUR if CPI[c][1].get("_revised")}, {c: RATE[c].get("_revised") for c in CUR if RATE[c].get("_revised")})
