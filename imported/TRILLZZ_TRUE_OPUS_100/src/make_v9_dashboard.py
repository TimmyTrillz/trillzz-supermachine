"""Build outputs/RATE_RESEARCH_DASHBOARD.html (offline, self-contained, beginner-friendly)."""
import json
import math
import os
import sys
from html import escape

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fxlab.data import ROOT

V9 = os.path.join(ROOT, "outputs", "v9")
R = json.load(open(os.path.join(V9, "event_study_results.json")))
S = json.load(open(os.path.join(V9, "p1_stress.json")))
P = R["pretest"]

# chart 1: clustered mean signed return by horizon with 95% CI (single series)
W, H, PL, PB = 700, 250, 70, 40
hs = [1, 5, 10, 20]
pts = []
for h in hs:
    s = P[f"h{h}"]; se = s["sd"] / math.sqrt(s["clusters"])
    pts.append((h, 100 * s["mean"], 100 * 1.96 * se, s["t"]))
lo = min(m - c for _, m, c, _ in pts) * 1.15; hi = max(max(m + c for _, m, c, _ in pts), 0.35) * 1.15
y = lambda v: 14 + (H - PB - 14) * (hi - v) / (hi - lo)
xs = {h: PL + (W - PL - 30) * (k + 0.5) / len(hs) for k, h in enumerate(hs)}
svg1 = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Average signed return after a rate-differential change, by holding days">']
for t in [v / 10 for v in range(int(lo * 10) - 1, int(hi * 10) + 2)]:
    if lo <= t <= hi:
        svg1.append(f'<line x1="{PL}" x2="{W-20}" y1="{y(t):.1f}" y2="{y(t):.1f}" class="{"zero" if abs(t) < 1e-9 else "grid"}"/>'
                    f'<text x="{PL-8}" y="{y(t)+4:.1f}" class="tick" text-anchor="end">{t:+.1f}%</text>')
svg1.append(f'<line x1="{PL}" x2="{W-20}" y1="{y(0.313):.1f}" y2="{y(0.313):.1f}" class="ref"/><text x="{W-22}" y="{y(0.313)-5:.1f}" class="tick" text-anchor="end">smallest drift the test could reliably detect (+0.31%)</text>')
for h, m, c, t in pts:
    x = xs[h]
    svg1.append(f'<g class="hit"><rect x="{x-30}" y="10" width="60" height="{H-PB-10}" fill="transparent"/>'
                f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{y(m+c):.1f}" y2="{y(m-c):.1f}" class="ci"/>'
                f'<circle cx="{x:.1f}" cy="{y(m):.1f}" r="5" class="dot"/>'
                f'<title>{h}-day hold: average {m:+.3f}% (95% range {m-c:+.3f}% to {m+c:+.3f}%), t = {t:.2f}</title></g>'
                f'<text x="{x:.1f}" y="{H-14}" class="tick" text-anchor="middle">{h} day{"s" if h > 1 else ""}{" (main test)" if h == 5 else ""}</text>')
svg1.append("</svg>")

# chart 2: P1 full-capacity loss per shock vs the two internal stops
sh = [("Worst price gap seen (0.78%)", "worst_open_gap"), ("Worst 15 minutes seen (1.35%)", "worst_15min_move"),
      ("Worst day seen (2.34%)", "worst_daily_close_move"), ("5% crash (owner's stress)", "hypothetical_5pct")]
W2, RH, PL2 = 700, 34, 210
H2 = RH * len(sh) + 40
mx = 420
x2 = lambda v: PL2 + (W2 - PL2 - 30) * v / mx
svg2 = [f'<svg viewBox="0 0 {W2} {H2}" role="img" aria-label="Loss on a full $5,000 book for each shock">']
for lim, lab in ((50, "$50 daily stop"), (150, "$150 overall stop")):
    svg2.append(f'<line x1="{x2(lim):.1f}" x2="{x2(lim):.1f}" y1="6" y2="{H2-24}" class="ref"/><text x="{x2(lim):.1f}" y="{H2-8}" class="tick" text-anchor="middle">{lab}</text>')
for k, (lab, key) in enumerate(sh):
    v = 5000 * S["shocks"][key]; y0 = 10 + k * RH
    tag = "breaks both stops" if v > 150 else ("breaks the daily stop" if v > 50 else "within both stops")
    svg2.append(f'<text x="{PL2-8}" y="{y0+15}" class="lab" text-anchor="end">{escape(lab)}</text>'
                f'<g class="hit"><rect x="{PL2}" y="{y0}" width="{W2-PL2-30}" height="22" fill="transparent"/>'
                f'<rect x="{PL2}" y="{y0+3}" width="{x2(v)-PL2:.1f}" height="16" rx="3" class="bar"/>'
                f'<title>{escape(lab)}: ${v:.2f} loss on a $5,000 book, {tag}</title></g>'
                f'<text x="{max(x2(v), x2(150)) + 8:.1f}" y="{y0+15}" class="val">${v:.0f} · {tag}</text>')
svg2.append("</svg>")

g = R["gates"]
names = ["Is the 5-day drift positive and clearly more than luck (t ≥ 2.5)?", "Does it hold in at least 2 of 3 eras (2000-07, 2008-14, 2015-22)?",
         "Is it still positive after trading costs?", "Is it stronger than 95% of fake (placebo) event dates?",
         "Is it positive after costs in our own 2023-24 data? (too few events to prove anything)"]
grows = "".join(f'<tr><td>{n}</td><td class="{"ok" if v else "no"}">{"✓ yes" if v else "✗ no"}</td></tr>' for n, v in zip(names, g.values()))
D = R["dev_confirmation"]
c1 = R["secondary_D1_carry_level"]

html = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Rate Signal Check</title>
<style>
:root{{--bg:#fcfcfb;--fg:#1d1d1b;--muted:#5f5e58;--card:#fff;--line:#e4e2dc;--s1:#2a78d6;--ok:#006300;--no:#b3261e}}
@media (prefers-color-scheme:dark){{:root:not([data-theme="light"]){{--bg:#1a1a19;--fg:#f0efec;--muted:#c3c2b7;--card:#222220;--line:#3a3935;--s1:#3987e5;--ok:#5cc35c;--no:#ff8a80}}}}
:root[data-theme="dark"]{{--bg:#1a1a19;--fg:#f0efec;--muted:#c3c2b7;--card:#222220;--line:#3a3935;--s1:#3987e5;--ok:#5cc35c;--no:#ff8a80}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--fg);font:16px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif}}
main{{max-width:900px;margin:0 auto;padding:28px 16px 72px}}h1{{font-size:1.55rem;margin:0 0 6px}}h2{{font-size:1.12rem;margin:0 0 8px}}.lead,small{{color:var(--muted)}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:18px;margin:18px 0}}
.stat{{display:flex;gap:12px;flex-wrap:wrap}}.stat div{{flex:1;min-width:160px;border:1px solid var(--line);border-radius:10px;padding:10px}}.stat b{{display:block;font-size:1.25rem}}
.tw{{overflow-x:auto}}table{{border-collapse:collapse;width:100%;font-size:.88rem;font-variant-numeric:tabular-nums}}th,td{{padding:6px 8px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}}
.ok{{color:var(--ok);white-space:nowrap}}.no{{color:var(--no);white-space:nowrap}}
svg{{width:100%;height:auto;display:block}}.grid{{stroke:var(--line)}}.zero{{stroke:var(--muted)}}.ref{{stroke:var(--muted);stroke-dasharray:4 4}}
.tick{{fill:var(--muted);font-size:11px}}.lab{{fill:var(--fg);font-size:12px}}.val{{fill:var(--fg);font-size:12px}}
.dot{{fill:var(--s1);stroke:var(--card);stroke-width:2}}.ci{{stroke:var(--s1);stroke-width:2}}.bar{{fill:var(--s1)}}.hit:hover .bar,.hit:hover .dot{{opacity:.75}}
ol li{{margin:4px 0}}
</style></head><body><main>
<h1>Do interest-rate changes give us a trading signal?</h1>
<p class="lead">A pre-registered test of one idea: when a country raises (or cuts) its interest rate relative to the US, does its currency keep drifting the same way over the next days?
Free official central-bank data up to 2024 only. Nothing was traded; the protected 2025-2026 prices were not opened.</p>

<section class="card"><h2>The short version</h2><div class="stat">
<div><b>Rejected</b>4 of 5 pre-set tests failed over 23 years of history</div>
<div><b>-4 pips</b>average 5-day move in the predicted direction, before costs (~6 pips of costs)</div>
<div><b>$1,000 or less</b>is the only book that survives a 5% crash within the $50 daily stop</div>
<div><b>Leverage unconfirmed</b>FundedNext's Stellar Lite table is an image; 1:30 assumed</div></div></section>

<section class="card"><h2>How the test worked</h2>
<ol><li><b>Collect every official rate change</b> from the Fed, ECB, Bank of England, Reserve Bank of Australia and Reserve Bank of New Zealand, 2000-2024 (each checked against a second official source where possible).</li>
<li><b>Wait until the change is public for certain.</b> A rate "in force" on a date was always announced on or before that date, so the test only acts at the first price <i>after</i> that date. It can never use news before it was released.</li>
<li><b>Bet in the direction of the change</b> (e.g. Australia raises rates relative to the US: buy AUDUSD) and measure the move 5 trading days later.</li>
<li><b>Write the pass/fail rules down and lock them with a fingerprint (hash) before looking at any result.</b></li></ol>
<p class="lead">This is different from "carry" (earning the interest gap by holding a position) and from a "surprise" (a change markets did not expect). Most changes are expected in advance; measuring surprises would need market-futures data we are not authorised to use.</p></section>

<section class="card"><h2>The result</h2>
{"".join(svg1)}
<p class="lead">Each dot is the average move in the predicted direction (all four currencies, 251 event dates, 2000-2022); the line through it is the 95% uncertainty range. Every range crosses zero: no reliable drift. Hover a dot for numbers.</p>
<div class="tw"><table><thead><tr><th>Pre-set test</th><th>Passed?</th></tr></thead><tbody>{grows}</tbody></table></div>
<p>Our own 2023-24 data showed +{D['mean_net_pips']:.1f} pips after costs over {D['pair_events']} events, but with only {D['clusters']} dates that is indistinguishable from luck (t = {D['t']:.2f}); the 23-year history with eight times as many events points the other way. <b>Decision: rejected. No strategy was built.</b></p></section>

<section class="card"><h2>Could a bigger currency limit (P1, $5,000) be used for real?</h2>
{"".join(svg2)}
<p>P1 is allowed for research simulations only. A sudden jump in price skips over stop-losses, so the planned $25 risk budget does not cap these losses. A 5% crash on a full $5,000 book loses $250, breaking both the $50 daily and the $150 overall stop.
To survive a 5% crash within the daily stop, the whole book must be <b>$1,000 or less</b>, which is P0. <b>P1 is not recommended for deployment.</b></p></section>

<section class="card"><h2>Side findings (not tested as trading ideas)</h2>
<p><b>Carry:</b> over 2000-2022, being long the higher-rate currency each week earned a small positive return for AUD (t {c1['AUDUSD']['spot_plus_financing']['t_iid']:.1f}) and NZD (t {c1['NZDUSD']['spot_plus_financing']['t_iid']:.1f}) including interest, but not for EUR or GBP. That mostly reflects holding AUD and NZD for long periods, with known crash risk. It would need its own locked-in test and the broker's real swap rates.</p>
<p><b>Swap:</b> the interest gap is worth only about 0.02-0.47 pips per night on a 0.01-lot position (2023-24); our cost model charges 0.5 pips. FundedNext does not publish its swap rates.</p></section>

<section class="card"><h2>What is still unknown</h2>
<p>Stellar Lite leverage (1:30 vs 1:100), minimum lot and step, forex commission, spreads and swap rates are not in any readable official text; the key tables are images. RBNZ's website blocks automated reading. Fed and Bank of England announcement times were not verified, so the test deliberately did not depend on them.</p></section>
<p class="lead">Generated by <code>src/make_v9_dashboard.py</code> from outputs/v9/event_study_results.json and p1_stress.json. Model: claude-opus-5-5.</p>
</main></body></html>"""
open(os.path.join(ROOT, "outputs", "RATE_RESEARCH_DASHBOARD.html"), "w", encoding="utf-8").write(html)
print("dashboard written", len(html))
