"""Offline, beginner-friendly v12 dashboard: HistData time-zone audit + weekend power gate + batch-5 closure.
Reads only v12 outputs; no network, no external scripts. Writes outputs/WEEKEND_GATE_DASHBOARD.html.
"""
import csv
import html
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V12 = os.path.join(ROOT, "outputs", "v12")
OUT = os.path.join(ROOT, "outputs", "WEEKEND_GATE_DASHBOARD.html")


def f1(x):
    return f"{x:.1f}"


def bar_rows(rows, vmax, unit="pips"):
    out = []
    for lab, v, note in rows:
        w = max(0.5, 100 * v / vmax)
        out.append(f'<div class="br"><span class="bl">{html.escape(lab)}</span><span class="bt"><span class="bf" style="width:{w:.1f}%" '
                   f'title="{html.escape(lab)}: {v:.2f} {unit}{html.escape(note)}"></span></span><span class="bv">{v:.1f}</span></div>')
    return "\n".join(out)


def main():
    g = json.load(open(os.path.join(V12, "weekend_power_gate.json")))
    tz = json.load(open(os.path.join(V12, "tz_audit_summary.json")))
    prof = list(csv.DictReader(open(os.path.join(V12, "REOPEN_SPREAD_PROFILE.csv"))))
    pr = g["designs"]["PRIMARY_large_gaps_ge10"]; se = g["designs"]["SECONDARY_all_weekends"]
    verdict = "PASSED" if g["GATE_PASS"] else "FAILED"
    # time-zone table
    names = {"both_winter": "US and EU both on winter time", "both_summer": "US and EU both on summer time",
             "mismatch_US_summer_EU_winter": "Mismatch weeks (US summer, EU winter)"}
    tzrows = "".join(f"<tr><td>{names[k]}</td><td>{v['days']}</td><td>{v['EST_FIXED']}</td><td>{v['NY_LOCAL']}</td><td><b>{v['EU_DST']}</b></td></tr>"
                     for k, v in tz["by_day_type"].items())
    # spread timeline (median across pairs of per-pair medians)
    order = ["Friday last bar (close)", "reopen bar (open)", "+15 min", "+30 min", "+60 min", "ENTRY bar (open)", "EXIT A_4h (close)", "EXIT B_20h (close)"]
    pairs = sorted({r["pair"] for r in prof})
    blocks = []
    vmax = max(float(r["spread_median_pips"]) for r in prof)
    for p in pairs:
        rows = [(lab, float(r["spread_median_pips"]), f" (p90 {float(r['spread_p90_pips']):.1f}; {r['sampled_weekends']} weekends)")
                for lab in order for r in prof if r["pair"] == p and r["point_in_timeline"] == lab]
        blocks.append(f'<div class="card"><h4>{p}</h4>{bar_rows(rows, vmax)}</div>')
    # power vs ceiling
    pw = []
    for dname, d in (("Large gaps (primary)", pr), ("All weekends (information only)", se)):
        for hn, h in d["horizons"].items():
            req = h["required_gross_pips_BASE"]; ceil = h["ceiling_0.25_mean_abs_gap_pips"]; mx = max(req, ceil) * 1.1
            pw.append(f"""<div class="card"><h4>{dname} · hold {hn.split('_')[1]}</h4>
<div class="br"><span class="bl">Needed per trade</span><span class="bt"><span class="bf need" style="width:{100*h['MDE_net_pips']/mx:.1f}%" title="Smallest detectable net edge: {h['MDE_net_pips']:.2f} pips"></span><span class="bf cost" style="width:{100*h['round_trip_cost_pips']['BASE_$0.14']/mx:.1f}%" title="Round-trip cost: {h['round_trip_cost_pips']['BASE_$0.14']:.2f} pips"></span></span><span class="bv">{req:.1f}</span></div>
<div class="br"><span class="bl">Generous ceiling</span><span class="bt"><span class="bf ceil" style="width:{100*ceil/mx:.1f}%" title="A quarter of the average gap: {ceil:.2f} pips"></span></span><span class="bv">{ceil:.1f}</span></div>
<p class="small">{d['n_events']} pair-weekends, about {h['N_eff']:.0f} effectively independent. Needed = smallest detectable edge {h['MDE_net_pips']:.1f} + costs {h['round_trip_cost_pips']['BASE_$0.14']:.1f} pips. Needs {100*h['required_as_share_of_mean_abs_gap']:.0f}% of the average gap ({d['abs_gap_mean_pips']:.1f} pips) to reverse after entry.</p></div>""")
    fails = ", ".join(g["failed_conditions"]) or "none"
    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Weekend Gate Dashboard</title><style>
:root{{--bg:#fbfaf7;--card:#fff;--ink:#1f2328;--muted:#5b616b;--line:#e3e0d8;--a:#3a6ea5;--b:#a8c1dc;--c:#7a7f87;--bad:#b42318;--badbg:#fef3f2;--ok:#1a7f37}}
@media (prefers-color-scheme:dark){{:root:not([data-theme="light"]){{--bg:#16181c;--card:#1f2228;--ink:#e8e6e1;--muted:#a2a7b0;--line:#33363d;--a:#7fa9d6;--b:#3f5f82;--c:#8b9099;--bad:#f97066;--badbg:#3a1d1b;--ok:#4ac26b}}}}
:root[data-theme="dark"]{{--bg:#16181c;--card:#1f2228;--ink:#e8e6e1;--muted:#a2a7b0;--line:#33363d;--a:#7fa9d6;--b:#3f5f82;--c:#8b9099;--bad:#f97066;--badbg:#3a1d1b;--ok:#4ac26b}}
body{{margin:0;background:var(--bg);color:var(--ink);font:15px/1.55 system-ui,-apple-system,Segoe UI,sans-serif}}
main{{max-width:1040px;margin:0 auto;padding:24px 16px 64px}}h1{{font-size:26px;margin:0 0 4px}}h2{{font-size:19px;margin:32px 0 8px}}h4{{margin:0 0 8px;font-size:14px}}
.small{{color:var(--muted);font-size:13px}}.chips span{{display:inline-block;border:1px solid var(--line);border-radius:999px;padding:2px 10px;margin:4px 6px 0 0;font-size:13px}}
.verdict{{border:2px solid var(--bad);background:var(--badbg);border-radius:8px;padding:14px 16px;margin:16px 0}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:12px}}.card{{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:12px 14px}}
.br{{display:grid;grid-template-columns:150px 1fr 40px;gap:8px;align-items:center;margin:3px 0;font-size:13px}}.bt{{display:flex;gap:2px;height:12px}}
.bf{{display:block;height:12px;background:var(--a);border-radius:0 4px 4px 0}}.bf.need{{background:var(--a)}}.bf.cost{{background:var(--b)}}.bf.ceil{{background:var(--c)}}.bv{{text-align:right;font-variant-numeric:tabular-nums}}
table{{border-collapse:collapse;width:100%;background:var(--card);font-size:14px}}td,th{{border-bottom:1px solid var(--line);padding:6px 8px;text-align:left}}
.tw{{overflow-x:auto}}code{{font-size:13px}}
</style></head><body><main>
<h1>Weekend reopen: is there enough evidence to test it?</h1>
<p class="small">TRILLZZ TRUE OPUS · v12 · 2026-11-20 · research only · development data 2023-24 · no 2025-26 prices used · HistData quotes are third-party, not FundedNext fills</p>
<div class="chips"><span>S019 carry: RESEARCH ONLY</span><span>Old +$119/yr and −$414 carry figures: SUPERSEDED</span><span>No live trading · no payments · risk limits unchanged</span></div>
<div class="verdict"><b>Power gate {verdict}</b> (failed: {fails}). No weekend strategy was built, no returns were looked at, and no extra data was downloaded beyond four audit months.
Even with generous assumptions, the edge we would need to see is bigger than any plausible reversal after costs.</div>

<h2>1 · What clock are the tick files on?</h2>
<p>HistData says its times are "EST without daylight saving". We tested that, day by day, against the project's own candles. Three readings were compared. They only disagree in particular weeks, so a monthly average could not tell them apart.</p>
<div class="tw"><table><tr><th>Kind of day</th><th>Days</th><th>Fixed EST fits</th><th>New York time fits</th><th>European DST fits</th></tr>{tzrows}</table></div>
<p class="small">Winner: <b>European daylight-saving dates</b> (2019-2024). March 2018 behaves like New York time. The "mystery Sunday quotes" from v11 were just the normal Sunday open, shifted one hour by the wrong reading. Every day's best fit beats the runner-up by at least {tz['min_decisiveness_ratio']:.1f}×.</p>

<h2>2 · What does trading cost around the reopen?</h2>
<p>Median bid/ask spread (pips) at each step of the weekend timeline, on the sampled weekends. Hover a bar for the 90th percentile. The plan waits 60 minutes after the reopen before entering, to avoid the widest spreads.</p>
<div class="grid">{''.join(blocks)}</div>
<p class="small">Only {g['G3a_sampled_weekends']} pair-weekends fall in the sampled months. HistData's first quote of the week arrives within 15 minutes of the broker's first bar on {100*g['G3a_share_within_15min']:.0f}% of them, and {100*g['G3b_share_windows_touching_provider_gaps']:.0f}% of their trade windows touch a provider data gap.</p>

<h2>3 · Could we even detect an edge?</h2>
<p>With only about two years of weekends, a test can only "see" an edge above a certain size. Add costs (spread, slippage and the $7-per-side commission, about 1.4 pips at 0.01 lot) and you get the gross reversal we would need. We compared that with a deliberately generous ceiling: a quarter of the average gap reversing after entry.</p>
<div class="grid">{''.join(pw)}</div>
<p class="small">Dark bar: smallest detectable net edge (t = 2.5, 80% power). Light bar: costs. Grey bar: generous ceiling. Built only from gap sizes, spreads and return volatility; no strategy return was computed.</p>

<h2>4 · What happens next</h2>
<ul><li>The weekend-reopen idea is <b>not implemented</b> and not downloaded further. The blocker is <b>power versus cost</b>: too few independent weekends and costs that are large relative to the gaps.</li>
<li>Recommended next distinct mechanism: see <code>WEEKEND_REOPEN_POWER_GATE.md</code> §6.</li>
<li>Owner items still open: the account's real symbol specification (commission basis, swaps, minimum lot) and the <code>/status</code> row in MODEL_ID.md.</li></ul>
<p class="small">Sources: outputs/v12/weekend_power_gate.json · tz_audit_summary.json · REOPEN_SPREAD_PROFILE.csv. Preregistration hash {g['preregistration_sha256'][:16]}….</p>
</main></body></html>"""
    open(OUT, "w", encoding="utf-8").write(page)
    print("wrote", OUT, len(page))


if __name__ == "__main__":
    main()
