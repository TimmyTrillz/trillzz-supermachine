"""Build outputs/v6/V6_ACCOUNTING_DASHBOARD.html (offline, self-contained) from outputs/v6 files."""
import csv
import os
import sys
from html import escape

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fxlab.data import ROOT

V6 = os.path.join(ROOT, "outputs", "v6")
M = list(csv.DictReader(open(os.path.join(V6, "V6_METRICS_BY_STRATEGY.csv"))))
CH = list(csv.DictReader(open(os.path.join(V6, "V6_CHANGED_TRADES.csv"))))
EX = list(csv.DictReader(open(os.path.join(V6, "S011_EXIT_SENSITIVITY_EXPLORATORY.csv"))))
get = lambda sid, var: next(r for r in M if r["strategy_id"] == sid and r["engine_variant"].startswith(var))
ids = sorted({r["strategy_id"] for r in M})
f2 = lambda x: f"{float(x):+.2f}" if x not in ("", None) else "-"

# bars: v4 total vs v6 realised per strategy
W, H, PL = 760, 26 * len(ids) + 30, 70
vals = [float(get(s, "v4")["realised_usd"]) for s in ids] + [float(get(s, "v6_BASE_failclosed")["realised_usd"]) for s in ids]
lo, hi = min(vals + [0]) * 1.08, max(vals + [0]) * 1.15
x = lambda v: PL + (W - PL - 60) * (v - lo) / (hi - lo)
svg = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Total dollars per strategy: engine v4 versus v6 realised">']
svg.append(f'<line x1="{x(0):.1f}" x2="{x(0):.1f}" y1="10" y2="{H-14}" class="zero"/>')
for k, s in enumerate(ids):
    y0 = 14 + k * 26
    for j, (var, cls) in enumerate((("v4", "a"), ("v6_BASE_failclosed", "b"))):
        v = float(get(s, var)["realised_usd"])
        x1, x2 = sorted((x(0), x(v)))
        svg.append(f'<rect x="{x1:.1f}" y="{y0 + j*10:.1f}" width="{max(1, x2-x1):.1f}" height="9" class="{cls}"><title>{s} {var}: ${v:+.2f}</title></rect>')
    svg.append(f'<text x="{PL-8}" y="{y0+13}" class="tick" text-anchor="end">{s}</text>')
svg.append("</svg>")
bars = "".join(svg)

rows = ""
for s in ids:
    a, b, gd, sw = get(s, "v4"), get(s, "v6_BASE_failclosed"), get(s, "v6_BASE_failclosed_GUARD"), get(s, "v6_BASE_failclosed_SWAP")
    changed = abs(float(a["realised_usd"]) - float(b["realised_usd"])) > 1e-6
    rows += (f'<tr class="{"chg" if changed else ""}"><td>{s}</td><td>{f2(a["realised_usd"])}</td><td><b>{f2(b["realised_usd"])}</b></td>'
             f'<td>{b["open_at_data_end (v4: unresolved scored)"]}</td><td>{float(b["win_rate_pct"]):.1f}%</td><td>{float(b["profit_factor"] or 0):.2f}</td>'
             f'<td>{f2(sw["realised_usd"])}</td><td>{f2(gd["realised_usd"])} <small>({gd["closed_trades_scored"]} trades)</small></td></tr>')
ch_rows = "".join(f'<tr><td>{r["strategy_id"]}</td><td>{r["symbol"]} {r["side"]}</td><td>{r["signal_bar_open"]}</td><td>{f2(r["v4_scored_usd"])} realised</td>'
                  f'<td>open, {f2(r["v6_unrealised_usd"])} unrealised</td><td>{r["v6_exit_deadline_broker"]}</td></tr>' for r in CH)
ex_rows = "".join(f'<tr class="{"frz" if r["status"]=="FROZEN RULE" else ""}"><td>{r["exit_time"]}</td><td>{f2(r["realised_usd"])}</td><td>{r["day_level_t"]}</td>'
                  f'<td>{r["p_two_sided_unadjusted"]}</td><td>{escape(r["status"])}</td></tr>' for r in EX if r["cost"] == "BASE")

html = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Engine v6 Accounting Fix</title>
<style>
:root{{--bg:#fbfaf7;--fg:#1d1d1b;--muted:#66655f;--card:#fff;--line:#e4e2dc;--a:#8a8984;--b:#2f6db5;--chg:#fff4e0;--frz:#eaf2fb;--warn:#9a6400}}
@media (prefers-color-scheme:dark){{:root:not([data-theme="light"]){{--bg:#161615;--fg:#ecebe6;--muted:#a3a29c;--card:#1f1f1d;--line:#34332f;--a:#8f8e88;--b:#6fa3e0;--chg:#3a2f1a;--frz:#1d2a3a;--warn:#e0b04d}}}}
:root[data-theme="dark"]{{--bg:#161615;--fg:#ecebe6;--muted:#a3a29c;--card:#1f1f1d;--line:#34332f;--a:#8f8e88;--b:#6fa3e0;--chg:#3a2f1a;--frz:#1d2a3a;--warn:#e0b04d}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--fg);font:16px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif}}
main{{max-width:860px;margin:0 auto;padding:28px 16px 72px}}h1{{font-size:1.55rem;margin:0 0 6px}}h2{{font-size:1.12rem;margin:0 0 8px}}
.lead{{color:var(--muted)}}.card{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:18px;margin:18px 0}}
svg{{width:100%;height:auto;display:block}}.zero{{stroke:var(--muted)}}.tick{{fill:var(--muted);font-size:11px}}.a{{fill:var(--a)}}.b{{fill:var(--b)}}
.legend{{display:flex;gap:14px;font-size:.85rem;color:var(--muted)}}.legend i{{display:inline-block;width:12px;height:12px;margin-right:5px;vertical-align:-1px}}
.tw{{overflow-x:auto}}table{{border-collapse:collapse;width:100%;font-size:.86rem;font-variant-numeric:tabular-nums}}th,td{{padding:6px 8px;border-bottom:1px solid var(--line);text-align:right;white-space:nowrap}}
th:first-child,td:first-child{{text-align:left}}tr.chg td{{background:var(--chg)}}tr.frz td{{background:var(--frz)}}small{{color:var(--muted)}}
.two{{display:grid;grid-template-columns:1fr 1fr;gap:14px}}.box{{border:1px solid var(--line);border-radius:10px;padding:12px}}
@media (max-width:600px){{.two{{grid-template-columns:1fr}}}}
</style></head><body><main>
<h1>Engine v6: counting only finished trades</h1>
<p class="lead">An independent referee found that the simulator counted a few trades as finished when the data simply ran out. This page explains the fix and what changed. No real money was traded.</p>

<section class="card"><h2>The problem, in plain English</h2>
<p>Our historical data ends on <b>31 December 2024</b>. Five trades opened in the last days of December were planned to close in early January 2025,
which is in the protected period we are not allowed to look at. The old simulator (v4) "closed" them at the last December price and counted the result
as profit, <b>+$23.31</b> in total. That money was never actually earned: the trades were still open.</p>
<div class="two"><div class="box"><b>Before (v4)</b><br>Open trade at data end gives a fake exit at the last candle, counted as a real win or loss.</div>
<div class="box"><b>After (v6)</b><br>Open trade at data end stays <b>open</b>. Its paper value is shown separately as "unrealised" and is never mixed into win rate, profit factor or profit.</div></div></section>

<section class="card"><h2>The five affected trades</h2><div class="tw"><table>
<thead><tr><th>Strategy</th><th>Trade</th><th>Signal</th><th>v4 counted</th><th>v6 shows</th><th>Planned close</th></tr></thead><tbody>{ch_rows}</tbody></table></div></section>

<section class="card"><h2>Every strategy: old total vs corrected realised profit</h2>
<div class="legend"><span><i style="background:var(--a)"></i>v4 total (as published)</span><span><i style="background:var(--b)"></i>v6 realised (finished trades only)</span></div>
{bars}
<div class="tw"><table><thead><tr><th>ID</th><th>v4 $</th><th>v6 realised $</th><th>Open at data end</th><th>Win rate</th><th>Profit factor</th><th>v6 + swap $</th><th>v6 with $1,000 / $12.50 guard</th></tr></thead>
<tbody>{rows}</tbody></table></div>
<p class="lead">Highlighted rows changed (S001, S008). No strategy's pass/fail decision changed: every one was already rejected or research-only.
The <b>guard</b> column shows what happens when the project's own limits ($12.50 risk per trade, $1,000 total position size) are enforced by the account,
not the strategy: most EUR and GBP trades are refused outright because one 0.01-lot position is already about $1,100-1,300.
Those guarded numbers are side effects of the limits, not new strategies.</p></section>

<section class="card"><h2>Other safety rules added</h2><ul>
<li><b>Late entries fail closed:</b> if the price needed to enter at the planned time is missing, the trade is skipped instead of entering later. (No frozen strategy was affected.)</li>
<li><b>Missing price at a scheduled news deadline:</b> the trade is flagged "unresolved" rather than closed at a price after the news. (Not triggered in the data.)</li>
<li><b>Simulated reports are not prop-firm enforcement:</b> drawdown figures are labelled as simulations; no funded-account rule is claimed to be enforced.</li></ul></section>

<section class="card"><h2>S011 exit-time check: exploratory, not a choice</h2><div class="tw"><table>
<thead><tr><th>Exit (New York)</th><th>Profit $</th><th>Day-level t</th><th>p (unadjusted)</th><th>Status</th></tr></thead><tbody>{ex_rows}</tbody></table></div>
<p class="lead">Closing a little earlier gives similar results. Picking the best-looking time after the fact would be cheating, so the frozen 2:00 pm rule stays,
and S011 stays <b>research only</b>: it breaks the $1,000 size limit and the evidence is not statistically reliable.</p></section>

<section class="card"><h2>Liquidity-shock idea</h2>
<p>Already tested properly in batch 3 (registered and sealed before any results). It failed all five checks and was <b>rejected</b>. Its 10 trades are
identical under v6. It was not re-registered, because the results have already been seen.</p></section>
<p class="lead">Generated by <code>src/make_v6_dashboard.py</code> from <code>outputs/v6/</code>. Engine v6.0. Model: claude-opus-5-5.</p>
</main></body></html>"""
open(os.path.join(V6, "V6_ACCOUNTING_DASHBOARD.html"), "w", encoding="utf-8").write(html)
print("dashboard written", len(html))
