"""Controlled multi-currency expansion: deliverables (no new computation of returns).

Reads (all local, <= 2024-12-31 data or present-day non-price metadata):
  external_data/mt5_demo/terminal_runs/currency_audit_v101.csv           (PASS/FAIL only; no rates)
  external_data/mt5_demo/terminal_runs/new4_TRILLZZ_spec_export_*.csv    (REDACTED rows are dropped)
  external_data/mt5_demo/terminal_runs/history_availability_new4.csv
  outputs/mt5/multi_quality_pilot.json, multi_quality_full.json, expanded_gates_x1.json
Writes outputs/DEMO_GBP_USD_CURRENCY_AUDIT.md, MULTI_CURRENCY_SYMBOL_SPECIFICATIONS.csv, NEW_SYMBOL_DATA_AVAILABILITY.csv,
MULTI_CURRENCY_DATA_QUALITY.md, EXPANDED_UNIVERSE_POWER_GATES.md, EXPANDED_UNIVERSE_RESEARCH_RESULTS.csv,
MULTI_CURRENCY_BEGINNER_DASHBOARD.html.
"""
import csv
import glob
import json
import os
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "outputs")
MT5 = os.path.join(OUT, "mt5")
RUNS = os.path.join(ROOT, "external_data", "mt5_demo", "terminal_runs")
NEW = ("USDJPY", "USDCHF", "USDCAD", "EURGBP")
DATE = "2026-11-26"
MODEL = "claude-opus-5-5"


def audit():
    rows = [r for r in csv.reader(open(os.path.join(RUNS, "currency_audit_v101.csv"))) if r and not r[0].startswith("#")][1:]
    acct = {r[2]: r[3] for r in rows if r[0] == "account"}
    syms = sorted({r[1] for r in rows if r[0] == "symbol"})
    tests = {}
    for r in rows:
        if r[0] == "profit_test":
            tests.setdefault(r[1], {})[r[2]] = r[3]
    prof = {r[1]: r[3] for r in rows if r[0] == "symbol" and r[2] == "profit_currency"}
    lines = [f"# Demo account currency audit: GBP account, USD risk model", "",
             f"Date: {DATE}. Model: {MODEL}. Source: `external_data/mt5_demo/terminal_runs/currency_audit_v101.csv`, written by",
             "`TRILLZZ_CurrencyAudit.mq5` v1.01, run in MT5 build 6327 on MetaQuotes-Demo on 2026-11-24. Read-only, no orders.", "",
             "## Account (measured in the terminal)",
             f"- Account currency: **{acct.get('account_currency')}**. Balance {acct.get('balance_account_ccy')}, equity {acct.get('equity_account_ccy')} (account currency).",
             f"- Leverage 1:{acct.get('leverage')}. Margin mode {acct.get('margin_mode')}.",
             "- **The demo is a £5,000 GBP account, not $5,000.** The funded-account risk model stays in **USD**: $12.50 per trade, $25",
             "  aggregate, $50 daily, $150 overall. These are never reinterpreted as £12.50 etc.", "",
             "## Profit-calculation checks (0.01 lot, 100-point move)",
             "| Symbol | Profit currency | Hand calc = OrderCalcProfit (1%) | Tick value consistent (1%) | Sign correct |", "|---|---|---|---|---|"]
    allpass = True
    for s in syms:
        t = tests.get(s, {})
        ok = t.get("pass_hand_1pct") == "PASS" and t.get("pass_tickvalue_1pct") == "PASS" and t.get("ordercalcprofit_sign_positive") == "YES"
        allpass &= ok
        lines.append(f"| {s} | {prof.get(s, '')} | {t.get('pass_hand_1pct', 'n/a')} | {t.get('pass_tickvalue_1pct', 'n/a')} | {t.get('ordercalcprofit_sign_positive', 'n/a')} |")
    lines += ["", f"**Result: {'ALL PASS' if allpass else 'NOT ALL PASS'}** ({len(syms)} symbols).", "",
              "## How conversion is done in research (`src/fxlab/currency.py`)",
              "- P&L is computed in the symbol's quote (profit) currency, then converted to USD for the risk limits.",
              "- Conversion uses only the **historical** rate at the trade's own close (the same rule MT5 uses); one hop via USD",
              "  reuses that close. There is no present-day rate anywhere: the RateTable **fails closed** on a missing or stale",
              "  rate instead of guessing.",
              "- Converting to the GBP demo account is reported separately and never replaces the USD model.", "",
              "## Protected-data hygiene",
              "- v1.00 of the audit and v1.00 of the spec exporter wrote values that encode present-day rates (relative errors,",
              "  account-currency tick values and margins). They were **redacted** (incident log entries 2-3). v1.01 and v1.02",
              "  write PASS/FAIL only, and a test enforces this.", "",
              "## Owner action",
              "- Please confirm the target plan is the USD $5,000 model. The demo's GBP currency is fine for testing mechanics only."]
    open(os.path.join(OUT, "DEMO_GBP_USD_CURRENCY_AUDIT.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    return allpass, len(syms), acct


def specs():
    f = sorted(glob.glob(os.path.join(RUNS, "new4_TRILLZZ_spec_export_*.csv")))[-1]
    rows = [r for r in csv.DictReader(open(f)) if r["value"] != "REDACTED"]
    with open(os.path.join(OUT, "MULTI_CURRENCY_SYMBOL_SPECIFICATIONS.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["category", "symbol", "field", "value", "unit", "captured_utc", "terminal_note", "research_use"])
        for r in rows:
            use = "UNKNOWN: research uses $7/lot/side" if r["field"] == "commission_usd" else (
                "snapshot only; not a typical spread; research uses frozen conservative spread" if r["field"] == "spread_snapshot_points" else (
                    "present-day snapshot; not historical financing" if r["field"].startswith("swap_") and r["field"] != "swap_triple_day" else ""))
            w.writerow([r["category"], r["symbol"], r["field"], r["value"], r["unit"], r["captured_utc"], r["note"], use])
    return len(rows), os.path.basename(f)


def availability(full):
    rows = [r for r in csv.reader(open(os.path.join(RUNS, "history_availability_new4.csv"))) if r and not r[0].startswith("#")]
    hdr, rows = rows[0], rows[1:]
    ix = {h: i for i, h in enumerate(hdr)}
    with open(os.path.join(OUT, "NEW_SYMBOL_DATA_AVAILABILITY.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["symbol", "kind", "timeframe", "year", "server_count", "exported_m15_bars", "ticks_with_bid_and_ask", "usable_for_time_of_day"])
        for r in rows:
            s, k, tf, y = r[ix["symbol"]], r[ix["kind"]], r[ix["timeframe"]], int(r[ix["year"]])
            ex = full["files"].get(f"{s}_M15_{y}.csv", {}).get("bars", "") if (k == "BARS" and tf == "M15") else ""
            w.writerow([s, k, tf, y, r[ix["count"]], ex, r[ix["quotes_with_bid_and_ask"]] if k.startswith("TICKS") else "",
                        ("yes" if y >= 2015 else "no (2010-2014 clock unresolved)") if (k == "BARS" and tf == "M15") else ""])
    return rows, ix


def quality(pilot, full):
    L = [f"# Multi-currency data quality (MetaQuotes-Demo, USDJPY, USDCHF, USDCAD, EURGBP)", "",
         f"Date: {DATE}. Model: {MODEL}. Source: read-only MT5 scripts run on {DATE} (terminal auto-updated to build 6331 before",
         "the run). Pilot `run_TRILLZZ_HistoryPilot_new4.ini`, full export `run_TRILLZZ_HistoryExport_new4.ini`. Hard cutoff",
         "2024-12-31 23:59:59 server time. Single provider (MetaQuotes-Demo); no other provider merged.", "",
         "## Full export 2010-2024 (60 yearly files; SHA-256 in `external_data/mt5_demo/hist_new4_SHA256SUMS.txt`)",
         "| Symbol | Files | Bars | After 2024 | Duplicates | Out of order | Off 15-min grid | OHLC errors | Missing weekday bars | Flat 1-tick bars | Jumps > 20 pips |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    tot = {}
    for s in NEW:
        fs = {k: v for k, v in full["files"].items() if k.startswith(s + "_")}
        t = lambda x: sum(v[x] for v in fs.values())
        tot[s] = {"files": len(fs), "bars": t("bars"), "post": t("post_cutoff"), "dup": t("duplicates"), "ohlc": t("ohlc_violations")}
        L.append(f"| {s} | {len(fs)} | {t('bars'):,} | {t('post_cutoff')} | {t('duplicates')} | {t('non_increasing')} | {t('off_grid')} | {t('ohlc_violations')} | {t('intraweek_missing_bars'):,} | {t('stale_flat_bars')} | {t('jumps_over_20pips')} |")
    jy = sorted(((v["jumps_over_20pips"], k) for k, v in full["files"].items() if k.split("_")[0] in NEW), reverse=True)[:4]
    L += ["", "- Missing weekday bars are mostly holidays (about 70 per year per symbol, roughly 0.3% of slots).",
          "- Jumps over 20 pips cluster where real events happened: " + ", ".join(f"{k.replace('.csv', '')} ({n})" for n, k in jy) +
          ". The largest counts are the 2022-2024 yen moves (including the 2024 interventions); the 2015 files also show jumps,"
          " which fit the January 2015 SNB move. They are real market moves and are not removed.",
          "", "## Server clock (most common last Friday bar, server time)", "| Year | " + " | ".join(NEW) + " |", "|---|" + "---|" * len(NEW)]
    for y in range(2010, 2025):
        cells = []
        for s in NEW:
            fl = full["files"].get(f"{s}_M15_{y}.csv", {}).get("fri_last", {})
            cells.append(max(fl, key=fl.get)[4:] if fl else "")
        L.append(f"| {y} | " + " | ".join(cells) + " |")
    L += ["", "From 2015 the new symbols close at 23:45 server time, as the original four do (UTC+2/+3, EU rule). 2010-2014",
          "differs and stays **unresolved**, so time-of-day gates use 2015-2024 only.", "",
          "## EURGBP triangular consistency (EURGBP vs EURUSD / GBPUSD at the same server timestamp)",
          "| Year file | Matched bars | Median (bp) | 99th pct (bp) | Max (bp) |", "|---|---|---|---|---|"]
    for k, v in sorted(full["triangular_EURGBP"].items()):
        L.append(f"| {k.replace('.csv', '')} | {v['n']:,} | {v['median_bp']:.2f} | {v['p99_bp']:.2f} | {v['max_bp']:.1f} |")
    L += ["", "Median below 2 bp in every year: the cross is internally consistent with the two USD legs.", "",
          "## Bar spread field and pilot ticks",
          "| Pilot file | Ticks | Zero-spread ticks | Median spread (pips) | 90th pct | 99th pct |", "|---|---|---|---|---|---|"]
    for k, v in pilot["ticks"].items():
        L.append(f"| {k.replace('.csv', '')} | {v['ticks']:,} | {v['zero_spread']:,} | {v['spread_pips_median']:.1f} | {v['spread_pips_p90']:.1f} | {v['spread_pips_p99']:.1f} |")
    zs = [v["spread_zero_share"] for k, v in pilot["files"].items()]
    L += ["", f"- The bar `spread` field is zero in up to {100 * max(zs):.0f}% of pilot bars (recent years). It is **not used for costs**.",
          "- EURGBP ticks were missing from the 1-hour March samples (0 of 15 years), but the May 2024 pilot window did return",
          "  EURGBP ticks. This is a sampling or server-side gap, not evidence of a costless market.",
          "- USDCHF and USDCAD tick history: 13 of 15 sampled years (none in 2010-2011).", "",
          "**Verdict:** the M15 data for all four symbols is fit for unconditional (power) research from 2015-2024. It is not an",
          "execution tape."]
    open(os.path.join(OUT, "MULTI_CURRENCY_DATA_QUALITY.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    return tot


def gates(x):
    g = x["X1_tokyo_fix_USDJPY"]; ti = x.get("pilot_tick_spread_info_not_used") or {}
    nocomm = g["MDE_net_pips"] + g["cost_parts"]["spread"] + g["cost_parts"]["slippage_2_sides"]
    L = ["# Expanded-universe power gates: final results", "",
         f"Date: {DATE}. Model: {MODEL}. Rules frozen in `outputs/mt5/EXPANDED_GATES_PREREGISTRATION.md`, sealed",
         f"`{x['preregistration_sha256'][:8]}…` on 2026-11-24 before any new-symbol number was computed. The script",
         "(`src/mt5_expanded_gates.py`) refuses to run if the hash differs. Unconditional quantities only: **the mean window",
         "return was not computed**.", "",
         "| Gate | Verdict | Needed | Allowed | Reason |", "|---|---|---|---|---|",
         f"| X1 Tokyo-fix USD demand (USDJPY, 00:00-01:00 UTC, weekdays 2015-2024) | **FAIL** | {g['required_gross_pips']:.2f} pips | {g['ceiling_0.15_rms_pips']:.2f} pips | Cost alone ({g['cost_pips']:.2f}) exceeds the allowance |",
         "| X2 Dollar-neutral G7 carry | **FAIL (data)** | historical financing series | none exists | No broker swap history; present-day swap snapshot only. Literature-Sharpe power also short (t 3.49 < 3.72) |",
         "| X3 Safe-haven rotation | **FAIL (data)** | licensed daily equity-stress series | none found | FX-price proxies not allowed by the frozen rule |", "",
         "## X1 arithmetic",
         f"- Windows: **{g['days']:,}** weekdays with both the 00:00 and 00:45 UTC bars present.",
         f"- RMS of the 1-hour window return: **{g['rms_pips']:.2f} pips**. Allowance = 0.15 × RMS = **{g['ceiling_0.15_rms_pips']:.2f} pips**.",
         f"- Detectable edge = 3.72 × {g['rms_pips']:.2f} / √{g['days']:,} = **{g['MDE_net_pips']:.2f} pips**.",
         f"- Cost = 1.0 spread + 0.6 slippage + {g['cost_parts']['commission_mean']:.2f} commission (each event's own USDJPY price) = **{g['cost_pips']:.2f} pips**.",
         f"- Needed = {g['MDE_net_pips']:.2f} + {g['cost_pips']:.2f} = **{g['required_gross_pips']:.2f} pips**, against {g['ceiling_0.15_rms_pips']:.2f} allowed. Required per-trade Sharpe {g['required_per_trade_sharpe']:.3f} > 0.15.", "",
         "## Robustness (information only; the frozen verdict is not changed)",
         f"- With **zero** commission: {nocomm:.2f} pips needed vs {g['ceiling_0.15_rms_pips']:.2f}, still FAIL.",
         (f"- Pilot ticks in the same window (13-17 May 2024) show a median spread of {ti['spread_pips_median']:.1f} pips, close to the frozen 1.0. A cheaper"
          " spread would not rescue the gate." if ti else "- No pilot tick sample."), "",
         "## Decision",
         "- No expanded-universe hypothesis passes, so **nothing is frozen or backtested** and no strategy is built.",
         "- EURJPY was planned only if a gate passed. It was **not** added.",
         "- Together with G2 (AUD/NZD), the Tokyo-fix mechanism is now closed: it is too small relative to retail costs in a",
         "  1-hour window."]
    open(os.path.join(OUT, "EXPANDED_UNIVERSE_POWER_GATES.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    with open(os.path.join(OUT, "EXPANDED_UNIVERSE_RESEARCH_RESULTS.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["gate", "symbols", "sample", "verdict", "failure_type", "needed", "allowed", "unit", "n_events", "rms", "cost", "mde_net", "seal_sha256_prefix", "returns_computed"])
        w.writerow(["X1_TOKYO_FIX_USDJPY", "USDJPY", "weekdays 2015-2024, 00:00-01:00 UTC", "FAIL", "power+cost", f"{g['required_gross_pips']:.4f}", f"{g['ceiling_0.15_rms_pips']:.4f}", "pips",
                    g["days"], f"{g['rms_pips']:.4f}", f"{g['cost_pips']:.4f}", f"{g['MDE_net_pips']:.4f}", x["preregistration_sha256"][:8], "no (RMS only)"])
        w.writerow(["X2_G7_CARRY", "AUD,NZD,EUR,GBP,JPY,CHF,CAD vs USD", "2010-2024 monthly", "FAIL", "data (D2: no historical financing)", "", "", "", "", "", "", "", x["preregistration_sha256"][:8], "no"])
        w.writerow(["X3_SAFE_HAVEN", "JPY,CHF vs AUD,NZD,CAD", "2010-2024 daily", "FAIL", "data (no licensed equity-stress series)", "", "", "", "", "", "", "", x["preregistration_sha256"][:8], "no"])
    return g


def dashboard(allpass, nsym, acct, tot, g, pilot):
    mx = max(g["required_gross_pips"], g["ceiling_0.15_rms_pips"]) * 1.1
    parts = [("Detectable edge", g["MDE_net_pips"], "a"), ("Spread", 1.0, "b"), ("Slippage", 0.6, "c"), ("Commission", g["cost_parts"]["commission_mean"], "d")]
    seg = "".join(f'<div class="seg {c}" style="width:{100 * v / mx:.2f}%" title="{n}: {v:.2f} pips"></div>' for n, v, c in parts)
    leg = "".join(f'<span><i class="sw {c}"></i>{n} {v:.2f}</span>' for n, v, c in parts)
    rows = "".join(f"<tr><td>{s}</td><td>{t['files']}</td><td>{t['bars']:,}</td><td>{t['post']}</td><td>{t['dup']}</td><td>{t['ohlc']}</td></tr>" for s, t in tot.items())
    tk = pilot.get("x1_tick_info") or {}
    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Multi-Currency Check</title><style>
:root{{--bg:#fbfaf7;--card:#fff;--ink:#1f2328;--muted:#5b616b;--line:#e3e0d8;--ok:#1a7f37;--bad:#b42318;--a:#2f5d8c;--b:#7a9cc6;--c:#b9cbe3;--d:#8a6d3b;--al:#1f2328}}
@media (prefers-color-scheme:dark){{:root:not([data-theme="light"]){{--bg:#16181c;--card:#1f2228;--ink:#e8e6e1;--muted:#a2a7b0;--line:#33363d;--ok:#4ac26b;--bad:#f97066;--a:#8fb6e3;--b:#5d84b3;--c:#3c587c;--d:#c9a86a;--al:#e8e6e1}}}}
:root[data-theme="dark"]{{--bg:#16181c;--card:#1f2228;--ink:#e8e6e1;--muted:#a2a7b0;--line:#33363d;--ok:#4ac26b;--bad:#f97066;--a:#8fb6e3;--b:#5d84b3;--c:#3c587c;--d:#c9a86a;--al:#e8e6e1}}
body{{margin:0;background:var(--bg);color:var(--ink);font:15px/1.55 system-ui,-apple-system,Segoe UI,sans-serif}}main{{max-width:980px;margin:0 auto;padding:24px 16px 64px}}
h1{{font-size:26px;margin:0 0 4px}}h2{{font-size:19px;margin:30px 0 8px}}.small{{color:var(--muted);font-size:13px}}
.cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:10px}}.card{{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:12px 14px}}
.card h4{{margin:0 0 6px;font-size:13px;color:var(--muted);text-transform:uppercase;letter-spacing:.04em}}.yes{{color:var(--ok);font-weight:600}}.no{{color:var(--bad);font-weight:600}}
table{{border-collapse:collapse;width:100%;background:var(--card);font-size:13px}}td,th{{border:1px solid var(--line);padding:5px 8px;text-align:center}}.tw{{overflow-x:auto}}
.track{{position:relative;height:22px;display:flex;gap:2px;margin:24px 0 10px}}.seg{{height:22px}}.seg:last-child{{border-radius:0 4px 4px 0}}
.a{{background:var(--a)}}.b{{background:var(--b)}}.c{{background:var(--c)}}.d{{background:var(--d)}}.allow{{position:absolute;top:-8px;bottom:-8px;width:3px;background:var(--al)}}.allow::after{{content:"allowed";position:absolute;top:-18px;left:4px;font-size:11px;color:var(--ink)}}
.legend{{display:flex;flex-wrap:wrap;gap:14px;font-size:13px;color:var(--muted)}}.sw{{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:5px;vertical-align:-1px}}
</style></head><body><main>
<h1>Adding four new currencies: did anything pass?</h1>
<p class="small">TRILLZZ TRUE OPUS · {DATE} · MetaQuotes-Demo · read-only MT5 scripts · no orders · data stops at 31 Dec 2024 · 2025-26 never opened</p>
<div class="cards">
<div class="card"><h4>Money check</h4><span class="{'yes' if allpass else 'no'}">{'✓' if allpass else '✗'}</span> Profit maths correct on all {nsym} symbols. Your demo is <b>£{float(acct.get('balance_account_ccy', 0)):,.2f} GBP</b>; the risk rules stay in USD.</div>
<div class="card"><h4>New data</h4><span class="yes">✓</span> USDJPY, USDCHF, USDCAD, EURGBP: 15 years each, clean, nothing after 2024.</div>
<div class="card"><h4>Strategy gates</h4><span class="no">✗</span> 0 of 3 passed. Nothing gets built or backtested.</div>
<div class="card"><h4>Still unknown</h4>Real commission; server clock before 2015; historical swap rates.</div>
</div>
<h2>1 · The new data (2010-2024, 15-minute bars)</h2>
<div class="tw"><table><tr><th>Symbol</th><th>Years</th><th>Bars</th><th>After 2024</th><th>Duplicates</th><th>Broken candles</th></tr>{rows}</table></div>
<p class="small">EURGBP lines up with EURUSD ÷ GBPUSD to within about 1 basis point. The demo's stored spreads are often zero, so they're ignored for costs.</p>
<h2>2 · Tokyo fix in USDJPY: needed vs allowed (pips)</h2>
<div class="card"><div class="track">{seg}<div class="allow" style="left:{100 * g['ceiling_0.15_rms_pips'] / mx:.2f}%" title="Allowed: {g['ceiling_0.15_rms_pips']:.2f} pips"></div></div>
<div class="legend">{leg}<span><i class="sw" style="background:var(--al);width:2px"></i>Allowed {g['ceiling_0.15_rms_pips']:.2f}</span></div>
<p>Needed <b>{g['required_gross_pips']:.2f}</b> pips; allowed <b>{g['ceiling_0.15_rms_pips']:.2f}</b>. <span class="no">FAIL</span>. Costs alone ({g['cost_pips']:.2f}) are past the line, and it still fails with zero commission.</p></div>
<p class="small">The 9:55 Tokyo fix moves USDJPY about {g['rms_pips']:.0f} pips in a typical hour. A believable edge is at most 15% of that. Retail costs eat more than all of it. The demo's real tick spreads in that hour (May 2024) were about {tk.get('spread_pips_median', 0):.1f} pips, close to the 1.0 used.</p>
<h2>3 · The other two ideas</h2>
<ul><li><b>Carry across 7 currencies:</b> needs years of historical swap rates. None exist for any retail account, so it can't be tested honestly.</li>
<li><b>Safe-haven rotation (yen/franc after stock-market stress):</b> needs a licensed stock-stress series. None free was found, and using FX prices instead isn't allowed.</li></ul>
<h2>4 · Where this leaves us</h2>
<p>About 28 ideas have now been tested. None beat costs. The tools work, but there's still no strategy.</p>
<p class="small">Sources: DEMO_GBP_USD_CURRENCY_AUDIT.md · MULTI_CURRENCY_DATA_QUALITY.md · EXPANDED_UNIVERSE_POWER_GATES.md · outputs/mt5/expanded_gates_x1.json</p>
</main></body></html>"""
    open(os.path.join(OUT, "MULTI_CURRENCY_BEGINNER_DASHBOARD.html"), "w", encoding="utf-8").write(page)


def main():
    pilot = json.load(open(os.path.join(MT5, "multi_quality_pilot.json")))
    full = json.load(open(os.path.join(MT5, "multi_quality_full.json")))
    x = json.load(open(os.path.join(MT5, "expanded_gates_x1.json")))
    allpass, nsym, acct = audit()
    n, src = specs()
    availability(full)
    tot = quality(pilot, full)
    g = gates(x)
    pilot["x1_tick_info"] = x.get("pilot_tick_spread_info_not_used")
    dashboard(allpass, nsym, acct, tot, g, pilot)
    print("audit all pass", allpass, nsym, "| spec rows", n, src, "| X1", g["verdict"])


if __name__ == "__main__":
    main()
