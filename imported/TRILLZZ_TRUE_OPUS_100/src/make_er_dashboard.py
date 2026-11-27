"""Offline beginner dashboard for the execution-readiness layer. Reads outputs/er/execution_readiness_results.json and
outputs/VERIFIED_VS_ASSUMED_COSTS.csv. Writes outputs/EXECUTION_READINESS_DASHBOARD.html."""
import csv
import html
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "outputs", "EXECUTION_READINESS_DASHBOARD.html")
CAT_LABEL = {"A_OFFICIAL": ("A", "official page"), "B_SERVER": ("B", "real server"), "C_THIRD": ("C", "third-party"), "D_ASSUMPTION": ("D", "assumption"), "NONE": ("-", "none")}


def main():
    r = json.load(open(os.path.join(ROOT, "outputs", "er", "execution_readiness_results.json")))
    rows = list(csv.DictReader(open(os.path.join(ROOT, "outputs", "VERIFIED_VS_ASSUMED_COSTS.csv"))))
    req = [x for x in rows if x["required"] == "yes"]
    n_req = len(req); n_b = sum(1 for x in req if x["actual_mode_status"] == "VERIFIED")
    by_cat = {}
    for x in req:
        by_cat[x["used_category"]] = by_cat.get(x["used_category"], 0) + 1
    # field grid for EURUSD (identical structure for others)
    grid = ""
    for x in [x for x in rows if x["symbol"] == "EURUSD"]:
        tag, lab = CAT_LABEL[x["used_category"]]
        grid += (f"<tr><td>{html.escape(x['field'])}{' *' if x['required'] == 'yes' else ''}</td><td>{html.escape(x['A_official_value'] or '—')}</td>"
                 f"<td class='{'ok' if x['actual_mode_status'] == 'VERIFIED' else 'no'}'>{html.escape(x['B_actual_server_value'])}</td>"
                 f"<td>{html.escape(x['C_third_party_value'] or '—')}</td><td>{html.escape(x['D_assumption_value'] or '—')}</td>"
                 f"<td><span class='tag t{tag}'>{tag}</span> {html.escape(str(x['used_in_conservative_research']) or '—')}</td></tr>")
    pairs = ""
    for sym, p in r["pairs"].items():
        c = p["conservative"]
        g = c["gap_stop50_0.01"]
        pairs += (f"<tr><td>{sym}</td><td>${c['round_trip_cost_0.01']['usd']:.2f}</td><td>{c['min_lot']['10']['max_stop_pips_at_min_lot']:.0f} pips</td>"
                  f"<td>${c['margin_0.01']['notional_usd']:.0f} {'✓' if c['margin_0.01']['fits_P0'] else '✗ exceeds P0'}</td>"
                  f"<td>${c['swap_0.01_long']['30 days from Mon']['usd']:.2f}</td><td>${g['100']['realised_loss_usd']:.2f} / ${g['1000']['realised_loss_usd']:.2f}</td>"
                  f"<td class='no'>{p['actual']['round_trip_cost_0.01']['status']}</td></tr>")
    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Execution Readiness</title><style>
:root{{--bg:#fbfaf7;--card:#fff;--ink:#1f2328;--muted:#5b616b;--line:#e3e0d8;--bad:#b42318;--badbg:#fef3f2;--ok:#1a7f37;--tA:#3a6ea5;--tB:#1a7f37;--tC:#8a6d1f;--tD:#7a7f87}}
@media (prefers-color-scheme:dark){{:root:not([data-theme="light"]){{--bg:#16181c;--card:#1f2228;--ink:#e8e6e1;--muted:#a2a7b0;--line:#33363d;--bad:#f97066;--badbg:#3a1d1b;--ok:#4ac26b;--tA:#7fa9d6;--tB:#4ac26b;--tC:#d4b35a;--tD:#8b9099}}}}
:root[data-theme="dark"]{{--bg:#16181c;--card:#1f2228;--ink:#e8e6e1;--muted:#a2a7b0;--line:#33363d;--bad:#f97066;--badbg:#3a1d1b;--ok:#4ac26b;--tA:#7fa9d6;--tB:#4ac26b;--tC:#d4b35a;--tD:#8b9099}}
body{{margin:0;background:var(--bg);color:var(--ink);font:15px/1.55 system-ui,-apple-system,Segoe UI,sans-serif}}
main{{max-width:1080px;margin:0 auto;padding:24px 16px 64px}}h1{{font-size:26px;margin:0 0 4px}}h2{{font-size:19px;margin:32px 0 8px}}
.small{{color:var(--muted);font-size:13px}}.verdict{{border:2px solid var(--bad);background:var(--badbg);border-radius:8px;padding:14px 16px;margin:16px 0}}
.kpis{{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:10px}}.kpi{{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:10px 12px}}
.kpi b{{display:block;font-size:26px;font-variant-numeric:tabular-nums}}
table{{border-collapse:collapse;width:100%;background:var(--card);font-size:13.5px}}td,th{{border-bottom:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:top}}.tw{{overflow-x:auto}}
.ok{{color:var(--ok);font-weight:600}}.no{{color:var(--bad);font-weight:600}}
.tag{{display:inline-block;min-width:18px;text-align:center;border-radius:4px;color:#fff;font-weight:700;font-size:12px;padding:0 4px}}
.tA{{background:var(--tA)}}.tB{{background:var(--tB)}}.tC{{background:var(--tC)}}.tD{{background:var(--tD)}}.t-{{background:var(--line);color:var(--ink)}}
</style></head><body><main>
<h1>Are we ready to execute on the real account?</h1>
<p class="small">TRILLZZ TRUE OPUS · execution-readiness layer · 2026-11-21 · no trading, no account connected, no 2025-26 data</p>
<div class="verdict"><b>Not yet.</b> None of the {n_req} required broker facts (4 pairs) has been read from a real FundedNext server, so every "actual conditions" check is <b>BLOCKED</b>. We can still run conservative research checks, but they rest on published pages and our own assumptions.</div>
<div class="kpis"><div class="kpi"><b>{n_b} / {n_req}</b>required facts from the real server</div>
<div class="kpi"><b>{by_cat.get('A_OFFICIAL', 0)}</b>used in conservative checks come from FundedNext's published pages</div>
<div class="kpi"><b>{by_cat.get('C_THIRD', 0)}</b>come from third-party data (HistData spreads exist, but the stricter assumption wins)</div>
<div class="kpi"><b>{by_cat.get('D_ASSUMPTION', 0)}</b>are still our own conservative assumptions</div></div>

<h2>1 · Where each number comes from (EURUSD; other pairs identical in structure)</h2>
<p class="small"><span class="tag tA">A</span> official page · <span class="tag tB">B</span> real server · <span class="tag tC">C</span> third-party · <span class="tag tD">D</span> our assumption. The last column is what conservative research uses: the real server if known, otherwise the <b>most adverse</b> of A, C and D. * = required.</p>
<div class="tw"><table><tr><th>Field</th><th>A official</th><th>B real server</th><th>C third-party</th><th>D assumption</th><th>Used (conservative)</th></tr>{grid}</table></div>

<h2>2 · What the conservative checks say (one 0.01-lot position)</h2>
<div class="tw"><table><tr><th>Pair</th><th>Round-trip cost</th><th>Largest stop within $12.50</th><th>Size vs $1,000 limit</th><th>Swap, 30 days</th><th>Loss if price gaps 100 / 1,000 pips past a 50-pip stop</th><th>Real-account check</th></tr>{pairs}</table></div>
<p class="small">A stop is not a guarantee: if the price jumps past it, the loss can exceed the $12.50 per-trade limit (100-pip gap) or the $50 daily limit (1,000-pip gap) even at the smallest size. Swaps here are a scenario (0.5 pip a night); real swaps are unknown.</p>

<h2>3 · What's blocking real strategy testing</h2>
<ol><li><b>Read the real symbol specification</b> on the FundedNext platform you'd use: minimum lot, step, swaps, commission basis, stop level, leverage, stop-out. Then import it with <code>src/import_broker_spec.py</code>. No trade needed.</li>
<li><b>Confirm platform and region.</b> US clients only get Match-Trader, where automated trading (EAs) isn't allowed.</li>
<li><b>Resolve the account-rule conflicts:</b> 2 vs 5 minimum trading days, and whether the loss floor uses equity or balance.</li>
<li><b>Find an edge first:</b> no strategy has yet passed the research gates. Execution readiness removes cost uncertainty; it doesn't create profit.</li></ol>
<p class="small">Sources: outputs/VERIFIED_VS_ASSUMED_COSTS.csv · outputs/er/execution_readiness_results.json · ACCOUNT_RULES_EVIDENCE.md</p>
</main></body></html>"""
    open(OUT, "w", encoding="utf-8").write(page)
    print("wrote", OUT, len(page))


if __name__ == "__main__":
    main()
