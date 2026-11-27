"""Build outputs/CARRY_VISUAL_DASHBOARD.html (offline, self-contained, beginner-friendly)."""
import csv
import json
import math
import os
import sys
from html import escape

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fxlab.data import ROOT

O = os.path.join(ROOT, "outputs")
R = json.load(open(os.path.join(O, "v10", "carry_results.json")))
M = list(csv.DictReader(open(os.path.join(O, "v10", "CARRY_MONTHLY_SERIES.csv"))))
F = R["full"]; G = R["gates"]; A = R["account_scaling_P1_4x0.01"]; SF = R["stop_feasibility_pretest"]; DV = R["dev_2023_24"]

# chart 1: decomposition (annual %, pre-test means)
cost_ann = 1200 * sum(float(x["cost"]) for x in M) / len(M)
parts = [("A  Spot price moves", F["A_spot"]["ann_mean_pct"]), ("B  Interest-rate gap (proxy)", F["B_gross_diff"]["ann_mean_pct"]),
         ("Trading costs", -cost_ann), ("Swap markup S1 (1%/yr, assumed)", F["E_S1_markup"]["ann_mean_pct"] - F["E_S0_proxy"]["ann_mean_pct"]),
         ("= Executable estimate (S1)", F["E_S1_markup"]["ann_mean_pct"]),
         ("Executable if swap = 0.5 pip/night (S3)", F["E_S3_conservative"]["ann_mean_pct"])]
W, RH, PL = 720, 34, 270
H = RH * len(parts) + 34
lo, hi = -1.5, 4.0
x = lambda v: PL + (W - PL - 60) * (v - lo) / (hi - lo)
s1 = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Where the carry return comes from, percent per year">']
for t in range(-1, 5):
    s1.append(f'<line x1="{x(t):.1f}" x2="{x(t):.1f}" y1="4" y2="{H-22}" class="{"zero" if t == 0 else "grid"}"/><text x="{x(t):.1f}" y="{H-6}" class="tick" text-anchor="middle">{t:+d}%</text>')
for k, (lab, v) in enumerate(parts):
    y0 = 8 + k * RH; a, b = sorted((x(0), x(v)))
    cls = "neg" if v < 0 else "pos"
    s1.append(f'<text x="{PL-8}" y="{y0+15}" class="lab" text-anchor="end">{escape(lab)}</text>'
              f'<g class="hit"><rect x="{PL}" y="{y0}" width="{W-PL-60}" height="22" fill="transparent"/><rect x="{a:.1f}" y="{y0+3}" width="{max(2, b-a):.1f}" height="16" rx="3" class="{cls}"/>'
              f'<title>{escape(lab)}: {v:+.2f}% per year (2000-2022 average)</title></g>'
              f'<text x="{max(a, b)+6:.1f}" y="{y0+15}" class="val">{("+" if v >= 0 else "−") + format(abs(v), ".2f")}%</text>')
s1.append("</svg>")

# chart 2: growth of $1, carry (A+B) vs passive equal-weight long foreign (A+B)
W2, H2, PL2, PB2 = 720, 260, 50, 30
g1, g2, e1, e2 = [], [], 1.0, 1.0
for r in M:
    e1 *= 1 + float(r["TR_theoretical"]); e2 *= 1 + float(r["EW_long_foreign_TR"]); g1.append(e1); g2.append(e2)
vmax = max(g1 + g2) * 1.05; vmin = min(g1 + g2) * 0.95
X = lambda i: PL2 + (W2 - PL2 - 110) * i / (len(M) - 1)
Y = lambda v: 10 + (H2 - PB2 - 10) * (vmax - v) / (vmax - vmin)
s2 = [f'<svg viewBox="0 0 {W2} {H2}" role="img" aria-label="Growth of 1 dollar, carry vs passive basket, 2000-2022">']
for v in [0.8, 1.0, 1.2, 1.4, 1.6, 1.8, 2.0, 2.2]:
    if vmin <= v <= vmax:
        s2.append(f'<line x1="{PL2}" x2="{W2-110}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" class="{"zero" if v == 1.0 else "grid"}"/><text x="{PL2-6}" y="{Y(v)+4:.1f}" class="tick" text-anchor="end">${v:.1f}</text>')
for i, r in enumerate(M):
    if r["t0"][5:7] == "01" and int(r["t0"][:4]) % 4 == 0:
        s2.append(f'<text x="{X(i):.1f}" y="{H2-8}" class="tick" text-anchor="middle">{r["t0"][:4]}</text>')
for g, cls, lab in ((g1, "l1", "Carry"), (g2, "l2", "Passive")):
    s2.append(f'<polyline fill="none" class="{cls}" points="{" ".join(f"{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(g))}"/>'
              f'<text x="{X(len(g)-1)+6:.1f}" y="{Y(g[-1])+4:.1f}" class="lab">{lab} ${g[-1]:.2f}</text>')
step = (W2 - PL2 - 110) / (len(M) - 1)
for i, r in enumerate(M):
    s2.append(f'<rect x="{X(i)-step/2:.1f}" y="10" width="{step:.2f}" height="{H2-PB2-10}" fill="transparent"><title>{r["t0"][:7]}: carry ${g1[i]:.2f}, passive ${g2[i]:.2f} (month: carry {100*float(r["TR_theoretical"]):+.1f}%)</title></rect>')
s2.append("</svg>")

era_rows = "".join(f"<tr><td>{escape(e)}</td><td>{v['TR_theoretical']['ann_mean_pct']:+.2f}%</td><td>{v['TR_theoretical']['sharpe_ann']:.2f}</td>"
                   f"<td>{v['TR_theoretical']['max_drawdown_pct']:.1f}%</td><td>{v['EW_long_foreign_TR']['ann_mean_pct']:+.2f}%</td><td>{v['E_S3_conservative']['ann_mean_pct']:+.2f}%</td></tr>"
                   for e, v in R["eras"].items())
gate_lab = {"C1_theoretical_total_return_positive_Holm": "Is the theoretical return (price + interest gap) reliably positive?",
            "C2_beyond_USD_exposure_Holm": "Does it add anything beyond simply being for or against the US dollar?",
            "C3_positive_in_ge_2_of_3_eras": "Is it positive in at least 2 of 3 eras?",
            "C4_min_240_independent_months": "Are there at least 240 independent months of data?",
            "C5_executable_S1_after_costs_positive_p_le_0.05": "Is it still reliably positive after costs and a 1%/yr swap markup?",
            "F_historical_broker_swaps_reconstructable": "Can FundedNext's real swap history be obtained?"}
grows = "".join(f'<tr><td>{gate_lab[k]}</td><td class="{"ok" if v else "no"}">{"✓ yes" if v else "✗ no"}</td></tr>' for k, v in G.items())

html = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Carry Trade Check</title>
<style>
:root{{--bg:#fcfcfb;--fg:#1d1d1b;--muted:#5f5e58;--card:#fff;--line:#e4e2dc;--s1:#2a78d6;--s2:#eb6834;--neg:#8a8984;--ok:#006300;--no:#b3261e}}
@media (prefers-color-scheme:dark){{:root:not([data-theme="light"]){{--bg:#1a1a19;--fg:#f0efec;--muted:#c3c2b7;--card:#222220;--line:#3a3935;--s1:#3987e5;--s2:#d95926;--neg:#9b9a94;--ok:#5cc35c;--no:#ff8a80}}}}
:root[data-theme="dark"]{{--bg:#1a1a19;--fg:#f0efec;--muted:#c3c2b7;--card:#222220;--line:#3a3935;--s1:#3987e5;--s2:#d95926;--neg:#9b9a94;--ok:#5cc35c;--no:#ff8a80}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--fg);font:16px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif}}
main{{max-width:900px;margin:0 auto;padding:28px 16px 72px}}h1{{font-size:1.55rem;margin:0 0 6px}}h2{{font-size:1.12rem;margin:0 0 8px}}.lead,small{{color:var(--muted)}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:18px;margin:18px 0}}
.stat{{display:flex;gap:12px;flex-wrap:wrap}}.stat div{{flex:1;min-width:160px;border:1px solid var(--line);border-radius:10px;padding:10px}}.stat b{{display:block;font-size:1.25rem}}
.tw{{overflow-x:auto}}table{{border-collapse:collapse;width:100%;font-size:.88rem;font-variant-numeric:tabular-nums}}th,td{{padding:6px 8px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}}
.ok{{color:var(--ok);white-space:nowrap}}.no{{color:var(--no);white-space:nowrap}}
svg{{width:100%;height:auto;display:block}}.grid{{stroke:var(--line)}}.zero{{stroke:var(--muted)}}.tick{{fill:var(--muted);font-size:11px}}.lab,.val{{fill:var(--fg);font-size:12px}}
.pos{{fill:var(--s1)}}.neg{{fill:var(--neg)}}.l1{{stroke:var(--s1);stroke-width:2}}.l2{{stroke:var(--s2);stroke-width:2}}.hit:hover rect:last-of-type{{opacity:.75}}
.legend{{display:flex;gap:16px;font-size:.86rem;color:var(--muted);flex-wrap:wrap;margin:6px 0}}.legend i{{display:inline-block;width:14px;height:3px;margin-right:6px;vertical-align:3px}}
</style></head><body><main>
<h1>Does the carry trade work for this account?</h1>
<p class="lead">A pre-registered test of the oldest idea in currency investing, using free official data from 2000 to 2022 plus our own 2023-24 data. Nothing was traded; the protected 2025-26 prices were not opened.</p>

<section class="card"><h2>The short version</h2><div class="stat">
<div><b>Research only</b>a small theoretical return exists, but it can't be traded under our rules</div>
<div><b>+3.4%/yr</b>theoretical return 2000-2022, mostly from being for or against the US dollar</div>
<div><b>Swap unknown</b>FundedNext publishes no swap rates, and the swap alone flips the result's sign</div>
<div><b>-$414</b>worst single month on a $3,463 book (Sep 2008): breaks every loss limit</div></div></section>

<section class="card"><h2>The idea, in plain words</h2>
<p>Countries pay different interest rates. The carry trade <b>owns the currency with the higher rate and borrows the one with the lower rate</b>, collecting the gap every night. The catch: the exchange rate can move against you, sometimes violently in a crisis.</p>
<p>Our version copies the textbook "equally weighted carry trade" (Burnside et al.): each month, for each of AUD, EUR, GBP and NZD, buy it against the dollar if its central-bank rate is higher than the US rate, sell it if lower, a quarter of the money each. Rates are taken 3 business days before each trade, so nothing is used before it was public.
We did <b>not</b> pick AUD or NZD, even though an earlier quick check had looked good for them; that earlier look is declared and makes this result slightly too optimistic.</p>
<p><b>Five pieces of the return, kept apart:</b> A = price moves; B = the interest-rate gap (from central-bank rates); C = what a bank's forward contract would really pay (not available for free, so B stands in for it); D = what FundedNext would actually credit or charge overnight (not published); E = what an account could really keep after costs.</p></section>

<section class="card"><h2>Where the return comes from (2000-2022, % per year)</h2>
{"".join(s1)}
<p class="lead">The interest gap (B) is steady; price moves (A) are noisy. Whether anything is left depends on the overnight swap the broker really pays, which is unknown. With the project's cautious assumption (0.5 pip charged every night) the trade loses money.</p></section>

<section class="card"><h2>How it behaved over time</h2>
<div class="legend"><span><i style="background:var(--s1)"></i>Carry (A+B)</span><span><i style="background:var(--s2)"></i>Passive: long all four currencies</span></div>
{"".join(s2)}
<div class="tw"><table><thead><tr><th>Era</th><th>Carry per year</th><th>Sharpe</th><th>Worst fall</th><th>Passive long all four</th><th>Carry with 0.5 pip/night swap</th></tr></thead><tbody>{era_rows}</tbody></table></div>
<p class="lead">2000-07 was carry's golden age; the 2008 crash wiped out years of gains (-15% in six months). Our 2023-24 data: {DV['TR_theoretical']['ann_mean_pct']:+.2f}%/yr theoretical, {DV['E_S3_conservative']['ann_mean_pct']:+.2f}%/yr with the cautious swap.</p></section>

<section class="card"><h2>The pre-set tests</h2>
<div class="tw"><table><thead><tr><th>Question (written down before the test)</th><th>Answer</th></tr></thead><tbody>{grows}</tbody></table></div>
<p>The first test passed only just (p = {F['TR_theoretical']['block_boot_p_one_sided']:.4f} against a 0.025 bar) and would fail the project-wide bar used to avoid false discoveries across all 19 ideas tested (0.0026).
The return mostly came from timing the US dollar as a whole, not from choosing between currencies. <b>Verdict: research only. No strategy was built.</b></p>
<p class="lead">Uncertainty: monthly results were resampled in 12-month blocks 10,000 times to allow for runs of good and bad years. With 23 years of data, even a genuinely good carry trade (Sharpe 0.5) would be detected only about two times in three.</p></section>

<section class="card"><h2>Could the account actually hold it?</h2>
<p><b>P0 ($1,000 limit):</b> no. The four-currency basket needs about ${A['notional_usd']:,.0f}.</p>
<p><b>P1 ($5,000, research only):</b> it fits, but our risk rules allow only about 55-113 pips of stop-loss room per position. Over 2000-2022 those stops would have been hit in {100*SF['basket_share_6.25']['stopped_share_daily_closes']:.0f}% (tight) to {100*SF['single_leg_12.50']['stopped_share_daily_closes']:.0f}% (wider) of positions within the month, turning carry into a different, untested strategy.
Without stops, one bad month (Sep 2008) would have lost ${-A['worst_month_TR_usd']:.0f}, far beyond the $50 daily, $150 overall and $400 firm limits.</p>
<p><b>Money terms:</b> the theoretical ${A['TR_ann_usd']:.0f}/yr on that book becomes about ${A['E_S1_ann_usd']:.0f}/yr with a 1% swap markup and −${-A['E_S3_ann_usd']:.0f}/yr with the cautious swap. None of these is reliable enough to count toward the $400 target.</p></section>

<section class="card"><h2>Every assumption</h2>
<p>Policy rates stand in for real borrowing and lending rates. Exchange rates are the Federal Reserve's daily noon fixings (before 2022) and our own price data (2023-24). Costs: our standard spread, slippage and commission on every monthly trade. Swap: four scenarios, because FundedNext publishes no swap rates. Leverage: 1:100 is not confirmed for Stellar Lite (the official table is an image), so 1:30 is also checked (margin about ${A['notional_usd']/30:.0f}, never the problem). New Zealand rates could not be checked against the RBNZ's own website.</p></section>
<p class="lead">Generated by <code>src/make_carry_dashboard.py</code> from outputs/v10/carry_results.json. Model: claude-opus-5-5.</p>
</main></body></html>"""
open(os.path.join(O, "CARRY_VISUAL_DASHBOARD.html"), "w", encoding="utf-8").write(html)
print("dashboard written", len(html))
