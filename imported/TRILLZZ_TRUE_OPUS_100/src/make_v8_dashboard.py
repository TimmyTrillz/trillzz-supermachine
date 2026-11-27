"""Build outputs/RISK_POLICY_VISUAL_DASHBOARD.html (offline, self-contained, beginner-friendly)."""
import csv
import json
import os
import sys
from collections import Counter
from html import escape

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fxlab.data import ROOT

OUT = os.path.join(ROOT, "outputs")
R = list(csv.DictReader(open(os.path.join(OUT, "RISK_COMPLIANT_REPLAY.csv"))))
SC = [r for r in csv.reader(open(os.path.join(OUT, "RISK_POLICY_SCENARIOS.csv"))) if r and not r[0].startswith("#")]
SZ = [r for r in csv.DictReader(open(os.path.join(OUT, "v8", "SIZING_TABLE.csv"))) if r.get("pair") == "AUDUSD"]
S8 = json.load(open(os.path.join(OUT, "v8", "S008_UNCONSTRAINED_DIAG.json")))
VALID = ["S001", "S002", "S003", "S005", "S006", "S007", "S008R", "S009", "S010", "S011", "S012", "S013"]
prim = {(r["strategy_id"], r["scenario"]): r for r in R if r["sizing"] == "FIXED_MIN"}

STEP = [("Size rule (0.01-lot minimum and steps)", lambda k: "LOT" in k),
        ("Risk on this trade above $12.50 (stop + costs + gap allowance)", lambda k: "CASH_RISK" in k),
        ("No price at the planned fill time", lambda k: "FILL" in k or k == "NOT_FILLED_DELAYED_ENTRY"),
        ("Too large for the currency ceiling, even on its own", lambda k: k.endswith("NOTIONAL_CAP") and "CONFLICT" not in k),
        ("Total risk of all open trades would pass $25", lambda k: "AGG_STOP_RISK" in k and "CONFLICT" not in k),
        ("Too close to the $50 daily / $150 overall loss stop", lambda k: ("HEADROOM" in k or "HALT" in k) and "CONFLICT" not in k),
        ("Margin above 20% of equity", lambda k: "MARGIN" in k and "CONFLICT" not in k),
        ("Clashes with another order at the same moment (all rejected, no favourites)", lambda k: "CONFLICT" in k)]


def funnel(scen):
    c = Counter(); total = admitted = 0
    for sid in VALID:
        r = prim[(sid, scen)]
        total += int(r["frozen_signals"]); admitted += int(r["executed_positions"])
        for k, v in json.loads(r["blocked_by_reason"]).items():
            for name, f in STEP:
                if f(k):
                    c[name] += v; break
    return total, admitted, c


fun = {s: funnel(s) for s in ("P0", "P1")}
frows = "".join(f"<tr><td>{n+1}</td><td>{escape(name)}</td><td>{fun['P0'][2][name]:,}</td><td>{fun['P1'][2][name]:,}</td></tr>"
                for n, (name, _) in enumerate(STEP))

# grouped horizontal bars: net BASE P&L, P0 vs P1 (P2 identical to P1 at 0.01 lot)
W, PL, RH = 760, 92, 30
vals = [float(prim[(s, p)]["NET_realised_usd_BASE"]) for s in VALID for p in ("P0", "P1")]
lo, hi = min(vals) * 1.1, max(max(vals), 0) + 30
x = lambda v: PL + (W - PL - 16) * (v - lo) / (hi - lo)
H = RH * len(VALID) + 34
svg = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Net after-cost P&amp;L per strategy under P0 and P1">']
for t in range(int(lo // 50) * 50, int(hi) + 1, 50):
    if t < lo:
        continue
    svg.append(f'<line x1="{x(t):.1f}" x2="{x(t):.1f}" y1="4" y2="{H-22}" class="grid"/><text x="{x(t):.1f}" y="{H-6}" class="tick" text-anchor="middle">${t}</text>')
svg.append(f'<line x1="{x(0):.1f}" x2="{x(0):.1f}" y1="4" y2="{H-22}" class="zero"/>')
for k, sid in enumerate(VALID):
    y0 = 8 + k * RH
    svg.append(f'<text x="{PL-8}" y="{y0+15}" class="lab" text-anchor="end">{sid}</text>')
    for j, (p, cls) in enumerate((("P0", "s1"), ("P1", "s2"))):
        r = prim[(sid, p)]; v = float(r["NET_realised_usd_BASE"]); n = r["executed_positions"]
        a, b = sorted((x(0), x(v)))
        tip = f'{sid} under {p}: net ${v:+.2f} after costs, {n} trades executed, gross ${float(r["GROSS_realised_usd (ZERO-cost diagnostic)"]):+.2f}'
        svg.append(f'<g class="hit"><rect x="{PL}" y="{y0+j*11-1:.1f}" width="{W-PL-16}" height="12" fill="transparent"/>'
                   f'<rect x="{a:.1f}" y="{y0+j*11:.1f}" width="{max(2.0,b-a):.1f}" height="9" rx="2" class="{cls}"/><title>{escape(tip)}</title></g>')
svg.append("</svg>")

trows = ""
for sid in VALID:
    a, b = prim[(sid, "P0")], prim[(sid, "P1")]
    trows += (f"<tr><td>{sid}{' <small>(corrected)</small>' if sid=='S008R' else ''}</td><td>{a['executed_positions']}</td><td>{float(a['NET_realised_usd_BASE']):+.2f}</td>"
              f"<td>{b['executed_positions']}</td><td>{float(b['GROSS_realised_usd (ZERO-cost diagnostic)']):+.2f}</td><td>{float(b['NET_realised_usd_BASE']):+.2f}</td>"
              f"<td>{float(b['NET_realised_usd_STRESS']):+.2f}</td><td>{b['unit_t_stat'] or '-'}</td></tr>")

crit = {r[0]: r for r in SC[1:]}
cn = SC[0]
ci = [cn.index(c) for c in cn if c.startswith("C")]
srows = "".join(f"<tr><td><b>{p}</b> ${float(crit[p][1]):,.0f}</td>" + "".join(
    f'<td class="{"ok" if crit[p][i]=="PASS" else "no"}">{"✓ pass" if crit[p][i]=="PASS" else "✗ fail"}</td>' for i in ci) +
    f"<td>{'<b>selected by the rule</b>' if crit[p][-1]=='RECOMMENDED' else '-'}</td></tr>" for p in ("P0", "P1", "P2"))
zrows = "".join(f"<tr><td>{r['horizon']}</td><td>{r['scenario']}</td><td>{r['lot_size'] or '-'}</td><td>{r['annual_usd_vol'] or '-'}</td>"
                f"<td>{r['SR_needed_for_400_in_12m'] or 'blocked'}</td><td>{r['years_to_400_at_SR_1'] or '-'}</td>"
                f"<td>{r['P_400_before_minus150_within_12m_SR_1'] or '-'}</td><td>{escape(r['binding_constraint'])}</td></tr>" for r in SZ)
t0, a0, _ = fun["P0"]; t1, a1, _ = fun["P1"]

html = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Risk Policy Check</title>
<style>
:root{{--bg:#fcfcfb;--fg:#1d1d1b;--muted:#5f5e58;--card:#fff;--line:#e4e2dc;--s1:#2a78d6;--s2:#eb6834;--ok:#006300;--no:#b3261e}}
@media (prefers-color-scheme:dark){{:root:not([data-theme="light"]){{--bg:#1a1a19;--fg:#f0efec;--muted:#c3c2b7;--card:#222220;--line:#3a3935;--s1:#3987e5;--s2:#d95926;--ok:#5cc35c;--no:#ff8a80}}}}
:root[data-theme="dark"]{{--bg:#1a1a19;--fg:#f0efec;--muted:#c3c2b7;--card:#222220;--line:#3a3935;--s1:#3987e5;--s2:#d95926;--ok:#5cc35c;--no:#ff8a80}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--fg);font:16px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif}}
main{{max-width:900px;margin:0 auto;padding:28px 16px 72px}}h1{{font-size:1.55rem;margin:0 0 6px}}h2{{font-size:1.12rem;margin:0 0 8px}}.lead,small{{color:var(--muted)}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:18px;margin:18px 0}}
.stat{{display:flex;gap:12px;flex-wrap:wrap}}.stat div{{flex:1;min-width:160px;border:1px solid var(--line);border-radius:10px;padding:10px}}.stat b{{display:block;font-size:1.3rem}}
.tw{{overflow-x:auto}}table{{border-collapse:collapse;width:100%;font-size:.86rem;font-variant-numeric:tabular-nums}}th,td{{padding:6px 8px;border-bottom:1px solid var(--line);text-align:right;vertical-align:top}}
th:first-child,td:first-child,td:nth-child(2){{text-align:left}}.ok{{color:var(--ok)}}.no{{color:var(--no)}}
svg{{width:100%;height:auto;display:block}}.grid{{stroke:var(--line)}}.zero{{stroke:var(--muted)}}.tick,.lab{{fill:var(--muted);font-size:11px}}.lab{{font-size:12px;fill:var(--fg)}}
.s1{{fill:var(--s1)}}.s2{{fill:var(--s2)}}.hit:hover rect:last-of-type{{opacity:.75}}
.legend{{display:flex;gap:16px;font-size:.86rem;color:var(--muted);flex-wrap:wrap;margin:6px 0}}.legend i{{display:inline-block;width:12px;height:12px;border-radius:2px;margin-right:5px;vertical-align:-1px}}
.ex{{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:12px}}.ex div{{border:1px solid var(--line);border-radius:10px;padding:12px;font-size:.92rem}}
</style></head><body><main>
<h1>Why trades pass or fail the risk rules</h1>
<p class="lead">A research check of three possible limits on how much currency the $5,000 test account may hold at once. P0 = $1,000 (current internal rule), P1 = $5,000, P2 = $10,000.
Every other protection is the same in all three. 2023-2024 development data only; nothing here was traded, and no result is a forecast or income.</p>

<section class="card"><h2>The short version</h2><div class="stat">
<div><b>$1,000 is our own rule</b>FundedNext sets no fixed lot cap; it limits losses (4% a day, 8% total)</div>
<div><b>0 valid strategies</b>made money after costs under any of the three limits</div>
<div><b>P1 = P2</b>at the smallest trade size: the $25 total-risk limit binds first</div>
<div><b>S008's old profit was invalid</b>half its weeks were missing one side; corrected, it lost money</div></div></section>

<section class="card"><h2>How an order qualifies: every check, in order</h2>
<p>An order is accepted only if it passes all of these. Strategies that must trade several currencies together (baskets) pass or fail <b>as a whole</b>, so they are never quietly cut down to one currency.
Counts are orders from the 12 valid strategies (S008 corrected), at the smallest size (0.01 lot) and normal costs.</p>
<div class="tw"><table><thead><tr><th>#</th><th>Check (fails if…)</th><th>Orders failing under P0</th><th>under P1</th></tr></thead><tbody>{frows}
<tr><td></td><td><b>Accepted and executed</b></td><td><b>{a0:,}</b> of {t0:,}</td><td><b>{a1:,}</b> of {t1:,}</td></tr></tbody></table></div>
<div class="ex" style="margin-top:12px">
<div><b>Example 1: one EURUSD trade under P0.</b> 0.01 lot = 1,000 euros ≈ $1,082, more than the $1,000 ceiling, so it fails check 4 before anything else. Under P1 it fits.</div>
<div><b>Example 2: S011's four-currency basket under P1.</b> $3,617 of currency fits the $5,000 ceiling, but the four stop-losses together typically risk about $31 (range $22-$41). 12 of 16 baskets fail check 5 (total risk above $25), 2 fail check 2, and only 2 trade.</div>
<div><b>Example 3: corrected S008 under any limit.</b> Its stops sit 2.5 days of typical movement away (median 166 pips), so even the smallest trade risks about $17, above $12.50. It fails check 2.</div>
</div>
<p class="lead">A stop-loss is not a guarantee: if the price jumps over it (a gap), the loss is bigger. That is why each risk figure includes a 5-pip gap allowance, and why the ceiling still matters for gap risk.</p></section>

<section class="card"><h2>Which ceiling is safest? (decided from risk tests only, before looking at profits)</h2>
<div class="tw"><table><thead><tr><th>Limit</th><th>C1 every currency and basket can be traded</th><th>C2 worst 15-min move on a full book stays within the $50 daily stop</th><th>C3 a 5% crash stays within the firm's $400 maximum loss</th><th>C4 margin small at 1:30</th><th>Result</th></tr></thead><tbody>{srows}</tbody></table></div>
<p><b>No limit passes every test.</b> The rule written in advance therefore picks the largest limit that passes the safety tests: <b>P0</b>. The cost is that EURUSD, GBPUSD and every basket strategy cannot trade at all.
<b>P1</b> is the only limit that lets everything trade and survives a 5% crash. Its weakness: a worst-case 15-minute move against a full $5,000 book, if no stop worked, would cost about $67.50, over the $50 daily stop.
Choosing P1 is a decision for the account owner. <b>P2 fails the crash test</b> ($500 would break the firm's $400 limit) and is not recommended.</p></section>

<section class="card"><h2>Result per strategy after costs (P0 vs P1)</h2>
<div class="legend"><span><i style="background:var(--s1)"></i>P0: $1,000 limit</span><span><i style="background:var(--s2)"></i>P1: $5,000 limit (P2 gave identical results)</span></div>
{"".join(svg)}
<div class="tw"><table><thead><tr><th>Strategy</th><th>P0 trades</th><th>P0 net $</th><th>P1 trades</th><th>P1 before costs $</th><th>P1 net $</th><th>P1 net, higher costs $</th><th>Confidence (t)</th></tr></thead><tbody>{trows}</tbody></table></div>
<p class="lead">"Before costs" shows the price moves only. Several strategies were slightly positive before costs and negative after: spreads and commissions ate the edge.
A t value between -2 and +2 means the result cannot be told apart from luck. Many results stop near -$150 because the account would then be close to its own $150 stop, so no new trade fits.</p></section>

<section class="card"><h2>S008: an old profit that was never real</h2>
<p>S008 should buy the strongest currency and sell the weakest every Monday. A framework filter checked each currency separately, so when a currency stayed top two weeks running, its renewal was dropped and only the other side traded.
42 of 82 weeks were one-sided bets. Rebuilt correctly (both sides every week, no limits): <b>{S8['S008R|BASE']['realised']:+.2f}</b> instead of <b>{S8['S008|BASE']['realised']:+.2f}</b>. It stays rejected; this is a correction, not a discovery.</p></section>

<section class="card"><h2>What the "$64 a year" and "6 years" numbers really meant</h2>
<p>$64 is the <b>typical size of one year's outcome</b> (up or down) for one 0.01-lot AUDUSD position held every day. It is not a profit, and the price actually travels about $793 a year at that size.
"About 6 years to $400" assumed the $1,000 limit, being in the market every day, and an excellent strategy (Sharpe 1). Under P1 the same strategy would need about 3.5 years. The real brake is the $12.50-per-trade risk limit, not the ceiling.</p>
<div class="tw"><table><thead><tr><th>Hold</th><th>Limit</th><th>Lot</th><th>Yearly swing $</th><th>Sharpe needed for $400 in a year</th><th>Years at Sharpe 1</th><th>Chance of $400 before -$150 within a year (Sharpe 1)</th><th>What limits size</th></tr></thead><tbody>{zrows}</tbody></table></div>
<p class="lead">Hypothetical strategies, AUDUSD, stop 1.5 x typical move. Good real strategies have a Sharpe of about 0.5-1. Full corrections: PROFIT_TARGET_MATH_ERRATA.md.</p></section>

<section class="card"><h2>Decisions for the account owner</h2>
<p>1. Keep the $1,000 limit (the rule's choice) or grant a documented $5,000 exception. 2. Approve downloading free official interest-rate data (embargoed at end-2024) to test the top-ranked idea. 3. Decide whether $12.50 per trade (0.25%) is permanent: it, not the ceiling, sets the pace toward any target. Nothing has been changed.</p></section>
<p class="lead">Generated by <code>src/make_v8_dashboard.py</code> from RISK_COMPLIANT_REPLAY.csv, RISK_POLICY_SCENARIOS.csv and SIZING_TABLE.csv. Engine v8 (risk-policy layer over v6 trade paths). Model: claude-opus-5-5.</p>
</main></body></html>"""
open(os.path.join(OUT, "RISK_POLICY_VISUAL_DASHBOARD.html"), "w", encoding="utf-8").write(html)
print("dashboard written", len(html), fun["P0"][:2], fun["P1"][:2])
