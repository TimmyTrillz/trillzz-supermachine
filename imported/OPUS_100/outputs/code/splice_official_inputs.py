"""Option A (owner approved D1-D4, 2026-11-27): parse the official files, extract only what is needed, run the overlap check
against the old OECD/FRED series, splice onto the old base at the last common month, and rebuild the CVM live input file.
Live inputs only; never used to evaluate a strategy. Stdlib only (xlsx parsed as zip+XML)."""
import os, sys, csv, io, re, json, zipfile, hashlib, shutil
import xml.etree.ElementTree as ET
from datetime import date, timedelta
sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
D = os.path.join(ROOT, "DATA_EXT", "official_inputs_20261127"); DER = os.path.join(D, "derived"); os.makedirs(DER, exist_ok=True)
H = os.path.join(ROOT, "DATA_EXT", "fred_20261126"); L = os.path.join(ROOT, "DATA_EXT", "fred_inputs_2025_26")
mi = lambda y, m: y * 12 + m - 1; mstr = lambda k: f"{k // 12:04d}-{k % 12 + 1:02d}"
MON = {m: i + 1 for i, m in enumerate(["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"])}
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()

# ---------- D1 ONS D7BT ----------
ons = {}
for r in csv.reader(open(os.path.join(D, "D1_ONS_D7BT.csv"), encoding="utf-8-sig")):
    if len(r) == 2 and re.fullmatch(r"\d{4} [A-Z]{3}", r[0]) and r[0][5:] in MON: ons[mi(int(r[0][:4]), MON[r[0][5:]])] = float(r[1])
# ---------- D2 ABS 6401017.xlsx: find the column whose Series ID is A2325846C (All groups CPI, Australia, index) ----------
z = zipfile.ZipFile(os.path.join(D, "D2_ABS_6401017.xlsx")); ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
ss = [("".join(t.text or "" for t in si.iter("{%s}t" % ns["m"]))) for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", ns)]
wb = ET.fromstring(z.read("xl/workbook.xml")); sheets = [s.get("name") for s in wb.find("m:sheets", ns)]
abs_q = {}; abs_info = {}
for si, name in enumerate(sheets, 1):
    if not name.lower().startswith("data"): continue
    root = ET.fromstring(z.read(f"xl/worksheets/sheet{si}.xml")); grid = {}
    for c in root.iter("{%s}c" % ns["m"]):
        ref = c.get("r"); col = re.match(r"[A-Z]+", ref).group(); row = int(ref[len(col):]); v = c.find("m:v", ns)
        if v is None: continue
        grid[(row, col)] = ss[int(v.text)] if c.get("t") == "s" else v.text
    target = [col for (row, col), v in grid.items() if v == "A2325846C"]
    if not target: continue
    col = target[0]; abs_info = {"sheet": name, "column": col, "title": grid.get((1, col)), "unit": grid.get((2, col))}
    for (row, cc), v in grid.items():
        if cc == "A" and row > 10:
            try: serial = float(v)
            except: continue
            d = date(1899, 12, 30) + timedelta(days=int(serial)); val = grid.get((row, col))
            if val not in (None, ""): abs_q[mi(d.year, d.month) - 2] = float(val)     # ABS dates the quarter by its LAST month; FRED by its first
    break
# ---------- D3 StatCan: keep only all-items Canada; delete the zip afterwards ----------
zp = os.path.join(D, "D3_StatCan_18100004.zip"); zsha = sha(zp) if os.path.exists(zp) else None; can = {}
if os.path.exists(zp):
    with zipfile.ZipFile(zp) as zz:
        name = [n for n in zz.namelist() if n.lower().endswith(".csv") and "metadata" not in n.lower()][0]
        with zz.open(name) as fh:
            rd = csv.DictReader(io.TextIOWrapper(fh, encoding="utf-8-sig"))
            for r in rd:
                if r.get("GEO") == "Canada" and r.get("Products and product groups") == "All-items" and r.get("VALUE"):
                    can[mi(int(r["REF_DATE"][:4]), int(r["REF_DATE"][5:7]))] = float(r["VALUE"]); can_uom = r.get("UOM")
    with open(os.path.join(D, "D3_StatCan_allitems_Canada.csv"), "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["month", "cpi_all_items_canada", f"source=Statistics Canada table 18-10-0004-01; zip sha256 {zsha}"])
        for k in sorted(can): w.writerow([mstr(k), can[k]])
    os.chmod(zp, 0o666); os.remove(zp)
else:
    for r in list(csv.reader(open(os.path.join(D, "D3_StatCan_allitems_Canada.csv"))))[1:]: can[mi(int(r[0][:4]), int(r[0][5:7]))] = float(r[1])
# ---------- D4 BoE IUMASOIA (HTML table) ----------
html = open(os.path.join(D, "D4_BoE_IUMASOIA.html"), encoding="utf-8", errors="replace").read(); sonia = {}
for d, v in re.findall(r"<td[^>]*>\s*(\d{2} [A-Z][a-z]{2} \d{2})\s*</td>\s*<td[^>]*>\s*([-0-9.]+)\s*</td>", html):
    sonia[mi(2000 + int(d[-2:]), MON[d[3:6].upper()])] = float(v)

# ---------- old series (history + 2025-26 FRED) ----------
def old(id_):
    out = {}
    for dd in (H, L):
        for r in list(csv.reader(open(os.path.join(dd, id_ + ".csv"), encoding="utf-8")))[1:]:
            if r[1].strip() not in ("", "."): out.setdefault(int(r[0][:4]) * 12 + int(r[0][5:7]) - 1, float(r[1]))
    return out
OLD = {"GBP_cpi": old("GBRCPIALLMINMEI"), "AUD_cpi": old("AUSCPIALLQINMEI"), "CAD_cpi": old("CANCPIALLMINMEI"), "GBP_rate": old("IR3TIB01GBM156N")}
NEW = {"GBP_cpi": ons, "AUD_cpi": abs_q, "CAD_cpi": can, "GBP_rate": sonia}
STEP = {"GBP_cpi": 1, "AUD_cpi": 3, "CAD_cpi": 1, "GBP_rate": 1}
REP = {}; EXT = {}
for key in NEW:
    o, n, st = OLD[key], NEW[key], STEP[key]
    common = sorted(set(o) & set(n))
    diffs = []
    for k in common:
        if k - st in o and k - st in n:
            if key.endswith("rate"): diffs.append(abs((n[k] - n[k - st]) - (o[k] - o[k - st])))                  # pp change in the rate
            else: diffs.append(abs(100 * (n[k] / n[k - st] - 1) - 100 * (o[k] / o[k - st] - 1)))              # pp of % change
    share = sum(1 for d in diffs if d <= 0.15) / len(diffs) if diffs else 0.0
    ok = len(diffs) >= 12 and share >= 0.90
    T = max(common) if common else None
    ratio = (o[T] / n[T]) if (T is not None and not key.endswith("rate")) else 1.0
    ext = {k: (n[k] * ratio if not key.endswith("rate") else n[k]) for k in n if T is not None and k > T}
    REP[key] = dict(overlap_points=len(diffs), share_within_0_15pp=round(share, 4), max_diff=round(max(diffs), 3) if diffs else None, PASS=ok,
                    last_common=mstr(T) if T is not None else None, splice_ratio=round(ratio, 6), extension=f"{mstr(min(ext))}..{mstr(max(ext))}" if ext else "none",
                    new_first=mstr(min(n)) if n else None, new_last=mstr(max(n)) if n else None)
    if ok: EXT[key] = ext
    with open(os.path.join(DER, f"{key}_spliced_extension.csv"), "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["month", "value", f"PASS={ok}"]); [w.writerow([mstr(k), round(v, 6)]) for k, v in sorted(ext.items())]
json.dump(dict(overlap=REP, abs_series=abs_info), open(os.path.join(D, "OVERLAP_CHECK.json"), "w"), indent=1)
print(json.dumps(REP, indent=1)); print("ABS series:", abs_info)
