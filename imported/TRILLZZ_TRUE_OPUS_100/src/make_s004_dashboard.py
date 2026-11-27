"""Offline beginner dashboard for batch 6 (S004 month-end equity hedging). Reads outputs/s004/s004_power_gate.json only.
Writes outputs/S004_BEGINNER_DASHBOARD.html (no network, no external scripts)."""
import html
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "outputs", "s004", "s004_power_gate.json")
OUT = os.path.join(ROOT, "outputs", "S004_BEGINNER_DASHBOARD.html")


def bar(label, v, vmax, cls, tip):
    return (f'<div class="br"><span class="bl">{label}</span><span class="bt"><span class="bf {cls}" style="width:{100*v/vmax:.1f}%" '
            f'title="{html.escape(tip)}"></span></span><span class="bv">{v:.1f}</span></div>')


def main():
    g = json.load(open(G))
    per = g["per_pair"]
    cards = []
    for s, p in per.items():
        vmax = max(p["ceiling_10pct_equity_move_pips"], p["MDE_net_24_months_pips"] + p["round_trip_cost_BASE_pips"]) * 1.08
        cards.append(f"""<div class="card"><h4>{s}</h4>
{bar("Trading cost", p["round_trip_cost_BASE_pips"], vmax, "cost", f"Spread + slippage + commission: {p['round_trip_cost_BASE_pips']:.2f} pips")}
{bar("Noise to beat (24 months)", p["MDE_net_24_months_pips"], vmax, "need", f"Smallest edge 24 month-ends can detect: {p['MDE_net_24_months_pips']:.2f} pips")}
{bar("Paper's effect, extreme month", p["ceiling_10pct_equity_move_pips"], vmax, "ceil", f"A 10% equity month gives 14 bps: {p['ceiling_10pct_equity_move_pips']:.2f} pips")}
<p class="small">Fix-hour moves typically swing about {p['rms_fix_hour_return_pips']:.0f} pips. A test would need about {p['independent_months_needed']} independent month-ends; we have {g['independent_month_ends']}.</p></div>""")
    blocks = "".join(f'<span class="{"ok" if v else "no"}">{k}: {"daily data found" if v else "no free daily data"}</span>'
                     for k, v in g["Q3_equity_daily_blocks"].items())
    rows = [("Q1", "Enough independent month-ends (need 60)", g["Q1_pass"], f"{g['independent_month_ends']} in 2023-24; four currencies on the same day count once"),
            ("Q2", "FX prices just before the fix", g["Q2_pass"], "Project candles cover every month-end 3-4 pm London hour"),
            ("Q3", "Daily stock-market data for every currency", g["Q3_pass"], "Only the US has a free, usable daily index"),
            ("Q4a", "Effect bigger than trading costs", g["Q4a_pass"], "Yes, if the paper's extreme-month size is real"),
            ("Q4b", "Detectable with 24 months", g["Q4b_pass"], "Only for EUR and GBP, and only at the generous ceiling")]
    trs = "".join(f'<tr><td>{k}</td><td>{d}</td><td class="{"ok" if ok else "no"}">{"PASS" if ok else "FAIL"}</td><td>{html.escape(n)}</td></tr>' for k, d, ok, n in rows)
    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Month-End Hedging Check</title><style>
:root{{--bg:#fbfaf7;--card:#fff;--ink:#1f2328;--muted:#5b616b;--line:#e3e0d8;--a:#3a6ea5;--b:#a8c1dc;--c:#7a7f87;--bad:#b42318;--badbg:#fef3f2;--ok:#1a7f37}}
@media (prefers-color-scheme:dark){{:root:not([data-theme="light"]){{--bg:#16181c;--card:#1f2228;--ink:#e8e6e1;--muted:#a2a7b0;--line:#33363d;--a:#7fa9d6;--b:#3f5f82;--c:#8b9099;--bad:#f97066;--badbg:#3a1d1b;--ok:#4ac26b}}}}
:root[data-theme="dark"]{{--bg:#16181c;--card:#1f2228;--ink:#e8e6e1;--muted:#a2a7b0;--line:#33363d;--a:#7fa9d6;--b:#3f5f82;--c:#8b9099;--bad:#f97066;--badbg:#3a1d1b;--ok:#4ac26b}}
body{{margin:0;background:var(--bg);color:var(--ink);font:15px/1.55 system-ui,-apple-system,Segoe UI,sans-serif}}
main{{max-width:1040px;margin:0 auto;padding:24px 16px 64px}}h1{{font-size:26px;margin:0 0 4px}}h2{{font-size:19px;margin:32px 0 8px}}h4{{margin:0 0 8px;font-size:14px}}
.small{{color:var(--muted);font-size:13px}}.verdict{{border:2px solid var(--bad);background:var(--badbg);border-radius:8px;padding:14px 16px;margin:16px 0}}
.steps{{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:10px}}.step{{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:10px 12px}}
.step b{{display:block;font-size:13px;color:var(--muted)}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:12px}}.card{{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:12px 14px}}
.br{{display:grid;grid-template-columns:170px 1fr 40px;gap:8px;align-items:center;margin:4px 0;font-size:13px}}.bt{{height:12px}}
.bf{{display:block;height:12px;border-radius:0 4px 4px 0}}.cost{{background:var(--b)}}.need{{background:var(--a)}}.ceil{{background:var(--c)}}.bv{{text-align:right;font-variant-numeric:tabular-nums}}
table{{border-collapse:collapse;width:100%;background:var(--card);font-size:14px}}td,th{{border-bottom:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:top}}
.ok{{color:var(--ok);font-weight:600}}.no{{color:var(--bad);font-weight:600}}.chips span{{display:inline-block;border:1px solid var(--line);border-radius:999px;padding:2px 10px;margin:4px 6px 0 0;font-size:13px}}.tw{{overflow-x:auto}}
</style></head><body><main>
<h1>Month-end hedging flows: can we test it?</h1>
<p class="small">TRILLZZ TRUE OPUS · batch 6 · S004 · 2026-11-20 · research only · development data 2023-24 · no 2025-26 FX prices used</p>
<div class="verdict"><b>Power gate FAILED</b> ({", ".join(g["failed_conditions"])}). We stopped before looking at any strategy result: no returns computed, no strategy built. S004 stays <b>BLOCKED</b>.</div>

<h2>1 · The idea in plain words</h2>
<div class="steps">
<div class="step"><b>Step 1</b>Big funds own foreign shares and hedge the currency risk.</div>
<div class="step"><b>Step 2</b>If those shares rose this month, the hedge is too small, so they must sell more of that currency.</div>
<div class="step"><b>Step 3</b>Most re-hedge once a month, on the last business day, at the 4 pm London "fix".</div>
<div class="step"><b>Step 4</b>So a currency whose stock market did well should dip between 3 and 4 pm London that day.</div></div>
<p class="small">Source: Melvin and Prins (draft 2013, read in full; published 2015, paywalled). Their estimate: a 10% stock-market outperformance gives about 0.14% currency weakness in that hour. It is different from the rejected "fix pattern" ideas S003 and S013, because the signal comes from stock markets known the day before.</p>

<h2>2 · The checklist</h2>
<div class="tw"><table><tr><th></th><th>Question</th><th>Result</th><th>Why</th></tr>{trs}</table></div>

<h2>3 · Stock-market data we could legally get for free</h2>
<div class="chips">{blocks}</div>
<p class="small">The test compares each country's stock market with the others, so all five are needed. The ECB only offers monthly averages for Europe, and the RBA only month-end values for Australia. No free official daily data was found for the UK or New Zealand.</p>

<h2>4 · Cost, noise and the paper's effect, per currency pair (pips)</h2>
<div class="grid">{''.join(cards)}</div>
<p class="small">A test is only convincing if the effect is bigger than <i>cost + noise to beat</i>. The grey bar is the effect in an unusually big 10% stock month; ordinary months are a fraction of that. Spreads are HistData quotes (third-party, not FundedNext).</p>

<h2>5 · What would unblock it</h2>
<ul><li>A free, legally usable <b>daily</b> stock-index source for the euro area, UK, Australia and New Zealand up to 2024.</li>
<li>At least <b>60 month-ends</b> of intraday FX with bid/ask (about 2020-2024). Free data exists, but using pre-2023 years needs an owner decision.</li></ul>
<p class="small">Gate preregistration sha256 {g['preregistration_sha256'][:16]}… · source: outputs/s004/s004_power_gate.json</p>
</main></body></html>"""
    open(OUT, "w", encoding="utf-8").write(page)
    print("wrote", OUT, len(page))


if __name__ == "__main__":
    main()
