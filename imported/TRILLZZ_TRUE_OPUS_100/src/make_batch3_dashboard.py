"""Build outputs/BATCH3_VISUAL_DASHBOARD.html (offline, self-contained) from batch-3 outputs."""
import csv
import json
import os
import sys
from html import escape

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fxlab.data import ROOT

OUT = os.path.join(ROOT, "outputs")
N = json.load(open(os.path.join(OUT, "batch3", "batch3_numbers.json")))
EV = list(csv.DictReader(open(os.path.join(OUT, "BATCH3_EVENT_STUDY.csv"))))
CT = list(csv.DictReader(open(os.path.join(OUT, "BATCH3_CONTROL_COMPARISON.csv"))))
S = N["summary"]
shock = [r for r in EV if r["group"] == "SHOCK_CS"]


def m(g, k="gross", y="ALL"):
    v = S[g][y][k]
    return v["mean"] if v else None


# --- per-event bars: event gross vs matched control mean ---
W, H, PL, PB, PT = 760, 290, 48, 70, 14
vals = [float(c["event_gross_pips"]) for c in CT] + [float(c["matched_control_mean_gross_pips"]) for c in CT]
hi, lo = max(vals + [0]) * 1.15, min(vals + [0]) * 1.15
y = lambda v: PT + (H - PT - PB) * (hi - v) / (hi - lo)
bw = (W - PL - 10) / len(CT)
svg = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Each stress event: AUDUSD 3-day reversal vs matched ordinary days">']
for v in range(int(lo // 25) * 25, int(hi) + 1, 25):
    svg.append(f'<line x1="{PL}" x2="{W-10}" y1="{y(v):.1f}" y2="{y(v):.1f}" class="grid"/><text x="{PL-6}" y="{y(v)+4:.1f}" class="tick" text-anchor="end">{v}</text>')
svg.append(f'<line x1="{PL}" x2="{W-10}" y1="{y(0):.1f}" y2="{y(0):.1f}" class="zero"/>')
for k, c in enumerate(CT):
    x0 = PL + k * bw
    for j, (v, cls) in enumerate(((float(c["event_gross_pips"]), "ev"), (float(c["matched_control_mean_gross_pips"]), "ct"))):
        xa = x0 + bw * (0.15 + 0.36 * j)
        top, bot = (y(v), y(0)) if v >= 0 else (y(0), y(v))
        svg.append(f'<rect x="{xa:.1f}" y="{top:.1f}" width="{bw*0.33:.1f}" height="{max(1,bot-top):.1f}" class="{cls}"><title>{c["shock_day"]} {"event" if j==0 else "matched controls"}: {v:+.1f} pips</title></rect>')
    svg.append(f'<text transform="translate({x0+bw*0.5:.1f},{H-PB+12}) rotate(-45)" class="tick" text-anchor="end">{c["shock_day"]}</text>')
svg.append("</svg>")
evbars = "".join(svg)

# --- group comparison (horizontal bars) ---
rows = [("Stress events (proxy z >= 2)", "SHOCK_CS"), ("Matched ordinary days", "MATCHED_CONTROL_POOL"),
        ("High-volatility days (benchmark)", "BENCH_RV_SHOCK"), ("Large AUD move days (benchmark)", "BENCH_LARGE_MOVE"),
        ("5 days after stress (placebo)", "PLACEBO_LAG5"), ("Broker-spread stress (descriptive)", "DESC_SPR_SHOCK")]
mx = max(abs(m(g) if g != "MATCHED_CONTROL_POOL" else S[g]["ALL"]["gross"]["mean"]) for _, g in rows)
grp = ""
for lab, g in rows:
    if g == "MATCHED_CONTROL_POOL":
        v, n = S[g]["ALL"]["gross"]["mean"], S[g]["ALL"]["gross"]["n"]; nb = S[g]["ALL"]["base"]["mean"]
    else:
        v, n, nb = m(g), S[g]["ALL"]["gross"]["n"], m(g, "base")
    w = 50 * abs(v) / mx
    bar = (f'<span class="neg" style="margin-left:{50-w:.1f}%;width:{w:.1f}%"></span>' if v < 0 else
           f'<span class="pos" style="margin-left:50%;width:{w:.1f}%"></span>')
    grp += f'<div class="grow"><div class="glab">{escape(lab)} <small>n={n}</small></div><div class="gbar">{bar}</div><div class="gval">{v:+.1f} gross · {nb:+.1f} net pips</div></div>'

g = N["gates"]
gate_rows = "".join(f'<tr><td>{escape(k.split(" ")[0])}</td><td>{escape(k[3:])}</td><td class="{"ok" if v["pass"] else "bad"}">{"pass" if v["pass"] else "FAIL"}</td></tr>'
                    for k, v in g.items())
ev_rows = "".join(f'<tr><td>{r["shock_day_broker"]}</td><td>{float(r["cs_stress_z"]):.1f}</td><td>{float(r["aud_shock_day_ret_pips"]):+.0f}</td>'
                  f'<td>{r["side"]}</td><td>{float(r["gross_pips_3d"]):+.1f}</td><td>{float(r["net_pips_BASE_incl_swap"]):+.1f}</td>'
                  f'<td>{float(r["net_usd_BASE_0.01lot"]):+.2f}</td><td>{r["swap_nights"]}</td><td>{"yes" if r["crosses_weekend"]=="True" else "no"}</td></tr>'
                  for r in shock)
inc = N["incremental"]; reg = N["regression"]
tot_usd = sum(float(r["net_usd_BASE_0.01lot"]) for r in shock)
cost_rows = "".join(f'<tr><td>{lab}</td><td>{m("SHOCK_CS", k):+.1f}</td><td>{m("SHOCK_CS", k, "2023"):+.1f}</td><td>{m("SHOCK_CS", k, "2024"):+.1f}</td></tr>'
                    for lab, k in (("No costs (gross)", "gross"), ("Standard costs + 0.5 pip/night swap", "base"),
                                   ("Stressed costs + 1.0 pip/night swap", "stress"), ("Stressed costs + 2.0 pip/night swap", "bound")))

html = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Liquidity Shock Test</title>
<style>
:root{{--bg:#fbfaf7;--fg:#1d1d1b;--muted:#66655f;--card:#fff;--line:#e4e2dc;--ok:#1f7a4d;--bad:#b23a3a;--warn:#9a6400;--ev:#c2552d;--ct:#8a8984;--pos:#2f6db5;--neg:#c2552d}}
@media (prefers-color-scheme:dark){{:root:not([data-theme="light"]){{--bg:#161615;--fg:#ecebe6;--muted:#a3a29c;--card:#1f1f1d;--line:#34332f;--ok:#5cc48d;--bad:#e57373;--warn:#e0b04d;--ev:#e58a63;--ct:#8f8e88;--pos:#6fa3e0;--neg:#e58a63}}}}
:root[data-theme="dark"]{{--bg:#161615;--fg:#ecebe6;--muted:#a3a29c;--card:#1f1f1d;--line:#34332f;--ok:#5cc48d;--bad:#e57373;--warn:#e0b04d;--ev:#e58a63;--ct:#8f8e88;--pos:#6fa3e0;--neg:#e58a63}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--fg);font:16px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif}}
main{{max-width:860px;margin:0 auto;padding:28px 16px 72px}}h1{{font-size:1.6rem;margin:0 0 6px}}h2{{font-size:1.15rem;margin:0 0 8px}}
.lead{{color:var(--muted);margin:0 0 14px}}.card{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:18px;margin:18px 0}}
.verdict{{border-left:5px solid var(--bad)}}.big{{font-size:1.35rem;font-weight:700;color:var(--bad)}}
svg{{width:100%;height:auto;display:block}}.grid{{stroke:var(--line)}}.zero{{stroke:var(--muted);stroke-width:1.2}}.tick{{fill:var(--muted);font-size:11px}}
.ev{{fill:var(--ev)}}.ct{{fill:var(--ct)}}.legend{{display:flex;gap:14px;font-size:.85rem;color:var(--muted);flex-wrap:wrap}}.legend i{{display:inline-block;width:12px;height:12px;margin-right:5px;vertical-align:-1px}}
.grow{{display:grid;grid-template-columns:minmax(150px,1.3fr) 2fr minmax(150px,1fr);gap:10px;align-items:center;margin:9px 0;font-size:.9rem}}
.gbar{{position:relative;height:14px;background:linear-gradient(to right,transparent calc(50% - 1px),var(--muted) calc(50% - 1px),var(--muted) calc(50% + 1px),transparent calc(50% + 1px));}}
.gbar span{{display:block;height:100%}}.pos{{background:var(--pos)}}.neg{{background:var(--neg)}}.glab small,.gval{{color:var(--muted)}}
.tw{{overflow-x:auto}}table{{border-collapse:collapse;width:100%;font-size:.86rem;font-variant-numeric:tabular-nums}}th,td{{padding:6px 8px;border-bottom:1px solid var(--line);text-align:right;white-space:nowrap}}
th:first-child,td:first-child,td:nth-child(2){{text-align:left}}td.ok{{color:var(--ok);font-weight:700}}td.bad{{color:var(--bad);font-weight:700}}
.two{{display:grid;grid-template-columns:1fr 1fr;gap:14px}}.box{{border:1px solid var(--line);border-radius:10px;padding:12px}}
.stat{{display:flex;gap:12px;flex-wrap:wrap}}.stat div{{flex:1;min-width:130px;border:1px solid var(--line);border-radius:10px;padding:10px}}.stat b{{display:block;font-size:1.3rem}}
@media (max-width:600px){{.two{{grid-template-columns:1fr}}.grow{{grid-template-columns:1fr}}}}
</style></head><body><main>
<h1>Does FX "liquidity stress" predict an AUDUSD bounce?</h1>
<p class="lead">Batch 3 research test (S017) on 2023-2024 development data. Plain-English summary of a pre-registered experiment. No real money was traded.</p>
<section class="card verdict"><div class="big">Verdict: REJECTED</div>
<p>After days that looked "stressed" across EUR, GBP and NZD, AUDUSD did <b>not</b> bounce back over the next three trading days.
On average it kept moving the same way. All five pre-registered tests failed, so no trading strategy was built.</p></section>

<section class="card"><h2>What is a "liquidity shock"?</h2>
<p>Market <b>liquidity</b> is how easily you can trade without moving the price: tight bid-ask spreads, lots of orders waiting.
In a <b>liquidity shock</b>, dealers pull back, spreads widen and prices can be pushed too far. Research on stocks (Nagel 2012) found that whoever
provides liquidity in those moments, by buying what others are dumping, tends to be rewarded when prices bounce back.</p>
<div class="two"><div class="box"><b>Real liquidity (what we would want)</b><br>Order-book depth, actual executable spreads, dealer quotes.
Studied in FX by Mancini, Ranaldo &amp; Wrampelmeyer using interbank data from 2007-09.</div>
<div class="box"><b>Our proxy (what we can compute)</b><br>A formula (Corwin-Schultz) applied to 15-minute <i>bid-only</i> candle highs and lows.
On bid-only data it <b>cannot</b> see a spread; it mostly reflects short-term price jumpiness. It is an indirect hint, not a measurement.</div></div></section>

<section class="card"><h2>The test in numbers</h2><div class="stat">
<div><b>{len(shock)}</b>stress events (2023: {sum(1 for r in shock if r['year']=='2023')}, 2024: {sum(1 for r in shock if r['year']=='2024')})</div>
<div><b>{m('SHOCK_CS'):+.1f}</b>avg gross pips (needed &gt; 0)</div>
<div><b>{m('SHOCK_CS','base'):+.1f}</b>avg net pips after costs + swap</div>
<div><b>${tot_usd:+.2f}</b>total of all 10 events at 0.01 lot</div></div>
<p class="lead">At least 20 independent events (8 per year) were required before any conclusion could be trusted. Only {len(shock)} occurred.
Win rate: {sum(1 for r in shock if float(r['net_pips_BASE_incl_swap'])>0)}/{len(shock)} events net positive.
Worst single event: {min(float(r['net_usd_BASE_0.01lot']) for r in shock):+.2f} $. Because no strategy qualified, there is no profit factor or strategy drawdown to report.</p></section>

<section class="card"><h2>Each stress event vs similar ordinary days</h2>
<div class="legend"><span><i style="background:var(--ev)"></i>stress event: AUDUSD 3-day reversal (pips)</span><span><i style="background:var(--ct)"></i>average of 5 matched ordinary days</span></div>
{evbars}
<p class="lead">Above zero = AUDUSD bounced back as predicted; below zero = it kept going. Stress events averaged {inc['mean']:+.1f} pips
<i>worse</i> than matched days. The 95% range runs from {inc['ci95'][0]:+.0f} to {inc['ci95'][1]:+.0f} pips: no detectable effect.</p></section>

<section class="card"><h2>Could something else explain it?</h2>{grp}
<p class="lead">Bars show average 3-day reversal in pips (right = bounce, left = continuation). Large AUD moves did bounce on average, but only in 2024
and only over {S['BENCH_LARGE_MOVE']['ALL']['gross']['n']} events, so it is a side observation, not a new strategy. The stress proxy itself added nothing
(regression effect {reg['coef']['shock']:+.1f} pips, range {reg['shock_ci95_monthblock'][0]:+.0f} to {reg['shock_ci95_monthblock'][1]:+.0f}).</p></section>

<section class="card"><h2>Cost sensitivity (average pips per stress event)</h2><div class="tw"><table>
<thead><tr><th>Cost assumption</th><th>All</th><th>2023</th><th>2024</th></tr></thead><tbody>{cost_rows}</tbody></table></div>
<p class="lead">Costs (about 4.3 pips per event including 2-5 nights of conservative swap) make it worse, but they are not the main problem: the result is negative before any costs.</p></section>

<section class="card"><h2>The five pre-registered tests</h2><div class="tw"><table><thead><tr><th>Gate</th><th>What it asked</th><th>Result</th></tr></thead><tbody>{gate_rows}</tbody></table></div></section>

<section class="card"><h2>Every stress event</h2><div class="tw"><table>
<thead><tr><th>Stress day</th><th>Stress z</th><th>AUD move that day</th><th>Trade</th><th>3-day gross</th><th>Net pips</th><th>Net $ (0.01 lot)</th><th>Swap nights</th><th>Over weekend</th></tr></thead>
<tbody>{ev_rows}</tbody></table></div></section>

<section class="card"><h2>Could it serve a $5,000 funded account?</h2>
<p><b>No.</b> It stays inside every safety limit (one AUDUSD position of about $650 against the $1,000 ceiling; worst stop risk $11.80 against the $12.50 budget;
worst floating loss about $12), but it trades only about 5 times a year and showed no edge. Even a real 10-pip edge would earn roughly $5 a year at the 0.01-lot size,
against a $400 profit target.</p>
<p><b>Statistically reliable?</b> No. With 10 events every estimate is very uncertain, and all point estimates were on the wrong side anyway.</p></section>
<p class="lead">Generated by <code>src/make_batch3_dashboard.py</code> from <code>BATCH3_EVENT_STUDY.csv</code>, <code>BATCH3_CONTROL_COMPARISON.csv</code> and
<code>batch3/batch3_numbers.json</code>. Engine v5 (clock exits + swap). Model: claude-opus-5-5.</p>
</main></body></html>"""
open(os.path.join(OUT, "BATCH3_VISUAL_DASHBOARD.html"), "w", encoding="utf-8").write(html)
print("dashboard written", len(html))
