"""Read-only broker-specification import and validation (execution-readiness layer).

Every value carries an evidence CATEGORY and is never silently promoted:
  A_OFFICIAL   official published FundedNext conditions (web pages; URL and read date required)
  B_SERVER     actual conditions read from a connected FundedNext trading server (symbol specification window/export)
  C_THIRD      free-trial / third-party demo conditions or third-party quotes (e.g. HistData spreads)
  D_ASSUMPTION conservative research assumptions (this project's choices)

Inputs (files only; this module never opens a network connection or a broker terminal):
  1. Long CSV (e.g. screenshot transcriptions): category,symbol,field,value,unit,source,captured_utc,note
  2. Copied MT4/MT5 "Specification" text ("Label<TAB>value" or "Label: value" lines), imported with an EXPLICIT
     category, symbol, source and capture time supplied by the caller (no default category).

`resolve(..., mode="actual")` returns ONLY B_SERVER values and raises UnknownSpec otherwise: missing actual-server facts
are never substituted with assumptions. `mode="research"` returns B, else A, else C, else D, always with its category.
"""
import csv
import hashlib
import json
import math
import re

CATEGORIES = ("A_OFFICIAL", "B_SERVER", "C_THIRD", "D_ASSUMPTION")
RESEARCH_ORDER = ("B_SERVER", "A_OFFICIAL", "C_THIRD", "D_ASSUMPTION")
SYMBOLS = ("AUDUSD", "NZDUSD", "EURUSD", "GBPUSD")
WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")

# field -> (type, unit, description, required_for_execution)
FIELDS = {
    "contract_size": ("num", "units/lot", "Contract size", True),
    "min_volume": ("num", "lots", "Minimum volume", True),
    "volume_step": ("num", "lots", "Volume step", True),
    "max_volume": ("num", "lots", "Maximum volume per order", False),
    "digits": ("int", "", "Price digits", True),
    "tick_size": ("num", "price", "Tick size", True),
    "tick_value_usd_per_lot": ("num", "USD per tick per 1 lot", "Tick value", True),
    "spread_typical_pips": ("num", "pips", "Typical spread (liquid hours)", True),
    "spread_rollover_pips": ("num", "pips", "Spread at daily rollover", False),
    "commission_usd": ("num", "USD", "Commission amount", True),
    "commission_basis": ("enum:per_side_per_lot|round_trip_per_lot|per_side_unknown_lot_basis|open_only_per_lot", "", "Commission billing basis", True),
    "swap_long": ("num", "see swap_unit", "Swap long", True),
    "swap_short": ("num", "see swap_unit", "Swap short", True),
    "swap_unit": ("enum:points|pips|percent|usd_per_lot", "", "Swap unit", True),
    "swap_triple_day": ("enum:" + "|".join(WEEKDAYS), "", "Triple-swap day", True),
    "leverage": ("num", "x", "Leverage (1:x)", True),
    "margin_currency": ("str", "", "Margin currency", False),
    "stops_level_points": ("num", "points", "Minimum stop distance", True),
    "freeze_level_points": ("num", "points", "Freeze level", False),
    "execution_mode": ("enum:market|instant|request|exchange", "", "Execution mode", True),
    "trade_mode": ("enum:full|close_only|long_only|short_only|disabled", "", "Trade mode", True),
    "margin_call_level_pct": ("num", "%", "Margin call level", False),
    "stop_out_level_pct": ("num", "%", "Stop-out level", True),
    "server_gmt_offset": ("str", "", "Server time offset (winter/summer)", True),
    "slippage_pips_per_side": ("num", "pips", "Slippage per side", True),
}

# MT4/MT5 specification-window labels -> field (lower-case match)
MT_LABELS = {
    "contract size": "contract_size", "volume min": "min_volume", "minimal volume": "min_volume", "minimum volume": "min_volume",
    "volume max": "max_volume", "maximal volume": "max_volume", "maximum volume": "max_volume", "volume step": "volume_step",
    "digits": "digits", "tick size": "tick_size", "tick value": "tick_value_usd_per_lot", "stops level": "stops_level_points",
    "freeze level": "freeze_level_points", "swap long": "swap_long", "swap short": "swap_short", "3-days swap": "swap_triple_day",
    "3-day swap": "swap_triple_day", "margin currency": "margin_currency", "execution": "execution_mode", "trade": "trade_mode",
    "spread": "spread_points_raw", "swap type": "swap_unit_raw",
}


class UnknownSpec(Exception):
    pass


class SpecError(ValueError):
    pass


def _norm_value(field, raw):
    typ = FIELDS[field][0]
    s = str(raw).strip()
    if s == "" or s.upper() in ("UNKNOWN", "N/A", "NOT STATED"):
        return None
    if typ in ("num", "int"):
        s2 = s.replace(",", "")
        if field == "leverage" and ":" in s2:
            s2 = s2.split(":")[1]
        v = float(s2)
        if typ == "int":
            if v != int(v):
                raise SpecError(f"{field}: {raw} is not an integer")
            v = int(v)
        return v
    if typ.startswith("enum:"):
        opts = typ[5:].split("|")
        m = {o.lower(): o for o in opts}
        if s.lower() not in m:
            raise SpecError(f"{field}: {raw!r} not in {opts}")
        return m[s.lower()]
    return s


class SpecSet:
    """Collection of specification records: (category, symbol, field) -> record dict."""

    def __init__(self):
        self.records = []
        self.sources = []          # (path, sha256)

    def add(self, category, symbol, field, value, unit="", source="", captured_utc="", note=""):
        if category not in CATEGORIES:
            raise SpecError(f"unknown category {category!r}; must be one of {CATEGORIES}")
        if symbol not in SYMBOLS and symbol != "*":
            raise SpecError(f"symbol {symbol!r} outside the research universe")
        if field not in FIELDS:
            raise SpecError(f"unknown field {field!r}")
        if category != "D_ASSUMPTION" and (not source or not captured_utc):
            raise SpecError(f"{category} {symbol} {field}: source and captured_utc are required for evidence categories")
        v = _norm_value(field, value)
        self.records.append({"category": category, "symbol": symbol, "field": field, "value": v, "unit": unit,
                             "source": source, "captured_utc": captured_utc, "note": note})

    def get(self, category, symbol, field):
        hits = [r for r in self.records if r["category"] == category and r["field"] == field and r["symbol"] in (symbol, "*")
                and r["value"] is not None]
        exact = [r for r in hits if r["symbol"] == symbol]
        return (exact or hits or [None])[0]


def load_csv(path, specset=None):
    s = specset or SpecSet()
    b = open(path, "rb").read()
    s.sources.append((path, hashlib.sha256(b).hexdigest()))
    for i, row in enumerate(csv.DictReader(open(path, encoding="utf-8-sig")), start=2):
        if not any(row.values()) or (row.get("category") or "").startswith("#"):
            continue
        try:
            s.add(row["category"].strip(), row["symbol"].strip(), row["field"].strip(), row.get("value", ""),
                  row.get("unit", ""), row.get("source", ""), row.get("captured_utc", ""), row.get("note", ""))
        except (SpecError, ValueError, KeyError) as e:
            raise SpecError(f"{path}:{i}: {e}") from None
    return s


def parse_mt_spec_text(text, symbol, category, source, captured_utc, specset=None):
    """Import a copied MT4/MT5 'Specification' window. Category/source/time are mandatory and explicit."""
    if category not in ("B_SERVER", "C_THIRD"):
        raise SpecError("specification-window text can only be B_SERVER (FundedNext server) or C_THIRD (other server)")
    s = specset or SpecSet()
    raw = {}
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        parts = re.split(r"\t+|:\s+|\s{2,}", line, maxsplit=1)
        if len(parts) != 2:
            continue
        raw[parts[0].strip().lower()] = parts[1].strip()
    unmapped = []
    digits = None
    for label, val in raw.items():
        f = MT_LABELS.get(label)
        if f is None:
            unmapped.append(label)
            continue
        if f == "spread_points_raw" or f == "swap_unit_raw":
            continue
        if f == "execution_mode":
            val = val.split()[0].lower()
        if f == "trade_mode":
            val = {"full access": "full", "close only": "close_only", "long only": "long_only", "short only": "short_only",
                   "disabled": "disabled", "full": "full"}.get(val.lower(), val)
        s.add(category, symbol, f, val, "", source, captured_utc, "imported from specification text")
        if f == "digits":
            digits = int(float(val))
    if "spread" in raw and raw["spread"].lower() != "floating" and digits:
        pts = float(raw["spread"]); pip_pts = 10 ** (digits - 4)
        s.add(category, symbol, "spread_typical_pips", pts / pip_pts, "pips", source, captured_utc, "snapshot spread at capture time")
    if "swap type" in raw:
        st = raw["swap type"].lower()
        unit = "points" if "point" in st else "percent" if "percent" in st or "interest" in st else "usd_per_lot" if "money" in st or "currency" in st else None
        if unit:
            s.add(category, symbol, "swap_unit", unit, "", source, captured_utc, f"swap type: {raw['swap type']}")
    return s, unmapped


def validate(specset):
    """Range, internal-consistency and cross-category checks. Returns a list of {level, symbol, field, message}."""
    out = []

    def add(level, sym, field, msg):
        out.append({"level": level, "symbol": sym, "field": field, "message": msg})

    for r in specset.records:
        f, v, sym = r["field"], r["value"], r["symbol"]
        if v is None:
            continue
        rng = {"contract_size": (1, 1e7), "min_volume": (1e-4, 100), "volume_step": (1e-4, 100), "max_volume": (1e-4, 1e5),
               "digits": (2, 6), "tick_size": (1e-6, 0.01), "tick_value_usd_per_lot": (1e-4, 1000), "spread_typical_pips": (0, 50),
               "spread_rollover_pips": (0, 200), "commission_usd": (0, 50), "leverage": (1, 1000), "stops_level_points": (0, 10000),
               "freeze_level_points": (0, 10000), "margin_call_level_pct": (0, 1000), "stop_out_level_pct": (0, 1000),
               "slippage_pips_per_side": (0, 50), "swap_long": (-1e4, 1e4), "swap_short": (-1e4, 1e4)}.get(f)
        if rng and not (rng[0] <= v <= rng[1]):
            add("ERROR", sym, f, f"{r['category']} value {v} outside plausible range {rng}")
    for cat in CATEGORIES:
        for sym in SYMBOLS:
            g = lambda f: specset.get(cat, sym, f)
            mv, st, mx = g("min_volume"), g("volume_step"), g("max_volume")
            if mv and st and abs(mv["value"] / st["value"] - round(mv["value"] / st["value"])) > 1e-6:
                add("ERROR", sym, "min_volume", f"{cat}: min_volume {mv['value']} is not a multiple of step {st['value']}")
            if mv and mx and mx["value"] < mv["value"]:
                add("ERROR", sym, "max_volume", f"{cat}: max_volume below min_volume")
            dg, ts, tv, cs = g("digits"), g("tick_size"), g("tick_value_usd_per_lot"), g("contract_size")
            if dg and ts and not math.isclose(ts["value"], 10 ** -dg["value"], rel_tol=1e-6):
                add("WARN", sym, "tick_size", f"{cat}: tick_size {ts['value']} differs from 10^-digits ({10 ** -dg['value']})")
            if ts and tv and cs and sym.endswith("USD"):
                expect = cs["value"] * ts["value"]                  # USD-quoted pair: tick value in USD = contract * tick
                if not math.isclose(tv["value"], expect, rel_tol=0.01):
                    add("ERROR", sym, "tick_value_usd_per_lot", f"{cat}: tick value {tv['value']} inconsistent with contract*tick = {expect}")
    # cross-category conflicts (reported, never silently resolved)
    for sym in SYMBOLS:
        for f in FIELDS:
            vals = {c: specset.get(c, sym, f) for c in ("A_OFFICIAL", "B_SERVER", "C_THIRD")}
            vals = {c: r["value"] for c, r in vals.items() if r}
            if len(set(map(str, vals.values()))) > 1:
                add("CONFLICT", sym, f, f"categories disagree: {vals}")
    for sym in SYMBOLS:
        for f, (_, _, _, req) in FIELDS.items():
            if req and not specset.get("B_SERVER", sym, f):
                add("MISSING_ACTUAL", sym, f, "no actual-server (B) value: actual-mode execution checks are BLOCKED for this field")
    return out


# direction of harm for 'conservative' resolution: +1 = larger is worse, -1 = smaller is worse
ADVERSE = {"spread_typical_pips": 1, "spread_rollover_pips": 1, "commission_usd": 1, "slippage_pips_per_side": 1,
           "stops_level_points": 1, "stop_out_level_pct": 1, "margin_call_level_pct": 1, "min_volume": 1, "volume_step": 1,
           "leverage": -1, "swap_long": -1, "swap_short": -1}
BASIS_RANK = {"per_side_per_lot": 3, "per_side_unknown_lot_basis": 2, "open_only_per_lot": 1, "round_trip_per_lot": 1}


def resolve(specset, symbol, field, mode="research"):
    """mode='actual': B_SERVER only (else UnknownSpec).
    mode='research': first available of B, A, C, D (best evidence first).
    mode='conservative': B if present; otherwise the MOST ADVERSE value among A, C, D for cost/risk fields (never the most
    favourable). Returns (value, category, record)."""
    if mode == "conservative":
        b = specset.get("B_SERVER", symbol, field)
        if b:
            return b["value"], "B_SERVER", b
        cands = [specset.get(c, symbol, field) for c in ("A_OFFICIAL", "C_THIRD", "D_ASSUMPTION")]
        cands = [r for r in cands if r]
        if not cands:
            raise UnknownSpec(f"{symbol}.{field}: no value in any category")
        if field in ADVERSE:
            r = max(cands, key=lambda r: ADVERSE[field] * r["value"])
        elif field == "commission_basis":
            r = max(cands, key=lambda r: BASIS_RANK.get(r["value"], 0))
        else:
            r = cands[0]                                         # non-cost fields: best evidence first (A, C, D)
        return r["value"], r["category"], r
    if mode == "actual":
        r = specset.get("B_SERVER", symbol, field)
        if not r:
            raise UnknownSpec(f"{symbol}.{field}: no actual-server value (not substituted)")
        return r["value"], "B_SERVER", r
    if mode != "research":
        raise ValueError(mode)
    for cat in RESEARCH_ORDER:
        r = specset.get(cat, symbol, field)
        if r:
            return r["value"], cat, r
    raise UnknownSpec(f"{symbol}.{field}: no value in any category")


def report(specset):
    issues = validate(specset)
    counts = {}
    for i in issues:
        counts[i["level"]] = counts.get(i["level"], 0) + 1
    return {"sources": [{"path": p, "sha256": h} for p, h in specset.sources], "records": len(specset.records),
            "issue_counts": counts, "issues": issues}


if __name__ == "__main__":
    import sys
    ss = SpecSet()
    for p in sys.argv[1:]:
        load_csv(p, ss)
    print(json.dumps(report(ss), indent=1))
