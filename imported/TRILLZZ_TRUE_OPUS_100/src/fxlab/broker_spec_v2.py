"""Broker-specification model v2 (2026-11-21, owner clarification). v1 (broker_spec.py) is preserved unchanged.

Owner fact: NO FundedNext account has been purchased; the owner runs a $5,000 MetaTrader 5 DEMO account.

Five evidence categories (never merged silently):
  A_FN_OFFICIAL   official published FundedNext information (web pages)
  B_FN_SERVER     actual FundedNext trading-server specification -- NOT AVAILABLE (no account purchased)
  C_OWNER_DEMO    the owner's MT5 DEMO server specification (exported read-only by TRILLZZ_SpecExport.mq5)
  D_THIRD_PARTY   third-party historical market data (e.g. HistData bid/ask spreads)
  E_ASSUMPTION    explicit conservative assumptions

Three readiness views, evaluated separately:
  fundednext_actual   B only. Stays BLOCKED (B not available). This is NOT a reason to stop research.
  demo_actual         C for every broker-specification field; model-only fields (slippage) come from E and are labelled.
                      Fields the demo cannot provide (e.g. commission from symbol properties) stay UNKNOWN.
  research            B if present, else the MOST ADVERSE of A, C, D, E for cost/risk fields (never the most favourable).

Guards: a B record must name a FundedNext server and must not be a demo; a C record must come from a DEMO account (the
exporter records ACCOUNT_TRADE_MODE) and is never usable as B, whatever its server name says (a FundedNext free trial is
still C, not B). No network or broker connection is opened here.
"""
import csv
import hashlib
import math
import re

CATEGORIES = ("A_FN_OFFICIAL", "B_FN_SERVER", "C_OWNER_DEMO", "D_THIRD_PARTY", "E_ASSUMPTION")
SYMBOLS = ("AUDUSD", "NZDUSD", "EURUSD", "GBPUSD")
WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")

# field -> (type, unit, kind) ; kind: "spec" = readable from a server, "model" = not a server property
FIELDS = {
    "contract_size": ("num", "units/lot", "spec"), "min_volume": ("num", "lots", "spec"), "volume_step": ("num", "lots", "spec"),
    "max_volume": ("num", "lots", "spec"), "digits": ("int", "", "spec"), "point": ("num", "price", "spec"), "tick_size": ("num", "price", "spec"),
    "tick_value_usd_per_lot": ("num", "account ccy per tick per lot", "spec"),
    "spread_snapshot_points": ("num", "points", "spec"), "spread_float": ("str", "", "spec"),
    "spread_typical_pips": ("num", "pips", "spec"), "spread_rollover_pips": ("num", "pips", "spec"),
    "commission_usd": ("num", "USD", "spec"), "commission_basis": ("enum:per_side_per_lot|round_trip_per_lot|per_side_unknown_lot_basis|open_only_per_lot|none", "", "spec"),
    "swap_mode": ("str", "", "spec"), "swap_long": ("num", "see swap_unit", "spec"), "swap_short": ("num", "see swap_unit", "spec"),
    "swap_unit": ("enum:points|pips|percent|usd_per_lot|disabled|other", "", "spec"), "swap_triple_day": ("enum:" + "|".join(WEEKDAYS), "", "spec"),
    "leverage": ("num", "x", "spec"), "margin_currency": ("str", "", "spec"), "profit_currency": ("str", "", "spec"), "calc_mode": ("str", "", "spec"),
    "margin_initial": ("num", "", "spec"), "margin_0.01_lot_usd": ("num", "USD", "spec"),
    "stops_level_points": ("num", "points", "spec"), "freeze_level_points": ("num", "points", "spec"),
    "execution_mode": ("str", "", "spec"), "trade_mode": ("str", "", "spec"), "filling_modes": ("str", "", "spec"),
    "margin_call_level": ("num", "", "spec"), "stop_out_level": ("num", "", "spec"), "stop_out_mode": ("str", "", "spec"),
    "server_gmt_offset_hours": ("num", "h", "spec"), "server_time_rule": ("str", "", "spec"), "server_name": ("str", "", "spec"), "company": ("str", "", "spec"),
    "account_trade_mode": ("enum:DEMO|REAL|CONTEST", "", "spec"), "account_currency": ("str", "", "spec"), "terminal_build": ("str", "", "spec"),
    "tick_value_account_ccy_per_lot": ("num", "account ccy per tick per lot", "spec"), "margin_0.01_lot_account_ccy": ("num", "account ccy", "spec"),
    "swap_weekday_multipliers": ("str", "", "spec"), "chart_mode": ("str", "", "spec"), "base_currency": ("str", "", "spec"),
    "slippage_pips_per_side": ("num", "pips", "model"),
}
# owner-document spellings accepted as aliases of the v2 category codes
CATEGORY_ALIASES = {"C_OWNER_MT5_DEMO": "C_OWNER_DEMO", "B_FUNDEDNEXT_SERVER": "B_FN_SERVER"}
NEEDED = ("contract_size", "min_volume", "volume_step", "digits", "spread_typical_pips", "spread_rollover_pips", "commission_usd",
          "commission_basis", "swap_long", "swap_short", "swap_unit", "swap_triple_day", "leverage", "stops_level_points",
          "slippage_pips_per_side")
ADVERSE = {"spread_typical_pips": 1, "spread_rollover_pips": 1, "commission_usd": 1, "slippage_pips_per_side": 1,
           "stops_level_points": 1, "min_volume": 1, "volume_step": 1, "leverage": -1, "swap_long": -1, "swap_short": -1}
BASIS_RANK = {"per_side_per_lot": 4, "per_side_unknown_lot_basis": 3, "open_only_per_lot": 2, "round_trip_per_lot": 2, "none": 0}
DEMO_MARKERS = ("demo", "metaquotes", "trial", "contest")


class UnknownSpec(Exception):
    pass


class SpecError(ValueError):
    pass


def _norm(field, raw):
    typ = FIELDS[field][0]
    s = str(raw).strip()
    if s == "" or s.upper() in ("UNKNOWN", "N/A", "NOT STATED", "NOT AVAILABLE", "REDACTED") or s.upper().startswith("REDACTED"):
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
        m = {o.lower(): o for o in typ[5:].split("|")}
        if s.lower() not in m:
            raise SpecError(f"{field}: {raw!r} not in {list(m.values())}")
        return m[s.lower()]
    return s


class SpecSet:
    def __init__(self):
        self.records = []
        self.sources = []

    def add(self, category, symbol, field, value, unit="", source="", captured_utc="", note=""):
        category = CATEGORY_ALIASES.get(category, category)
        if category not in CATEGORIES:
            raise SpecError(f"unknown category {category!r}; must be one of {CATEGORIES}")
        if symbol not in SYMBOLS and symbol != "*":
            raise SpecError(f"symbol {symbol!r} outside the research universe")
        if field not in FIELDS:
            raise SpecError(f"unknown field {field!r}")
        if category != "E_ASSUMPTION" and (not source or not captured_utc):
            raise SpecError(f"{category} {symbol} {field}: source and captured_utc are required")
        if category == "B_FN_SERVER":
            low = source.lower()
            if "fundednext" not in low or any(m in low for m in DEMO_MARKERS):
                raise SpecError("B_FN_SERVER requires a FundedNext (non-demo, non-trial) trading server in `source`")
        if FIELDS[field][2] == "model" and category in ("B_FN_SERVER", "C_OWNER_DEMO"):
            raise SpecError(f"{field} is not a server property; it cannot be category {category}")
        v = _norm(field, value)
        self.records.append({"category": category, "symbol": symbol, "field": field, "value": v, "unit": unit,
                             "source": source, "captured_utc": captured_utc, "note": note})

    def get(self, category, symbol, field):
        hits = [r for r in self.records if r["category"] == category and r["field"] == field and r["symbol"] in (symbol, "*") and r["value"] is not None]
        exact = [r for r in hits if r["symbol"] == symbol]
        return (exact or hits or [None])[0]


def load_csv(path, specset=None):
    s = specset or SpecSet()
    s.sources.append((path, hashlib.sha256(open(path, "rb").read()).hexdigest()))
    for i, row in enumerate(csv.DictReader(open(path, encoding="utf-8-sig")), start=2):
        if not any((v or "").strip() for v in row.values()) or (row.get("category") or "").startswith("#"):
            continue
        try:
            s.add(row["category"].strip(), row["symbol"].strip(), row["field"].strip(), row.get("value", ""),
                  row.get("unit", ""), row.get("source", ""), row.get("captured_utc", ""), row.get("note", ""))
        except (SpecError, ValueError, KeyError) as e:
            raise SpecError(f"{path}:{i}: {e}") from None
    check_demo_provenance(s)
    return s


def check_demo_provenance(s):
    """Every C_OWNER_DEMO record must belong to an export whose account_trade_mode is DEMO."""
    c = [r for r in s.records if r["category"] == "C_OWNER_DEMO"]
    if not c:
        return
    modes = {r["value"] for r in c if r["field"] == "account_trade_mode"}
    if modes != {"DEMO"}:
        raise SpecError(f"C_OWNER_DEMO records require account_trade_mode=DEMO (found {sorted(map(str, modes)) or 'none'})")


def validate(s):
    out = []

    def add(level, sym, f, msg):
        out.append({"level": level, "symbol": sym, "field": f, "message": msg})

    rng = {"contract_size": (1, 1e7), "min_volume": (1e-4, 100), "volume_step": (1e-4, 100), "digits": (2, 6), "tick_size": (1e-6, 0.01),
           "spread_typical_pips": (0, 50), "spread_rollover_pips": (0, 200), "commission_usd": (0, 50), "leverage": (1, 3000),
           "stops_level_points": (0, 10000), "slippage_pips_per_side": (0, 50)}
    for r in s.records:
        if r["value"] is not None and r["field"] in rng and not (rng[r["field"]][0] <= r["value"] <= rng[r["field"]][1]):
            add("ERROR", r["symbol"], r["field"], f"{r['category']} value {r['value']} outside {rng[r['field']]}")
    for cat in CATEGORIES:
        for sym in SYMBOLS:
            g = lambda f: s.get(cat, sym, f)
            mv, st = g("min_volume"), g("volume_step")
            if mv and st and abs(mv["value"] / st["value"] - round(mv["value"] / st["value"])) > 1e-6:
                add("ERROR", sym, "min_volume", f"{cat}: min_volume not a multiple of volume_step")
            ts, tv, cs = g("tick_size"), g("tick_value_usd_per_lot"), g("contract_size")
            acc = s.get(cat, "*", "account_currency")
            usd_account = acc is None or str(acc["value"]).upper() == "USD"   # tick value is in ACCOUNT currency
            if ts and tv and cs and usd_account and not math.isclose(tv["value"], cs["value"] * ts["value"], rel_tol=0.01):
                add("ERROR", sym, "tick_value_usd_per_lot", f"{cat}: tick value {tv['value']} != contract*tick {cs['value'] * ts['value']}")
    for sym in SYMBOLS:
        for f in FIELDS:
            vals = {c: s.get(c, sym, f) for c in ("A_FN_OFFICIAL", "B_FN_SERVER", "C_OWNER_DEMO")}
            vals = {c: r["value"] for c, r in vals.items() if r}
            if len(set(map(str, vals.values()))) > 1:
                add("DIFFERS", sym, f, f"categories differ (expected between official FundedNext and a demo server): {vals}")
    return out


def resolve(s, symbol, field, view="research"):
    """Returns (value, category). Raises UnknownSpec if the view has no admissible value."""
    if view == "fundednext_actual":
        r = s.get("B_FN_SERVER", symbol, field)
        if not r:
            raise UnknownSpec(f"{symbol}.{field}: FundedNext server specification not available")
        return r["value"], "B_FN_SERVER"
    if view == "demo_actual":
        if FIELDS[field][2] == "model":
            r = s.get("E_ASSUMPTION", symbol, field)
        else:
            r = s.get("C_OWNER_DEMO", symbol, field)
        if not r:
            raise UnknownSpec(f"{symbol}.{field}: not available from the owner's demo export")
        return r["value"], r["category"]
    if view != "research":
        raise ValueError(view)
    b = s.get("B_FN_SERVER", symbol, field)
    if b:
        return b["value"], "B_FN_SERVER"
    if field in ("swap_long", "swap_short", "swap_unit"):
        # research swaps are compared in PIPS; categories whose unit cannot be converted (percent/money) are skipped
        best = None
        for cat in ("A_FN_OFFICIAL", "C_OWNER_DEMO", "D_THIRD_PARTY", "E_ASSUMPTION"):
            u = s.get(cat, symbol, "swap_unit")
            if field == "swap_unit":
                continue
            v = s.get(cat, symbol, field)
            if not (u and v):
                continue
            if u["value"] == "pips":
                pips = v["value"]
            elif u["value"] == "points":
                dg = s.get(cat, symbol, "digits") or s.get("E_ASSUMPTION", symbol, "digits")
                if not dg:
                    continue
                pips = v["value"] / 10 ** (dg["value"] - 4)
            else:
                continue
            if best is None or pips < best[0]:
                best = (pips, cat)
        if field == "swap_unit":
            return "pips", "NORMALISED"
        if best is None:
            raise UnknownSpec(f"{symbol}.{field}: no convertible swap value")
        return best[0], best[1]
    cands = [r for r in (s.get(c, symbol, field) for c in ("A_FN_OFFICIAL", "C_OWNER_DEMO", "D_THIRD_PARTY", "E_ASSUMPTION")) if r]
    if not cands:
        raise UnknownSpec(f"{symbol}.{field}: no value in any category")
    if field in ADVERSE:
        r = max(cands, key=lambda r: ADVERSE[field] * r["value"])
    elif field == "commission_basis":
        r = max(cands, key=lambda r: BASIS_RANK.get(r["value"], 0))
    else:
        r = cands[0]
    return r["value"], r["category"]


def readiness(s):
    """Per view and symbol: which NEEDED fields are admissible/unknown, and the view's status."""
    out = {}
    for view in ("fundednext_actual", "demo_actual", "research"):
        out[view] = {}
        for sym in SYMBOLS:
            miss, cats = [], {}
            for f in NEEDED:
                try:
                    cats[f] = resolve(s, sym, f, view)[1]
                except UnknownSpec:
                    miss.append(f)
            if view == "fundednext_actual":
                status = "BLOCKED_NOT_AVAILABLE (no FundedNext account; expected, not a research blocker)" if miss else "READY"
            elif view == "demo_actual":
                has_c = any(v == "C_OWNER_DEMO" for v in cats.values())
                status = "BLOCKED_PENDING_DEMO_EXPORT" if not has_c else ("PARTIAL (unknown: " + ", ".join(miss) + ")" if miss else "READY")
            else:
                status = "READY_CONSERVATIVE" if not miss else "INCOMPLETE"
            out[view][sym] = {"status": status, "missing": miss, "categories": cats}
    return out


def convert_v1_record(rec):
    """Map a v1 record onto v2 categories: A_OFFICIAL->A_FN_OFFICIAL, C_THIRD->D_THIRD_PARTY, D_ASSUMPTION->E_ASSUMPTION.
    v1 B_SERVER never existed with data; it is not converted."""
    m = {"A_OFFICIAL": "A_FN_OFFICIAL", "C_THIRD": "D_THIRD_PARTY", "D_ASSUMPTION": "E_ASSUMPTION"}
    if rec["category"] not in m:
        raise SpecError(f"cannot convert v1 category {rec['category']}")
    return dict(rec, category=m[rec["category"]], field=V1_FIELD_RENAME.get(rec["field"], rec["field"]))


V1_FIELD_RENAME = {"server_gmt_offset": "server_time_rule", "stop_out_level_pct": "stop_out_level", "margin_call_level_pct": "margin_call_level"}


def parse_number(x):
    return float(re.sub(r"[^0-9eE+\-.]", "", str(x)))
