"""Build outputs/v4/S011_BEGINNER_VISUAL_DASHBOARD_V4.html (clock-corrected, engine v4). Derived from make_s011_dashboard.py; the v3 dashboard is preserved."""
import csv
import json
import os
import sys
from collections import defaultdict
from html import escape

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fxlab.data import ROOT

OUT = os.path.join(ROOT, "outputs")
N = json.load(open(os.path.join(OUT, "v4", "s011_audit_v4_numbers.json")))
N_OLD = json.load(open(os.path.join(OUT, "s011_audit", "audit_numbers.json")))
L = list(csv.DictReader(open(os.path.join(OUT, "v4", "S011_CORRECTED_EVENT_LEDGER_V4.csv"))))
for _r in L:
    _r["net_usd"] = _r["net_usd_v4"]; _r["exit_new_york"] = _r["exit_fill_new_york"]
ROB = list(csv.DictReader(open(os.path.join(OUT, "v4", "S011_ROBUSTNESS_RESULTS_V4.csv"))))
SYMS = ["AUDUSD", "NZDUSD", "EURUSD", "GBPUSD"]
COL = {"AUDUSD": "--a", "NZDUSD": "--n", "EURUSD": "--e", "GBPUSD": "--g"}
NOTES = {"2024-03-20": "Corrected day: the old simulator closed at 2:15 pm (after the announcement) because of a missing candle; now closed at 2:00 pm.",
         "2024-06-12": "US inflation (CPI) data was released at 08:30 New York time, inside the trade. That one 15-minute bar moved EURUSD up 49 pips. Big win, but not clearly caused by the FOMC effect.",
         "2024-11-07": "The day after the US election. Large dollar moves that week. Big win, possibly unrelated to FOMC.",
         "2023-07-26": "Worst day: the dollar strengthened before the statement.",
         "2023-06-14": "Strong day: all four currencies rose against the dollar before the statement."}

days = defaultdict(dict)
for r in L:
    days[r["fomc_statement_day"]][r["symbol"]] = r
order = sorted(days)
day_net = {d: sum(float(days[d][s]["net_usd"]) for s in days[d]) for d in order}

# ---------- per-day stacked bars ----------
W, H, PL, PB, PT = 760, 300, 48, 70, 16
mx = max(sum(max(0, float(days[d][s]["net_usd"])) for s in days[d]) for d in order)
mn = min(sum(min(0, float(days[d][s]["net_usd"])) for s in days[d]) for d in order)
mx, mn = mx * 1.1, mn * 1.15
y = lambda v: PT + (H - PT - PB) * (mx - v) / (mx - mn)
bw = (W - PL - 10) / len(order)
svg = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Net dollars per FOMC day, split by currency">']
for v in range(int(mn // 10) * 10, int(mx) + 1, 10):
    svg.append(f'<line x1="{PL}" x2="{W-10}" y1="{y(v):.1f}" y2="{y(v):.1f}" class="grid"/>'
               f'<text x="{PL-6}" y="{y(v)+4:.1f}" class="tick" text-anchor="end">${v}</text>')
svg.append(f'<line x1="{PL}" x2="{W-10}" y1="{y(0):.1f}" y2="{y(0):.1f}" class="zero"/>')
for k, d in enumerate(order):
    x0 = PL + k * bw + bw * 0.18
    pos, neg = 0.0, 0.0
    for s in SYMS:
        v = float(days[d][s]["net_usd"])
        if v >= 0:
            svg.append(f'<rect x="{x0:.1f}" y="{y(pos+v):.1f}" width="{bw*0.64:.1f}" height="{y(pos)-y(pos+v):.1f}" '
                       f'fill="var({COL[s]})"><title>{d} {s}: ${v:+.2f}</title></rect>')
            pos += v
        else:
            svg.append(f'<rect x="{x0:.1f}" y="{y(neg):.1f}" width="{bw*0.64:.1f}" height="{y(neg+v)-y(neg):.1f}" '
                       f'fill="var({COL[s]})"><title>{d} {s}: ${v:+.2f}</title></rect>')
            neg += v
    svg.append(f'<text x="{x0+bw*0.32:.1f}" y="{y(pos)-4 if day_net[d]>=0 else y(neg)+12:.1f}" class="lbl" '
               f'text-anchor="middle">{day_net[d]:+.0f}</text>')
    svg.append(f'<text transform="translate({x0+bw*0.32:.1f},{H-PB+12}) rotate(-50)" class="tick" text-anchor="end">{d}</text>')
svg.append("</svg>")
bars = "".join(svg)

# ---------- cumulative line ----------
cum, run = [], 0.0
for d in order:
    run += day_net[d]; cum.append(run)
CH = 200
cy = lambda v: 12 + (CH - 40) * (max(cum) * 1.1 - v) / (max(cum) * 1.1 - min(0, min(cum)) + 1e-9)
cx = lambda k: PL + (W - PL - 10) * k / (len(cum) - 1)
pts = " ".join(f"{cx(k):.1f},{cy(v):.1f}" for k, v in enumerate(cum))
line = (f'<svg viewBox="0 0 {W} {CH}" role="img" aria-label="Cumulative net dollars across the 16 FOMC days">'
        f'<line x1="{PL}" x2="{W-10}" y1="{cy(0):.1f}" y2="{cy(0):.1f}" class="zero"/>'
        f'<polyline points="{pts}" fill="none" stroke="var(--fg)" stroke-width="2"/>' +
        "".join(f'<circle cx="{cx(k):.1f}" cy="{cy(v):.1f}" r="3.5" fill="var({"--bad" if day_net[order[k]]<0 else "--ok"})">'
                f'<title>{order[k]}: running total ${v:.2f}</title></circle>' for k, v in enumerate(cum)) +
        f'<text x="{cx(len(cum)-1):.1f}" y="{cy(cum[-1])-8:.1f}" class="lbl" text-anchor="end">${cum[-1]:.2f}</text>'
        f'<text x="{PL}" y="{CH-8}" class="tick">{order[0]}</text><text x="{W-10}" y="{CH-8}" class="tick" text-anchor="end">{order[-1]}</text></svg>')

# ---------- money bridge ----------
c = N["costs"]
steps = [("Raw price movement (gross)", c["gross_usd"]), ("Spread paid", -c["spread_usd"]),
         ("Slippage", -c["slip_usd"]), ("Commission", -c["commission_usd"]), ("Swap", 0.0)]
BW2, BH2 = 760, 230
top = c["gross_usd"] * 1.08
by = lambda v: 14 + (BH2 - 54) * (top - v) / top
bridge = [f'<svg viewBox="0 0 {BW2} {BH2}" role="img" aria-label="From gross to net profit">']
level, slot = 0.0, (BW2 - 40) / (len(steps) + 1)
for k, (lab, v) in enumerate(steps):
    a, b2 = (level, level + v) if v >= 0 else (level + v, level)
    x0 = 30 + k * slot
    bridge.append(f'<rect x="{x0:.1f}" y="{by(b2):.1f}" width="{slot*0.6:.1f}" height="{max(1.5, by(a)-by(b2)):.1f}" '
                  f'fill="var({"--ok" if v >= 0 else "--bad"})"/><text x="{x0+slot*0.3:.1f}" y="{by(b2)-5:.1f}" class="lbl" '
                  f'text-anchor="middle">{v:+.2f}</text><text x="{x0+slot*0.3:.1f}" y="{BH2-24}" class="tick" text-anchor="middle">'
                  f'{escape(lab.split(" (")[0])}</text>')
    level += v
x0 = 30 + len(steps) * slot
bridge.append(f'<rect x="{x0:.1f}" y="{by(level):.1f}" width="{slot*0.6:.1f}" height="{by(0)-by(level):.1f}" fill="var(--fg)"/>'
              f'<text x="{x0+slot*0.3:.1f}" y="{by(level)-5:.1f}" class="lbl" text-anchor="middle">${level:.2f}</text>'
              f'<text x="{x0+slot*0.3:.1f}" y="{BH2-24}" class="tick" text-anchor="middle">Net profit</text></svg>')
bridge = "".join(bridge)

# ---------- dependence bars ----------
pick = ["Standard costs, CLOCK-CORRECTED (v4 BASE)", "Doubled spreads and slippage (v4)",
        "Exclude 2024-06-12", "Exclude 2024-11-07", "Exclude both", "Doubled costs AND exclude both"]
rob = {r["scenario"]: r for r in ROB}
dep = ""
mxr = max(float(rob[p]["net_usd"]) for p in pick)
for p in pick:
    r = rob[p]; v = float(r["net_usd"])
    dep += (f'<div class="drow"><div class="dlab">{escape(p.replace(", CLOCK-CORRECTED (v4 BASE)", "").replace(" (v4)", ""))}</div>'
            f'<div class="dbar"><span style="width:{100*v/mxr:.1f}%"></span></div><div class="dval">${v:.2f}<small> · 2024 '
            f'${float(r["net_2024"]):.2f} · day-t {r["day_level_t"]}</small></div></div>')

# ---------- per-day table ----------
trs = ""
for d in order:
    cells = "".join(f"<td>{float(days[d][s]['net_usd']):+.2f}</td>" for s in SYMS)
    trs += (f'<tr><td>{d}</td>{cells}<td><b>{day_net[d]:+.2f}</b></td><td>{days[d]["AUDUSD"]["entry_new_york"][11:]} → '
            f'{days[d]["AUDUSD"]["exit_new_york"][11:]} NY</td><td class="note">{escape(NOTES.get(d, ""))}</td></tr>')
st = N["stats"]; ns = N_OLD["notional_summary"]

html = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>S011 Profit Explained (Corrected)</title>
<style>
:root{{--bg:#fbfaf7;--fg:#1d1d1b;--muted:#66655f;--card:#fff;--line:#e4e2dc;--ok:#1f7a4d;--bad:#b23a3a;--warn:#9a6400;
--a:#2f6db5;--n:#3a8f99;--e:#c2552d;--g:#7b4fb0}}
@media (prefers-color-scheme:dark){{:root:not([data-theme="light"]){{--bg:#161615;--fg:#ecebe6;--muted:#a3a29c;--card:#1f1f1d;--line:#34332f;
--ok:#5cc48d;--bad:#e57373;--warn:#e0b04d;--a:#6fa3e0;--n:#6cc3cc;--e:#e58a63;--g:#b08ae0}}}}
:root[data-theme="dark"]{{--bg:#161615;--fg:#ecebe6;--muted:#a3a29c;--card:#1f1f1d;--line:#34332f;--ok:#5cc48d;--bad:#e57373;--warn:#e0b04d;
--a:#6fa3e0;--n:#6cc3cc;--e:#e58a63;--g:#b08ae0}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--fg);font:16px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif}}
main{{max-width:860px;margin:0 auto;padding:28px 16px 72px}}h1{{font-size:1.6rem;margin:0 0 6px}}h2{{font-size:1.15rem;margin:0 0 8px}}
.lead{{color:var(--muted);margin:0 0 18px}}.card{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:18px;margin:18px 0}}
.verdict{{border-left:5px solid var(--warn)}}.big{{font-size:1.35rem;font-weight:700;color:var(--warn);letter-spacing:.02em}}
svg{{width:100%;height:auto;display:block}}.grid{{stroke:var(--line)}}.zero{{stroke:var(--muted);stroke-width:1.2}}
.tick{{fill:var(--muted);font-size:11px}}.lbl{{fill:var(--fg);font-size:11px;font-weight:600}}
.legend{{display:flex;gap:14px;flex-wrap:wrap;font-size:.85rem;color:var(--muted)}}.legend i{{display:inline-block;width:12px;height:12px;border-radius:2px;margin-right:5px;vertical-align:-1px}}
.tw{{overflow-x:auto}}table{{border-collapse:collapse;width:100%;font-size:.85rem;font-variant-numeric:tabular-nums}}
th,td{{padding:6px 8px;border-bottom:1px solid var(--line);text-align:right;white-space:nowrap}}th:first-child,td:first-child{{text-align:left}}
td.note{{white-space:normal;text-align:left;color:var(--muted);min-width:220px}}
.drow{{display:grid;grid-template-columns:minmax(120px,1.4fr) 2fr minmax(150px,1.2fr);gap:10px;align-items:center;margin:8px 0;font-size:.9rem}}
.dbar{{background:var(--line);border-radius:4px;height:14px;overflow:hidden}}.dbar span{{display:block;height:100%;background:var(--a)}}
.dval small{{color:var(--muted)}}ul.check{{list-style:none;padding:0;margin:0}}ul.check li{{padding:6px 0;border-bottom:1px solid var(--line)}}
.x{{color:var(--bad);font-weight:700}}.w{{color:var(--warn);font-weight:700}}.v{{color:var(--ok);font-weight:700}}
.timeline{{display:flex;gap:0;margin:10px 0;font-size:.85rem}}.timeline div{{flex:1;padding:8px;border:1px solid var(--line);background:var(--bg)}}
@media (max-width:560px){{.drow{{grid-template-columns:1fr}}.timeline{{flex-direction:column}}}}
</style></head><body><main>
<h1>S011: where every dollar came from (clock-corrected)</h1>
<p class="lead">A plain-English look at the "FOMC-day short-dollar" research strategy. Historical development test
2023-2024 only, simulated at 0.01 lot (the smallest size) per currency on a $5,000 paper account. No real money was traded.</p>

<section class="card verdict"><div class="big">Verdict: RESEARCH ONLY</div>
<p>The idea made money in the historical test, but not enough evidence to trust it, and it breaks this project's own
size limits even at the smallest trade size. It stays a documented research finding, not a strategy to trade or submit as a candidate.</p></section>

<section class="card"><h2>What changed in this corrected version</h2>
<p>An independent reviewer found a timing bug. On 20 March 2024 one 15-minute candle (05:00 broker time) is missing from the data.
The old simulator counted candles to decide when to close, so on that day it closed <b>15 minutes too late</b> (2:15 pm New York, after the
announcement). The corrected simulator uses the clock: it always closes at the 2:00 pm announcement time, whatever candles are missing.</p>
<p>Effect: total profit ${N["funded_news"]["original_v2"]["net"]:.2f} becomes <b>${N["funded_news"]["v4"]["net"]:.2f}</b>; winning days 11 become <b>10</b> of 16;
20 March 2024 goes from +$2.46 to <b>${N["day_net"]["2024-03-20"]:+.2f}</b>. Nothing else changed.</p></section>
<section class="card"><h2>What the strategy does</h2>
<p>Eight times a year the US central bank (the FOMC) announces its interest-rate decision at 2:00 pm New York time. Research by
Mueller, Tahbaz-Salehi &amp; Vedolin (2017) found that the US dollar tends to <b>weaken in the hours before</b> these announcements,
possibly because banks want to be paid for carrying the uncertainty. S011 tries to capture that:</p>
<div class="timeline"><div><b>Day before, 6 pm NY</b><br>(01:00 broker time)<br>Buy AUD, NZD, EUR and GBP against the dollar</div>
<div><b>During the day</b><br>Hold all four. Wide safety stop and target, rarely hit</div><div><b>2:00 pm NY</b><br>Close everything at the announcement minute</div></div>
<p class="lead">All 16 announcement dates were published by the Federal Reserve 7-19 months in advance, so the strategy used no hindsight.</p></section>

<section class="card"><h2>From raw price movement to profit</h2>
<p>Across all 64 trades, prices moved in the strategy's favour by <b>${c["gross_usd"]:.2f}</b>. Trading costs took a little of that:</p>
{bridge}
<p class="lead">Costs are small here because each trade aimed at a large move. They are estimates, not a real broker's bill. No overnight swap
applies: every trade closed the same day.</p></section>

<section class="card"><h2>Profit on each FOMC day</h2>
<div class="legend"><span><i style="background:var(--a)"></i>AUDUSD</span><span><i style="background:var(--n)"></i>NZDUSD</span>
<span><i style="background:var(--e)"></i>EURUSD</span><span><i style="background:var(--g)"></i>GBPUSD</span></div>
{bars}
<p class="lead">Each bar is one FOMC day; the coloured pieces are the four currencies; the number is that day's total. Hover a piece for its value.
11 of 16 days made money. <b>Two days (12 Jun 2024 and 7 Nov 2024) made ${day_net["2024-06-12"]+day_net["2024-11-07"]:.2f}, more than half of the
${sum(day_net.values()):.2f} total.</b></p></section>

<section class="card"><h2>The running total</h2>{line}
<p class="lead">Green dots are winning days, red dots losing days. The worst moment for the whole four-position account was a floating loss of about
${-N["worst_floating"][1]:.2f} (on 26 Jul 2023), 0.3% of $5,000.</p></section>

<section class="card"><h2>How much depends on a few days?</h2>{dep}
<p class="lead">The total stays positive in every check, but without the two big days 2024 earns almost nothing (${float(rob["Exclude both"]["net_2024"]):.2f}).
"Day-t" measures how convincing the result is: above about 3.2 would be convincing after counting all the ideas tested in this project.</p></section>

<section class="card"><h2>Every trade, day by day (net $ after costs)</h2><div class="tw"><table>
<thead><tr><th>FOMC day</th><th>AUD</th><th>NZD</th><th>EUR</th><th>GBP</th><th>Day total</th><th>Held (New York time)</th><th>What happened</th></tr></thead>
<tbody>{trs}</tbody></table></div>
<p class="lead">The full ledger with UTC, New York and broker timestamps, prices, every cost and the old-vs-corrected exit is in <code>outputs/v4/S011_CORRECTED_EVENT_LEDGER_V4.csv</code>.</p></section>

<section class="card"><h2>Why it is "research only"</h2><ul class="check">
<li><span class="x">✗</span> <b>Too big for the project's $1,000 exposure limit.</b> Four positions at the smallest size add up to about ${ns["agg_001_range"][0]:,.0f}-${ns["agg_001_range"][1]:,.0f} of currency at once, and EURUSD or GBPUSD alone already exceeds $1,000.</li>
<li><span class="x">✗</span> <b>The larger 0.04-lot size</b> would risk more than the $12.50-per-trade budget on all 64 trades.</li>
<li><span class="x">✗</span> <b>Not enough evidence.</b> Only 16 independent days. After the clock correction the chance of a result this good by luck is about {st["p_two_sided"]*100:.1f}%, above even the usual 5% bar, and far above the 0.14% bar that applies because this project has tested 36 configurations.</li>
<li><span class="w">!</span> <b>Prop-firm rules (FundedNext Stellar Lite).</b> It opens inside their 00:00-02:00 settlement window, holds four trades in the same direction, and closes exactly at a high-impact news time. In a funded account, profit on trades closed within 5 minutes of the statement counts at 40%: 41 of 44 winning trades, cutting ${N["funded_news"]["v4"]["net"]:.2f} to about ${N["funded_news"]["v4"]["funded_net_if_fomc_listed"]:.2f} (if FOMC is on their list, which is unconfirmed).</li>
<li><span class="v">✓</span> No hindsight: dates were public in advance, and the test used only information available at each decision.</li>
<li><span class="v">✓</span> Matches published research in direction and timing, and survives doubled costs.</li></ul></section>

<p class="lead">Generated from <code>outputs/s011_audit/audit_numbers.json</code>, <code>S011_COMPLETE_EVENT_LEDGER.csv</code> and
<code>S011_ROBUSTNESS_RESULTS_V4.csv</code> (outputs/v4) by <code>src/make_s011_dashboard_v4.py</code>, engine v4 clock exits. Model: claude-opus-5-5. Internal M15 bar simulation; not tick data; costs are assumptions.</p>
</main></body></html>"""
with open(os.path.join(OUT, "v4", "S011_BEGINNER_VISUAL_DASHBOARD_V4.html"), "w", encoding="utf-8") as f:
    f.write(html)
print("dashboard written", len(html))
