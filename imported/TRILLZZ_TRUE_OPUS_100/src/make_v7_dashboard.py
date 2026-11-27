"""Build outputs/v7/V7_PORTFOLIO_DASHBOARD.html (offline, self-contained)."""
import csv
import json
import os
import sys
from html import escape

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fxlab.data import ROOT

OUT = os.path.join(ROOT, "outputs")
G = list(csv.DictReader(open(os.path.join(OUT, "V6_GUARDED_RESULTS.csv"))))
A1 = {r["strategy_id"]: r for r in csv.DictReader(open(os.path.join(OUT, "v7", "V7A_INCOMPLETE_BASKET_AMENDMENT.csv")))}
FE = json.load(open(os.path.join(OUT, "v7", "feasibility_numbers.json")))
FT = list(csv.DictReader(open(os.path.join(OUT, "v7", "FEASIBILITY_TABLE.csv"))))
f = lambda x: f"{float(x):+.2f}"

W, PL, RH = 760, 70, 26
H = RH * len(G) + 24
vals = [float(r["ORIGINAL_realised_usd_v6"]) for r in G] + [float(r["V7_COMPLIANT_realised_usd"]) for r in G]
lo, hi = min(vals) * 1.08, max(vals) * 1.2
x = lambda v: PL + (W - PL - 20) * (v - lo) / (hi - lo)
svg = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Original vs risk-compliant realised dollars per strategy">',
       f'<line x1="{x(0):.1f}" x2="{x(0):.1f}" y1="6" y2="{H-6}" class="zero"/>']
for k, r in enumerate(G):
    y0 = 10 + k * RH
    for j, (col, cls) in enumerate((("ORIGINAL_realised_usd_v6", "o"), ("V7_COMPLIANT_realised_usd", "c"))):
        v = float(r[col]); a, b = sorted((x(0), x(v)))
        svg.append(f'<rect x="{a:.1f}" y="{y0+j*10:.1f}" width="{max(1.5,b-a):.1f}" height="9" class="{cls}"><title>{r["strategy_id"]}: ${v:+.2f}</title></rect>')
    svg.append(f'<text x="{PL-8}" y="{y0+13}" class="tick" text-anchor="end">{r["strategy_id"]}</text>')
svg.append("</svg>")
rows = ""
for r in G:
    sid = r["strategy_id"]
    v7 = f(r["V7_COMPLIANT_realised_usd"])
    if sid == "S008":
        v7 += f' <small>(artifact; A1: {f(A1["S008"]["v7a_compliant_realised_usd"])})</small>'
    rej = json.loads(r["V7_blocked_by_reason"])
    top = max(rej, key=rej.get).replace("REJECTED_", "").replace("_", " ").lower() if rej else "-"
    t = r["V7_trade_t_stat"] or "-"
    rows += (f'<tr><td>{sid}</td><td>{"basket" if r["execution_policy"]=="ALL_OR_NONE" else "separate"}</td><td>{f(r["ORIGINAL_realised_usd_v6"])}</td>'
             f'<td>{v7}</td><td>{r["V7_COMPLIANT_closed_trades"]}</td><td>{r["V7_blocked_orders_total"]} <small>({escape(top)})</small></td>'
             f'<td>{r["ORIGINAL_open_at_end"]} / {r["V7_open_at_end"]}</td><td>{r["V7_closed_trades_per_year"]}</td><td>{t}</td>'
             f'<td>{escape(r["V7_years_to_400_target_at_observed_rate"]).replace("never (realised &lt;= 0)", "never")}</td></tr>')
ft = "".join(f'<tr><td>{r["holding_horizon"]}</td><td>{r["assumed_trades_per_year (one position at a time)"]}</td><td>{r["sd_of_horizon_return_pips"]}</td>'
             f'<td>{r["cost_as_pct_of_sd"]}</td><td>{r["net_edge_needed_per_trade_for_400_in_12m"]}</td><td><b>{r["implied_annual_sharpe_needed"]}</b></td></tr>'
             for r in FT if r["pair"] == "AUDUSD")
aud = FE["AUDUSD"]

html = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Risk-Compliant Portfolio View</title>
<style>
:root{{--bg:#fbfaf7;--fg:#1d1d1b;--muted:#66655f;--card:#fff;--line:#e4e2dc;--o:#8a8984;--c:#2f6db5;--bad:#b23a3a;--warn:#9a6400}}
@media (prefers-color-scheme:dark){{:root:not([data-theme="light"]){{--bg:#161615;--fg:#ecebe6;--muted:#a3a29c;--card:#1f1f1d;--line:#34332f;--o:#8f8e88;--c:#6fa3e0;--bad:#e57373;--warn:#e0b04d}}}}
:root[data-theme="dark"]{{--bg:#161615;--fg:#ecebe6;--muted:#a3a29c;--card:#1f1f1d;--line:#34332f;--o:#8f8e88;--c:#6fa3e0;--bad:#e57373;--warn:#e0b04d}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--fg);font:16px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif}}
main{{max-width:880px;margin:0 auto;padding:28px 16px 72px}}h1{{font-size:1.55rem;margin:0 0 6px}}h2{{font-size:1.12rem;margin:0 0 8px}}.lead{{color:var(--muted)}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:18px;margin:18px 0}}.key{{border-left:5px solid var(--warn)}}
svg{{width:100%;height:auto;display:block}}.zero{{stroke:var(--muted)}}.tick{{fill:var(--muted);font-size:11px}}.o{{fill:var(--o)}}.c{{fill:var(--c)}}
.legend{{display:flex;gap:14px;font-size:.85rem;color:var(--muted);flex-wrap:wrap}}.legend i{{display:inline-block;width:12px;height:12px;margin-right:5px;vertical-align:-1px}}
.tw{{overflow-x:auto}}table{{border-collapse:collapse;width:100%;font-size:.85rem;font-variant-numeric:tabular-nums}}th,td{{padding:6px 8px;border-bottom:1px solid var(--line);text-align:right;white-space:nowrap}}
th:first-child,td:first-child,td:nth-child(2){{text-align:left}}small{{color:var(--muted)}}
.stat{{display:flex;gap:12px;flex-wrap:wrap}}.stat div{{flex:1;min-width:150px;border:1px solid var(--line);border-radius:10px;padding:10px}}.stat b{{display:block;font-size:1.3rem}}
</style></head><body><main>
<h1>What the strategies look like inside the real risk limits</h1>
<p class="lead">The project's own rules: a $5,000 account, at most $1,000 of currency held at once, at most $12.50 at risk per trade (including costs and a gap allowance),
and a minimum trade size of 0.01 lot. This page compares each strategy as originally tested with what survives those rules. 2023-2024 development data only; no real trading.</p>

<section class="card key"><h2>The short version</h2><div class="stat">
<div><b>0</b>strategies profitable inside the limits</div>
<div><b>Only 1</b>AUDUSD or NZDUSD position can be open at a time</div>
<div><b>${aud['annual_usd_vol_full_time_0.01lot']:.0f}/yr</b>typical swing of that position</div>
<div><b>~6 years</b>to an 8% target, even with a strong strategy</div></div></section>

<section class="card"><h2>Original result vs risk-compliant result</h2>
<div class="legend"><span><i style="background:var(--o)"></i>original (no size limits)</span><span><i style="background:var(--c)"></i>inside the limits (engine v7)</span></div>
{"".join(svg)}
<div class="tw"><table><thead><tr><th>ID</th><th>Type</th><th>Original $</th><th>Inside limits $</th><th>Trades kept</th><th>Orders blocked (main reason)</th>
<th>Unresolved at data end (orig / kept)</th><th>Trades / yr</th><th>Confidence (t)</th><th>Years to $400</th></tr></thead><tbody>{rows}</tbody></table></div>
<p class="lead"><b>Basket</b> strategies need all their legs at once (e.g. S011 buys four currencies together). If the whole basket does not fit the $1,000 limit,
none of it is traded; it is never quietly shrunk to one leg. <b>Confidence (t)</b>: values between -2 and +2 mean the result is indistinguishable from luck.
<b>Unresolved</b> trades were still open when the data ended; their paper value is never counted as profit.</p></section>

<section class="card"><h2>Two problems this audit found</h2>
<p><b>1. S011 was quietly turned into a different strategy.</b> The previous safety check (v6) let in only the first currency alphabetically (AUDUSD), producing +$24.05.
That is not S011; it is a side effect of the safety check. The corrected check (v7) rejects the four-currency basket on every date.</p>
<p><b>2. S008's saved trade list was incomplete since the first batch.</b> S008 is meant to buy one currency and sell another every week, but in 42 of 82 weeks
only one side was saved. Its earlier results mixed real pair trades with one-sided bets. The 3 trades that slipped through the new limits were all such leftovers.</p></section>

<section class="card"><h2>Why reaching a funded-account target is unrealistic under these limits</h2>
<p>An 8% target on $5,000 is $400, which is 4,000 pips at 0.01 lot. Even a position held every single day only moves about ${aud['annual_usd_vol_full_time_0.01lot']:.0f} a year.</p>
<div class="tw"><table><thead><tr><th>Hold time (AUDUSD)</th><th>Trades/yr</th><th>Typical move (pips)</th><th>Cost vs move</th><th>Edge needed per trade</th><th>Sharpe needed for 1 year</th></tr></thead><tbody>{ft}</tbody></table></div>
<p class="lead">Good real-world strategies have a Sharpe ratio around 0.5-1. Short holds are eaten by costs; long holds need far more data to prove.
Changing the limits is a decision for the project owner. They have not been changed.</p></section>

<section class="card"><h2>What could be researched next</h2>
<p>The best-supported currency ideas (interest-rate carry, commodity prices, global risk appetite) all need public data that is not in this workspace
(central-bank rates, broker swap rates, commodity and stock-market series). Downloading it would need your approval. Further price-pattern tweaks are not recommended.</p></section>
<p class="lead">Generated by <code>src/make_v7_dashboard.py</code>. Engine v7 (portfolio layer over v6). Model: claude-opus-5-5.</p>
</main></body></html>"""
open(os.path.join(OUT, "v7", "V7_PORTFOLIO_DASHBOARD.html"), "w", encoding="utf-8").write(html)
print("dashboard written", len(html))
