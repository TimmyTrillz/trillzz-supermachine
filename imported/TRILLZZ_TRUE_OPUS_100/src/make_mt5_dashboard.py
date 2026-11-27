"""Offline beginner dashboard for the MT5 terminal validation, history export and next gates.
Reads outputs/mt5/*.json, outputs/MT5_*.csv and external_data/mt5_demo/terminal_runs. Writes outputs/MT5_HISTORY_VISUAL_DASHBOARD.html."""
import csv
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MT5 = os.path.join(ROOT, "outputs", "mt5")
OUT = os.path.join(ROOT, "outputs", "MT5_HISTORY_VISUAL_DASHBOARD.html")
SYM = ("AUDUSD", "NZDUSD", "EURUSD", "GBPUSD")


def main():
    q = json.load(open(os.path.join(MT5, "history_quality.json")))
    g = json.load(open(os.path.join(MT5, "next_gates.json")))
    e = json.load(open(os.path.join(MT5, "weekend_edges_by_year.json")))
    sc = json.load(open(os.path.join(MT5, "spread_comparison_20240513.json")))
    rt = list(csv.DictReader(open(os.path.join(ROOT, "external_data", "mt5_demo", "terminal_runs", "TRILLZZ_risk_tests_result.csv"))))
    spec = [r for r in csv.DictReader(open(os.path.join(ROOT, "outputs", "MT5_DEMO_SERVER_SPECIFICATIONS.csv"))) if r["status"] in ("MATCH", "DIFFERS")]
    # coverage grid
    head = "".join(f"<th>{y}</th>" for y in range(2010, 2025))
    grid = ""
    for s in SYM:
        cells = ""
        for y in range(2010, 2025):
            c = q["per_chunk"].get(f"{s}_M15_{y}.csv", {})
            cov = 1 - (c.get("missing_weekday_share") or 0)
            cls = "ok" if cov >= 0.985 else "mid"
            cells += f'<td class="{cls}" title="{s} {y}: {c.get("bars", 0):,} bars, {100 * cov:.1f}% of weekday slots">{100 * cov:.0f}</td>'
        grid += f"<tr><th>{s}</th>{cells}</tr>"
    clock = "".join(f'<td class="{"ok" if max(e[str(y)]["fri_last"], key=e[str(y)]["fri_last"].get) == "Fri 23:45" else "warn"}">'
                    f'{max(e[str(y)]["fri_last"], key=e[str(y)]["fri_last"].get)[4:]}</td>' for y in range(2010, 2025))
    g1, g2, g3 = g["G1_weekend_reopen_regate"], g["G2_tokyo_fix"], g["G3_weekly_dollar_reversal"]

    def bar(lab, need, allow, unit):
        mx = max(need, allow) * 1.1
        return (f'<div class="gate"><div class="gl">{lab}</div><div class="br"><span>Needed</span><div class="bt"><div class="bf need" style="width:{100 * need / mx:.1f}%"></div></div><b>{need:.2f}{unit}</b></div>'
                f'<div class="br"><span>Allowed</span><div class="bt"><div class="bf allow" style="width:{100 * allow / mx:.1f}%"></div></div><b>{allow:.2f}{unit}</b></div><div class="res no">FAIL</div></div>')
    gates = (bar("G1 Weekend reopen (10 years)", g1["A_4h"]["required_gross"], g1["A_4h"]["ceiling"], " pips")
             + bar("G2 Tokyo fix (AUDUSD)", g2["AUDUSD"]["required_gross"], g2["AUDUSD"]["ceiling_0.15_rms"], " pips")
             + bar("G3 Weekly dollar reversal", g3["required_gross_pct"], g3["ceiling_0.15_rms_pct"], "%"))
    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>MT5 History Check</title><style>
:root{{--bg:#fbfaf7;--card:#fff;--ink:#1f2328;--muted:#5b616b;--line:#e3e0d8;--ok:#1a7f37;--okbg:#dafbe1;--mid:#9a6700;--midbg:#fff8c5;--bad:#b42318;--badbg:#fef3f2;--a:#3a6ea5;--b:#a8c1dc}}
@media (prefers-color-scheme:dark){{:root:not([data-theme="light"]){{--bg:#16181c;--card:#1f2228;--ink:#e8e6e1;--muted:#a2a7b0;--line:#33363d;--ok:#4ac26b;--okbg:#12261a;--mid:#d4a72c;--midbg:#2b2410;--bad:#f97066;--badbg:#3a1d1b;--a:#7fa9d6;--b:#3f5f82}}}}
:root[data-theme="dark"]{{--bg:#16181c;--card:#1f2228;--ink:#e8e6e1;--muted:#a2a7b0;--line:#33363d;--ok:#4ac26b;--okbg:#12261a;--mid:#d4a72c;--midbg:#2b2410;--bad:#f97066;--badbg:#3a1d1b;--a:#7fa9d6;--b:#3f5f82}}
body{{margin:0;background:var(--bg);color:var(--ink);font:15px/1.55 system-ui,-apple-system,Segoe UI,sans-serif}}main{{max-width:1080px;margin:0 auto;padding:24px 16px 64px}}
h1{{font-size:26px;margin:0 0 4px}}h2{{font-size:19px;margin:30px 0 8px}}.small{{color:var(--muted);font-size:13px}}
.cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:10px}}.card{{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:12px 14px}}
.card h4{{margin:0 0 6px;font-size:13px;color:var(--muted);text-transform:uppercase;letter-spacing:.04em}}
table{{border-collapse:collapse;width:100%;background:var(--card);font-size:13px}}td,th{{border:1px solid var(--line);padding:4px 6px;text-align:center}}th{{background:var(--card)}}
td.ok{{background:var(--okbg);color:var(--ok)}}td.mid{{background:var(--midbg);color:var(--mid)}}td.warn{{background:var(--midbg);color:var(--mid)}}.tw{{overflow-x:auto}}
.gate{{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:10px 14px;margin:8px 0}}.gl{{font-weight:600;margin-bottom:4px}}
.br{{display:grid;grid-template-columns:70px 1fr 90px;gap:8px;align-items:center;font-size:13px;margin:3px 0}}.bt{{height:12px}}.bf{{height:12px;border-radius:0 4px 4px 0}}.need{{background:var(--a)}}.allow{{background:var(--b)}}
.res{{font-weight:700;font-size:13px;margin-top:4px}}.no{{color:var(--bad)}}.yes{{color:var(--ok)}}
</style></head><body><main>
<h1>Your MT5 demo: what it can tell us, and what it can't</h1>
<p class="small">TRILLZZ TRUE OPUS · 2026-11-24 · MetaQuotes-Demo server · read-only scripts · no orders · history stops at 31 Dec 2024 · 2025-26 never opened</p>
<div class="cards">
<div class="card"><h4>What was built</h4>6 read-only MT5 scripts, run automatically on your terminal; 15 years of history exported and checked; 3 research gates.</div>
<div class="card"><h4>What actually passed</h4><span class="yes">✓</span> Risk calculator in MT5 = Python ({sum(1 for r in rt if r['result'] == 'PASS')}/{len(rt)})<br><span class="yes">✓</span> Terminal specs = your screenshots ({sum(1 for r in spec if r['status'] == 'MATCH')}/{len(spec)})<br><span class="yes">✓</span> {sum(c['bars'] for c in q['per_chunk'].values()):,} bars, no errors</div>
<div class="card"><h4>What failed</h4><span class="no">✗</span> All 3 strategy ideas failed their evidence gates, so no strategy was built.</div>
<div class="card"><h4>Still unknown</h4>Demo commission (no past trades); real FundedNext costs; the server clock before 2015; why M1 bars weren't returned.</div>
</div>

<h2>1 · How complete is the history? (% of weekday 15-minute slots present)</h2>
<div class="tw"><table><tr><th></th>{head}</tr>{grid}</table></div>
<p class="small">Green ≥ 98.5%. Missing slots are mostly holidays (Christmas, New Year). Your project's 2022-24 data turned out to be exactly these same MetaQuotes-Demo bars.</p>

<h2>2 · Can we trust the clock? (Friday's last bar, server time)</h2>
<div class="tw"><table><tr><th></th>{head}</tr><tr><th>most common</th>{clock}</tr></table></div>
<p class="small">From 2015 the server clearly runs on UTC+2/+3 (European summer time). That's confirmed day by day against HistData. Before 2015 the pattern differs, so those years aren't used for time-of-day ideas until they're checked.</p>

<h2>3 · Are the demo's spreads realistic? (13-17 May 2024, pips)</h2>
<div class="tw"><table><tr><th>Pair</th><th>HistData (median)</th><th>Demo ticks (median)</th><th>Demo quotes with zero spread</th><th>"spread" stored in demo bars</th></tr>
<tr><td>EURUSD</td><td>{sc['EURUSD']['histdata_bar_close_spread_median_pips']:.1f}</td><td>{sc['EURUSD']['mt5_tick_spread_median_pips']:.1f}</td><td>{100 * sc['EURUSD']['mt5_zero_spread_ticks'] / sc['EURUSD']['mt5_ticks']:.0f}%</td><td>{sc['EURUSD']['mt5_bar_spread_field_median_pips']:.1f}</td></tr>
<tr><td>AUDUSD</td><td>{sc['AUDUSD']['histdata_bar_close_spread_median_pips']:.1f}</td><td>{sc['AUDUSD']['mt5_tick_spread_median_pips']:.1f}</td><td>{100 * sc['AUDUSD']['mt5_zero_spread_ticks'] / sc['AUDUSD']['mt5_ticks']:.0f}%</td><td>{sc['AUDUSD']['mt5_bar_spread_field_median_pips']:.1f}</td></tr></table></div>
<p class="small">The demo is as cheap as or cheaper than HistData, and its stored bar spreads are often zero. That's too optimistic for planning a real account, so research keeps the more cautious costs.</p>

<h2>4 · The three strategy gates (needed edge vs what's plausible)</h2>
{gates}
<p class="small">"Needed" = the smallest edge the data could reliably detect plus trading costs (spread, slippage, $7-per-side commission). "Allowed" = a generous, pre-committed limit on what such an idea could plausibly earn. All three need more than is plausible.</p>

<h2>5 · Next highest-value experiment</h2>
<ul><li><b>Widen the universe.</b> The demo server offers thousands of symbols. Ideas that compare many currencies need about 10 or more; four USD pairs can't power them. This needs your approval as a new research scope, still capped at 2024.</li>
<li><b>Pin down real costs.</b> The commission basis on the account you'd actually use changes every gate's arithmetic.</li></ul>
<p class="small">Sources: outputs/mt5/*.json · MT5_HISTORY_AVAILABILITY.csv · MT5_DEMO_SERVER_SPECIFICATIONS.csv · terminal_runs/TRILLZZ_risk_tests_result.csv</p>
</main></body></html>"""
    open(OUT, "w", encoding="utf-8").write(page)
    print("wrote", OUT, len(page))


if __name__ == "__main__":
    main()
