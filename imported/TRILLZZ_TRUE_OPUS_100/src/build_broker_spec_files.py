"""Write the specification evidence files in config/broker_specs/ (deterministic; no network).

A_official_fundednext.csv  official FundedNext pages (URLs and read dates from ACCOUNT_RULES_EVIDENCE.md; re-read 2026-11-21)
C_third_party_spreads.csv  HistData third-party bid/ask spreads 2023-24 (HISTDATA_V12 convention; NOT FundedNext quotes)
D_conservative_assumptions.csv  this project's conservative research assumptions
B_actual_server_TEMPLATE.csv    blank template for transcribing the real server's symbol specification (rows commented)
"""
import csv
import hashlib
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "config", "broker_specs")
H = ["category", "symbol", "field", "value", "unit", "source", "captured_utc", "note"]
SYM = ("AUDUSD", "NZDUSD", "EURUSD", "GBPUSD")
SC = "https://fundednext.com/general-rules/cfds/symbols-and-conditions"


def write(name, rows):
    with open(os.path.join(OUT, name), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(H); w.writerows(rows)


def main():
    os.makedirs(OUT, exist_ok=True)
    A = [
        ["A_OFFICIAL", "*", "contract_size", "100000", "units/lot", "https://help.fundednext.com/en/articles/8020350-what-is-the-contract-size-of-the-instruments", "2026-11-20", "Forex 100,000 per lot, all accounts (page dated 2026-11-20)"],
        ["A_OFFICIAL", "*", "leverage", "100", "x", SC, "2026-11-21", "Stellar Lite forex 1:100 challenge and funded; leverage help-article tables are images (unread)"],
        ["A_OFFICIAL", "*", "commission_usd", "7", "USD", SC, "2026-11-21", "'$7 on Forex and Oil' for Stellar Lite"],
        ["A_OFFICIAL", "*", "commission_basis", "per_side_unknown_lot_basis", "", SC, "2026-11-21", "'Commission charged per side, fixed by account model'; lot basis not stated"],
        ["A_OFFICIAL", "*", "swap_triple_day", "Wednesday", "", SC, "2026-11-21", "Overnight section: 3x Wednesday for Forex; the same page also says triple-swap days 'vary by instrument and platform' (CONFLICT; verify on server)"],
        ["A_OFFICIAL", "*", "server_gmt_offset", "GMT+2 winter / GMT+3 DST", "", "https://help.fundednext.com/en/articles/9857265-trading-session-time", "2026-11-20", "page dated 2026-07-17"],
    ]
    write("A_official_fundednext.csv", A)
    src = os.path.join(ROOT, "outputs", "v12", "ticks_v12", "EXECUTION_COST_DISTRIBUTIONS.csv")
    h = hashlib.sha256(open(src, "rb").read()).hexdigest()[:16]
    rows = list(csv.DictReader(open(src)))
    C = []
    for s in SYM:
        liq = [float(r["spread_median_pips"]) for r in rows if r["pair"] == s and r["sample_era"] == "2023-24" and r["session_utc"].startswith(("London (", "London-NY"))]
        rol = [float(r["spread_median_pips"]) for r in rows if r["pair"] == s and r["sample_era"] == "2023-24" and r["session_utc"].startswith("Rollover")]
        C.append(["C_THIRD", s, "spread_typical_pips", f"{max(liq):.2f}", "pips", f"outputs/v12/ticks_v12/EXECUTION_COST_DISTRIBUTIONS.csv sha256:{h}", "2026-11-20",
                  "HistData 2023-24 median, London and London-NY sessions (higher of the two); third-party quotes, NOT FundedNext"])
        C.append(["C_THIRD", s, "spread_rollover_pips", f"{rol[0]:.2f}", "pips", f"outputs/v12/ticks_v12/EXECUTION_COST_DISTRIBUTIONS.csv sha256:{h}", "2026-11-20",
                  "HistData 2023-24 rollover-hour median; third-party"])
    write("C_third_party_spreads.csv", C)
    base_spread = {"AUDUSD": 1.2, "NZDUSD": 1.6, "EURUSD": 1.0, "GBPUSD": 1.4}       # engine BASE (ENGINE_AUDIT.md)
    D = []
    for s in SYM:
        D += [["D_ASSUMPTION", s, "spread_typical_pips", base_spread[s], "pips", "", "", "engine BASE assumption"],
              ["D_ASSUMPTION", s, "spread_rollover_pips", 2 * base_spread[s], "pips", "", "", "engine rule: rollover x2 (HistData p90 is higher: light in the tail)"]]
    D += [
        ["D_ASSUMPTION", "*", "min_volume", "0.01", "lots", "", "", "MT4/MT5 retail convention; NOT published by FundedNext"],
        ["D_ASSUMPTION", "*", "volume_step", "0.01", "lots", "", "", "convention; not published"],
        ["D_ASSUMPTION", "*", "digits", "5", "", "", "", "5-digit USD-quoted pairs (project data has 5 digits)"],
        ["D_ASSUMPTION", "*", "tick_size", "0.00001", "price", "", "", "consistent with 5 digits"],
        ["D_ASSUMPTION", "*", "tick_value_usd_per_lot", "1.0", "USD", "", "", "100,000 x 0.00001 for USD-quoted pairs"],
        ["D_ASSUMPTION", "*", "commission_basis", "per_side_per_lot", "", "", "", "stricter reading of '$7 per side': $0.07 per side at 0.01 lot, $0.14 round trip"],
        ["D_ASSUMPTION", "*", "commission_usd", "7", "USD", "", "", "official amount, stricter basis"],
        ["D_ASSUMPTION", "*", "swap_long", "-0.5", "pips", "", "", "scenario S3: 0.5 pip/night charged on BOTH sides (actual swaps unknown)"],
        ["D_ASSUMPTION", "*", "swap_short", "-0.5", "pips", "", "", "scenario S3"],
        ["D_ASSUMPTION", "*", "swap_unit", "pips", "", "", "", ""],
        ["D_ASSUMPTION", "*", "swap_triple_day", "Wednesday", "", "", "", "official statement; server may differ"],
        ["D_ASSUMPTION", "*", "leverage", "30", "x", "", "", "conservative stress (official 1:100)"],
        ["D_ASSUMPTION", "*", "stops_level_points", "30", "points", "", "", "conservative 3-pip minimum stop distance (unknown)"],
        ["D_ASSUMPTION", "*", "execution_mode", "market", "", "", "", "assumed"],
        ["D_ASSUMPTION", "*", "trade_mode", "full", "", "", "", "assumed"],
        ["D_ASSUMPTION", "*", "stop_out_level_pct", "50", "%", "", "", "assumed (not published)"],
        ["D_ASSUMPTION", "*", "margin_call_level_pct", "100", "%", "", "", "assumed (not published)"],
        ["D_ASSUMPTION", "*", "server_gmt_offset", "GMT+2 winter / GMT+3 DST", "", "", "", "project broker-clock hypothesis (matches official page)"],
        ["D_ASSUMPTION", "*", "slippage_pips_per_side", "0.5", "pips", "", "", "conservative (BASE 0.1 liquid / 0.3 thin)"],
    ]
    write("D_conservative_assumptions.csv", D)
    from fxlab.broker_spec import FIELDS
    T = [["#B_SERVER", s, f, "", FIELDS[f][1], "<terminal + account id + screenshot file>", "<UTC capture time>", "transcribe from the platform's Specification window"]
         for s in SYM for f in FIELDS if f != "slippage_pips_per_side"]
    write("B_actual_server_TEMPLATE.csv", T)
    print("written", OUT)


if __name__ == "__main__":
    import sys
    sys.path.insert(0, os.path.join(ROOT, "src"))
    main()
