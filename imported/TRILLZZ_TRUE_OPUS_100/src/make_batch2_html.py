"""Build outputs/BATCH2_EQUITY_CURVES.html: offline, self-contained (inline SVG, no external scripts or fonts).

Reads outputs/batches/batch2_results.json only.
"""
import json
import os
import sys
from html import escape

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fxlab.data import ROOT

R = json.load(open(os.path.join(ROOT, "outputs", "batches", "batch2_results.json")))
W, H, PL, PR, PT, PB = 760, 230, 56, 16, 14, 28


def chart(series_list, title):
    """series_list: [(label, css_var, [(iso_date, equity)])]"""
    allv = [v for _, _, s in series_list for _, v in s] + [5000.0]
    lo, hi = min(allv), max(allv)
    pad = max((hi - lo) * 0.08, 5)
    lo, hi = lo - pad, hi + pad
    n = max(len(s) for _, _, s in series_list)
    x = lambda k: PL + (W - PL - PR) * k / max(n - 1, 1)
    y = lambda v: PT + (H - PT - PB) * (hi - v) / (hi - lo)
    parts = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{escape(title)}">']
    for k in range(5):
        v = lo + (hi - lo) * k / 4
        parts.append(f'<line x1="{PL}" x2="{W-PR}" y1="{y(v):.1f}" y2="{y(v):.1f}" class="grid"/>'
                     f'<text x="{PL-6}" y="{y(v)+4:.1f}" class="tick" text-anchor="end">${v:,.0f}</text>')
    parts.append(f'<line x1="{PL}" x2="{W-PR}" y1="{y(5000):.1f}" y2="{y(5000):.1f}" class="base"/>')
    s0 = series_list[0][2]
    for k, (d, _) in enumerate(s0):
        if d.endswith("-01-02") or d.endswith("-01-01") or (d[5:7] in ("04", "07", "10") and d[8:10] <= "03"
                                                            and (k == 0 or s0[k-1][0][5:7] != d[5:7])):
            parts.append(f'<text x="{x(k):.1f}" y="{H-8}" class="tick" text-anchor="middle">{d[:7]}</text>')
    for label, var, s in series_list:
        pts = " ".join(f"{x(k):.1f},{y(v):.1f}" for k, (_, v) in enumerate(s))
        parts.append(f'<polyline points="{pts}" fill="none" stroke="var({var})" stroke-width="1.8"/>')
    parts.append("</svg>")
    leg = "".join(f'<span class="key"><i style="background:var({v})"></i>{escape(l)}</span>' for l, v, _ in series_list)
    return f'<figure><figcaption>{escape(title)}</figcaption>{"".join(parts)}<div class="legend">{leg}</div></figure>'


cards = []
for sid, r in R["results"].items():
    sp = r["spec"]
    if r.get("status"):
        cards.append(f'<section class="card blocked"><h2>{sid} · {escape(sp["name"])}</h2><p class="tag">BLOCKED_DATA</p>'
                     f'<p>{escape(sp["blocker"])}</p></section>')
        continue
    b, s, z = r["BASE"], r["STRESS"], r["ZERO_DIAGNOSTIC"]
    ff = b["funded_feasibility_0.5pct"]
    dec = r["decision"]
    cls = "ok" if dec == "CANDIDATE" else ("warn" if dec == "WATCHLIST" else "bad")
    rows = "".join(
        f"<tr><td>{nm}</td><td>{a['ALL']['n']}</td><td>{a['2023']['net_usd']:+.2f}</td><td>{a['2024']['net_usd']:+.2f}</td>"
        f"<td>{a['ALL']['win_pct']:.1f}%</td><td>{(a['ALL']['pf'] or 0):.2f}</td><td>{a['ALL']['gross_exp_pips']:+.2f}</td>"
        f"<td>{a['ALL']['net_exp_pips']:+.2f}</td><td>{a['ALL']['max_dd_usd']:.2f}</td></tr>"
        for nm, a in (("BASE", b), ("STRESS", s), ("ZERO (diagnostic)", z)))
    cards.append(
        f'<section class="card"><h2>{sid} · {escape(sp["name"])}</h2><p class="tag {cls}">{dec}</p>'
        f'<p class="reason">{escape(r["decision_reason"])}</p>'
        + chart([("BASE cost", "--c1", b["_series"]), ("STRESS cost", "--c2", s["_series"]),
                 ("ZERO cost (diagnostic)", "--c3", z["_series"])], f"{sid}: daily mark-to-market equity, $5,000 start, 0.01 lot")
        + '<div class="tw"><table><thead><tr><th>Cost</th><th>Trades</th><th>2023 $</th><th>2024 $</th><th>Win</th><th>PF</th>'
          '<th>Gross exp. (pips)</th><th>Net exp. (pips)</th><th>Max DD $</th></tr></thead><tbody>' + rows + "</tbody></table></div>"
        + f'<p class="small">Funded-style feasibility (hypothetical, not gated): {ff["lot_for_risk"]} lot risks 0.5% at the median '
          f'{ff["median_stop_pips"]}-pip stop; scaled max DD {ff["scaled_max_dd_pct"]:.2f}% '
          f'({"breaches" if ff["would_breach_10pct_dd"] else "within"} 10%), worst day '
          f'${ff["scaled_worst_day_usd"]:.2f} ({"breaches" if ff["would_breach_5pct_daily"] else "within"} 5%). '
          f'Random-entry percentile {r["random_baseline"]["actual_percentile"]:.0f}.</p></section>')

re_series = [(sid, f"--s{k % 6}", v["BASE"]["_series"]) for k, (sid, v) in enumerate(R["batch1_reeval_v2"].items())]
reeval_tbl = "".join(f"<tr><td>{sid}</td><td>{v['BASE']['ALL']['n']}</td><td>{v['BASE']['2023']['net_usd']:+.2f}</td>"
                     f"<td>{v['BASE']['2024']['net_usd']:+.2f}</td><td>{v['BASE']['ALL']['gross_exp_pips']:+.2f}</td>"
                     f"<td>{v['BASE']['ALL']['net_exp_pips']:+.2f}</td></tr>" for sid, v in R["batch1_reeval_v2"].items())

html = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Batch 2 Equity Curves</title>
<style>
:root{{--bg:#fbfaf7;--fg:#1d1d1b;--muted:#6b6a65;--card:#ffffff;--line:#e4e2dc;--c1:#2f6db5;--c2:#c2552d;--c3:#8a8984;
--ok:#1f7a4d;--warn:#a06a00;--bad:#b23a3a;--s0:#2f6db5;--s1:#c2552d;--s2:#1f7a4d;--s3:#7b4fb0;--s4:#a06a00;--s5:#3a8f99}}
@media (prefers-color-scheme:dark){{:root:not([data-theme="light"]){{--bg:#161615;--fg:#ecebe6;--muted:#a3a29c;--card:#1f1f1d;--line:#33322f;
--c1:#6fa3e0;--c2:#e58a63;--c3:#8f8e88;--ok:#5cc48d;--warn:#e0b04d;--bad:#e57373;--s0:#6fa3e0;--s1:#e58a63;--s2:#5cc48d;--s3:#b08ae0;--s4:#e0b04d;--s5:#6cc3cc}}}}
:root[data-theme="dark"]{{--bg:#161615;--fg:#ecebe6;--muted:#a3a29c;--card:#1f1f1d;--line:#33322f;--c1:#6fa3e0;--c2:#e58a63;--c3:#8f8e88;
--ok:#5cc48d;--warn:#e0b04d;--bad:#e57373;--s0:#6fa3e0;--s1:#e58a63;--s2:#5cc48d;--s3:#b08ae0;--s4:#e0b04d;--s5:#6cc3cc}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--fg);font:15px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif}}
main{{max-width:840px;margin:0 auto;padding:24px 16px 64px}}h1{{font-size:1.5rem;margin:0 0 4px}}h2{{font-size:1.1rem;margin:0}}
.sub,.small,.reason{{color:var(--muted)}}.small{{font-size:.85rem}}.card{{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px;margin:18px 0}}
.tag{{display:inline-block;font-weight:600;font-size:.8rem;letter-spacing:.03em;margin:6px 0;color:var(--muted)}}.tag.ok{{color:var(--ok)}}.tag.warn{{color:var(--warn)}}.tag.bad{{color:var(--bad)}}
figure{{margin:10px 0}}figcaption{{font-size:.85rem;color:var(--muted);margin-bottom:4px}}svg{{width:100%;height:auto;display:block}}
.grid{{stroke:var(--line);stroke-width:1}}.base{{stroke:var(--muted);stroke-dasharray:3 3}}.tick{{fill:var(--muted);font-size:11px}}
.legend{{display:flex;flex-wrap:wrap;gap:12px;font-size:.8rem;color:var(--muted)}}.key i{{display:inline-block;width:12px;height:3px;margin-right:5px;vertical-align:middle}}
.tw{{overflow-x:auto}}table{{border-collapse:collapse;width:100%;font-size:.85rem;font-variant-numeric:tabular-nums}}th,td{{padding:5px 8px;border-bottom:1px solid var(--line);text-align:right;white-space:nowrap}}
th:first-child,td:first-child{{text-align:left}}.note{{border-left:3px solid var(--warn);padding:8px 12px;background:var(--card)}}
</style></head><body><main>
<h1>Batch 2 equity curves</h1>
<p class="sub">Engine {R['engine']} · internal M15 development backtest (not tick-based, not the referee engine) · 0.01 lot per signal on a $5,000 paper balance ·
2023 = development, 2024 = chronological validation (not a holdout) · costs are hypotheses · generated from <code>outputs/batches/batch2_results.json</code></p>
<p class="note">S011 is the only strategy that passed the pre-registered gates. Its 64 trades come from only 16 FOMC days, and two of those
days (2024-06-12, which also had a US CPI release, and 2024-11-07, the day after the US election) provide more than half the profit. The
day-level t-stat is 2.22, below the 3.20 Bonferroni threshold. See S011_DIAGNOSTICS.md. This is not evidence of profitability.</p>
{''.join(cards)}
<section class="card"><h2>Batch 1 frozen signals re-simulated under engine v2 (information only)</h2>
<p class="reason">Batch-1 decisions (all rejected) stand. Differences from v1 come only from data-hole exits and stale-quote rejection.</p>
{chart(re_series, "Batch 1 strategies, BASE cost, daily mark-to-market equity (v2)")}
<div class="tw"><table><thead><tr><th>ID</th><th>Trades</th><th>2023 $</th><th>2024 $</th><th>Gross exp. (pips)</th><th>Net exp. (pips)</th></tr></thead><tbody>{reeval_tbl}</tbody></table></div></section>
</main></body></html>"""
with open(os.path.join(ROOT, "outputs", "BATCH2_EQUITY_CURVES.html"), "w", encoding="utf-8") as f:
    f.write(html)
print("wrote BATCH2_EQUITY_CURVES.html", len(html), "bytes")
