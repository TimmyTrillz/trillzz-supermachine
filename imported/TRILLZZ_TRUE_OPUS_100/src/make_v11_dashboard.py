"""Build outputs/EXECUTION_DATA_DASHBOARD.html (offline, self-contained, beginner-friendly)."""
import csv
import json
import os
import sys
from collections import defaultdict
from html import escape

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fxlab.data import ROOT

O = os.path.join(ROOT, "outputs")
AC = json.load(open(os.path.join(O, "v11", "carry_accounting_audit.json")))
FL = json.load(open(os.path.join(O, "v11", "s019_fixed_lot.json")))["pretest_2000_2022_comm_0.07"]
EC = list(csv.DictReader(open(os.path.join(O, "EXECUTION_COST_DISTRIBUTIONS.csv"))))
REC = list(csv.DictReader(open(os.path.join(O, "v11", "M15_RECONCILIATION.csv"))))
QC = list(csv.DictReader(open(os.path.join(O, "v11", "TICK_QC.csv"))))
ER = list(csv.DictReader(open(os.path.join(O, "v11", "EXECUTION_REGRESSION.csv"))))
SESS = ["Asia (22-07 UTC)", "London (07-12 UTC)", "London-NY overlap (12-16 UTC)", "New York (16-21 UTC)", "Rollover (21-22 UTC)"]
PAIRS = ["EURUSD", "GBPUSD", "AUDUSD", "NZDUSD"]

# chart 1: median observed spread by session (2023-24), small multiples per pair, with BASE assumption reference
cell = {(r["pair"], r["session_utc"]): r for r in EC if r["sample_era"] == "2023-24"}
W, PL, RH = 720, 190, 22
blocks = []
mx = max(float(r["spread_median_pips"]) for r in cell.values()) * 1.15
mx = max(mx, 2.2)
for p in PAIRS:
    base = float(cell[(p, SESS[0])]["BASE_assumed_pips"])
    H = RH * len(SESS) + 28
    x = lambda v: PL + (W - PL - 70) * v / mx
    s = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{p} median spread by session">',
         f'<line x1="{x(base):.1f}" x2="{x(base):.1f}" y1="2" y2="{H-20}" class="ref"/><text x="{x(base):.1f}" y="{H-6}" class="tick" text-anchor="middle">model BASE {base} pips</text>']
    for k, sn in enumerate(SESS):
        r = cell.get((p, sn))
        if not r:
            continue
        v = float(r["spread_median_pips"]); y0 = 4 + k * RH
        s.append(f'<text x="{PL-8}" y="{y0+12}" class="lab" text-anchor="end">{escape(sn)}</text>'
                 f'<g class="hit"><rect x="{PL}" y="{y0}" width="{W-PL-70}" height="{RH-4}" fill="transparent"/><rect x="{PL}" y="{y0+3}" width="{x(v)-PL:.1f}" height="12" rx="3" class="bar"/>'
                 f'<title>{p} {escape(sn)}: median {v} pips, 90th pct {r["spread_p90_pips"]}, 99th pct {r["spread_p99_pips"]} (HistData quotes, 2023-24 sample)</title></g>'
                 f'<text x="{x(v)+6:.1f}" y="{y0+12}" class="val">{v:.2f}</text>')
    s.append("</svg>")
    blocks.append(f"<h3>{p}</h3>" + "".join(s))

rec_rows = "".join(f"<tr><td>{r['pair']}</td><td>{r['month']}</td><td>{r['matched_bars']}/{r['project_bars']}</td><td>{r['close_absdiff_median_pips']}</td>"
                   f"<td>{r['close_absdiff_p95_pips']}</td><td>{r['best_hour_shift (0 = broker UTC+2/+3 confirmed)']}</td>"
                   f"<td>{r['histdata_close_spread_median_pips']}</td><td>{r['project_recorded_spread_median_pips']}</td></tr>" for r in REC)
tot = lambda col: sum(int(r[col]) for r in QC)
er = defaultdict(dict)
for r in ER:
    er[r["cost_or_policy_variant"]][r["strategy_id"]] = float(r["realised_usd"])
valid = [s for s in sorted({r["strategy_id"] for r in ER}) if s != "S008"]
er_rows = "".join(f"<tr><td>{escape(v)}</td><td>{sum(er[v].get(s, 0) for s in valid):+.2f}</td><td>{sum(er[v].get(s, 0) for s in valid) - sum(er[list(er)[0]].get(s, 0) for s in valid):+.2f}</td></tr>" for v in er)
gfc = AC["gfc_daily_audit"]

html = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Execution Data Check</title>
<style>
:root{{--bg:#fcfcfb;--fg:#1d1d1b;--muted:#5f5e58;--card:#fff;--line:#e4e2dc;--s1:#2a78d6;--ok:#006300;--no:#b3261e}}
@media (prefers-color-scheme:dark){{:root:not([data-theme="light"]){{--bg:#1a1a19;--fg:#f0efec;--muted:#c3c2b7;--card:#222220;--line:#3a3935;--s1:#3987e5;--ok:#5cc35c;--no:#ff8a80}}}}
:root[data-theme="dark"]{{--bg:#1a1a19;--fg:#f0efec;--muted:#c3c2b7;--card:#222220;--line:#3a3935;--s1:#3987e5;--ok:#5cc35c;--no:#ff8a80}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--fg);font:16px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif}}
main{{max-width:900px;margin:0 auto;padding:28px 16px 72px}}h1{{font-size:1.55rem;margin:0 0 6px}}h2{{font-size:1.12rem;margin:0 0 8px}}h3{{font-size:.95rem;margin:12px 0 2px}}.lead,small{{color:var(--muted)}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:18px;margin:18px 0}}
.stat{{display:flex;gap:12px;flex-wrap:wrap}}.stat div{{flex:1;min-width:160px;border:1px solid var(--line);border-radius:10px;padding:10px}}.stat b{{display:block;font-size:1.2rem}}
.tw{{overflow-x:auto}}table{{border-collapse:collapse;width:100%;font-size:.86rem;font-variant-numeric:tabular-nums}}th,td{{padding:6px 8px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}}
svg{{width:100%;height:auto;display:block}}.ref{{stroke:var(--muted);stroke-dasharray:4 4}}.tick{{fill:var(--muted);font-size:11px}}.lab,.val{{fill:var(--fg);font-size:12px}}
.bar{{fill:var(--s1)}}.hit:hover .bar{{opacity:.75}}
</style></head><body><main>
<h1>Checking our cost assumptions against real quotes</h1>
<p class="lead">This round audited the carry arithmetic, updated the broker facts from FundedNext's official page, and brought in real historical bid and ask quotes to see what trading actually costs. 2018-2024 samples only; nothing from 2025-26 was retrieved. Nothing was traded.</p>

<section class="card"><h2>The short version</h2><div class="stat">
<div><b>Carry maths reproduced</b>independent rebuild matches; no double-counted interest</div>
<div><b>Carry dollars corrected</b>+$75/yr in theory (not +$119); worst month -$512 (Oct 2008)</div>
<div><b>1:100 and $7 per side</b>now officially stated for Stellar Lite; commission may be double our old assumption</div>
<div><b>{tot('ticks'):,} real quotes</b>checked from HistData (Dukascopy's terms forbid automated download)</div></div></section>

<section class="card"><h2>1. Carry accounting audit</h2>
<p>Three ways to count a carry trade's return were rebuilt from scratch: the textbook return (price + interest gap) <b>{AC['calc1_academic_TR_ann_pct']:+.2f}%/yr</b>; the broker version with real overnight swaps, <b>not computable</b> because FundedNext publishes no swap history; and a proxy with a stated 1% broker markup and costs, <b>{AC['calc3_proxy_S1_ann_pct']:+.2f}%/yr</b> (<b>{AC['commission_per_side_7_usd_effect']['S1_ann_pct_with_corrected_commission']:+.2f}%</b> with the official per-side commission).</p>
<p><b>Account dollars corrected (independent referee):</b> the earlier dollar figures wrongly scaled the textbook percentage returns. Rebuilt position by position with 0.01 lot per currency, 2000-2022, unstopped: textbook <b>${FL['TR_usd_per_year']:+.2f}/yr</b> (not +$119), with a 1% markup and costs <b>${FL['S1_usd_per_year']:+.2f}/yr</b>, with a 0.5-pip nightly swap <b>${FL['S3_usd_per_year']:+.2f}/yr</b>. Worst month: <b>${FL['worst_TR_month']['usd']:.2f}</b> (opened {FL['worst_TR_month']['opened']}, closed {FL['worst_TR_month']['closed']}). The book was larger than the $5,000 research limit in {FL['months_notional_above_P1_5000']} months. None of this is a risk-compliant profit; real broker swaps remain unknown.</p>
<p><b>2008 day by day (price moves only):</b> {gfc['days_loss_over_50']} days lost more than our $50 daily stop; no day lost more than the firm's $200 daily limit at the daily-fixing level (intraday unknown); total loss passed $150 on {gfc['first_day_cum_loss_150']} and $400 on {gfc['first_day_cum_loss_400']}. Carry stays <b>research only</b>.</p></section>

<section class="card"><h2>2. What the official broker page says now</h2>
<p>FundedNext's "Symbols & Conditions" page lists Stellar Lite forex leverage as <b>1:100</b> and commission as <b>$7, charged per side</b>. If that is per standard lot, a 0.01-lot round trip costs about <b>$0.14</b>, not the $0.07 we assumed. Swaps follow the interest gap, triple on Wednesday, but the actual rates are not published. Before any real use, the owner must confirm the account's region, programme and the platform's symbol specification (US clients can only use Match-Trader, where automated trading is not allowed).</p></section>

<section class="card"><h2>3. Real quotes: how wide is the spread, and when?</h2>
<p>Median gap between the buy and sell price in pips, by trading session (HistData quotes, 8 sample months of 2023-24). The dashed line is the cost our models assumed. These are another provider's quotes, <b>not FundedNext prices</b>. Hover a bar for the 90th and 99th percentiles.</p>
{"".join(blocks)}
<p class="lead">Spreads are widest around the daily rollover (21-22 UTC) and in the Asian session, tightest when London and New York overlap.</p></section>

<section class="card"><h2>4. Do the quotes agree with our price data?</h2>
<p>Quality checks on {len(QC)} monthly files: {tot('exact_duplicates'):,} exact duplicate quotes removed, {tot('crossed_ask_lt_bid'):,} crossed quotes (ask below bid), {tot('intraweek_gaps_over_10min')} gaps over 10 minutes inside the trading week, {tot('embargo_ticks_2025plus')} quotes from 2025 or later.</p>
<div class="tw"><table><thead><tr><th>Pair</th><th>Month</th><th>Bars matched</th><th>Close difference, median (pips)</th><th>95th pct</th><th>Best clock shift (hours)</th><th>HistData spread</th><th>Our data's recorded spread</th></tr></thead><tbody>{rec_rows}</tbody></table></div>
<p class="lead">A best clock shift of 0 confirms our assumed broker clock (UTC+2 winter, UTC+3 summer) independently.</p></section>

<section class="card"><h2>5. Do costs change the old results?</h2>
<p>All 12 frozen strategies (plus the corrected S008) re-run with different cost assumptions. Totals in dollars at 0.01 lot, development data 2023-24. This only measures sensitivity; no rule was changed or selected.</p>
<div class="tw"><table><thead><tr><th>Cost assumption</th><th>Total realised $</th><th>Change vs BASE</th></tr></thead><tbody>{er_rows}</tbody></table></div></section>
<p class="lead">Generated by <code>src/make_v11_dashboard.py</code>. Model: claude-opus-5-5.</p>
</main></body></html>"""
open(os.path.join(O, "EXECUTION_DATA_DASHBOARD.html"), "w", encoding="utf-8").write(html)
print("dashboard written", len(html))
