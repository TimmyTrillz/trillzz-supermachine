"""Offline beginner dashboard for batch 7. Reads outputs/b7/*.json only. Writes outputs/HISTORICAL_EXTENSION_DASHBOARD.html."""
import html
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B7 = os.path.join(ROOT, "outputs", "b7")
OUT = os.path.join(ROOT, "outputs", "HISTORICAL_EXTENSION_DASHBOARD.html")


def bar(label, v, vmax, cls, tip):
    return (f'<div class="br"><span class="bl">{label}</span><span class="bt"><span class="bf {cls}" style="width:{max(0.6, 100*abs(v)/vmax):.1f}%" '
            f'title="{html.escape(tip)}"></span></span><span class="bv">{v:+.1f}</span></div>')


def main():
    pw = json.load(open(os.path.join(B7, "s004_power_reassessment.json")))
    hz = json.load(open(os.path.join(B7, "horizon_power.json")))
    fc = json.load(open(os.path.join(B7, "fomc_clock_test.json")))
    inv = json.load(open(os.path.join(B7, "inventory.json")))
    cards = []
    for pair, p in pw["per_pair"].items():
        vmax = max(p["expected_gross_pips_per_trade_mean"], p["round_trip_cost_BASE_pips"], p["MDE_net_pips_84m"]) * 1.08
        cards.append(f"""<div class="card"><h4>{pair}</h4>
{bar("Expected move (typical month)", p["expected_gross_pips_per_trade_mean"], vmax, "gross", "Paper's effect applied to the actual equity gaps, assumed true")}
{bar("Trading cost", p["round_trip_cost_BASE_pips"], vmax, "cost", "Spread + slippage + $0.14 commission at 0.01 lot")}
{bar("Noise to beat (84 months)", p["MDE_net_pips_84m"], vmax, "need", "Smallest edge 84 month-ends could detect")}
<p class="small">Typical stock-market gap vs the US: {100*p['abs_rel_equity_median']:.1f}% (the paper's example is 10%). Expected profit after costs: <b>{p['expected_net_pips_per_trade_mean_BASE']:+.1f} pips</b> per trade, about ${0.1*p['expected_net_pips_per_trade_mean_BASE']:+.2f} at 0.01 lot.</p></div>""")
    hrows = ""
    for name in ("1h (2023-24 candles, every hour)", "1 day (2023-24 candles)", "1 week (H.10 1999-2022)", "1 month (H.10 1999-2022)"):
        e = hz["EURUSD"][name]; a = hz["AUDUSD"][name]
        hrows += f"<tr><td>{name.split(' (')[0]}</td><td>{e['rms_pips']:.0f}</td><td>{100*e['cost_over_sd']:.0f}% / {100*a['cost_over_sd']:.0f}%</td><td>{e['obs']:,}</td><td>{e['required_gross_sharpe_per_trade']:.2f}</td></tr>"
    frows = "".join(f"<tr><td>{y}</td><td>{', '.join(f'{k} ×{n}' for k, n in v.items())}</td></tr>" for y, v in sorted(fc.items()))
    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Historical Extension Check</title><style>
:root{{--bg:#fbfaf7;--card:#fff;--ink:#1f2328;--muted:#5b616b;--line:#e3e0d8;--a:#3a6ea5;--b:#a8c1dc;--c:#7a7f87;--bad:#b42318;--badbg:#fef3f2}}
@media (prefers-color-scheme:dark){{:root:not([data-theme="light"]){{--bg:#16181c;--card:#1f2228;--ink:#e8e6e1;--muted:#a2a7b0;--line:#33363d;--a:#7fa9d6;--b:#3f5f82;--c:#8b9099;--bad:#f97066;--badbg:#3a1d1b}}}}
:root[data-theme="dark"]{{--bg:#16181c;--card:#1f2228;--ink:#e8e6e1;--muted:#a2a7b0;--line:#33363d;--a:#7fa9d6;--b:#3f5f82;--c:#8b9099;--bad:#f97066;--badbg:#3a1d1b}}
body{{margin:0;background:var(--bg);color:var(--ink);font:15px/1.55 system-ui,-apple-system,Segoe UI,sans-serif}}
main{{max-width:1040px;margin:0 auto;padding:24px 16px 64px}}h1{{font-size:26px;margin:0 0 4px}}h2{{font-size:19px;margin:32px 0 8px}}h4{{margin:0 0 8px;font-size:14px}}
.small{{color:var(--muted);font-size:13px}}.verdict{{border:2px solid var(--bad);background:var(--badbg);border-radius:8px;padding:14px 16px;margin:16px 0}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:12px}}.card{{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:12px 14px}}
.br{{display:grid;grid-template-columns:190px 1fr 44px;gap:8px;align-items:center;margin:4px 0;font-size:13px}}.bt{{height:12px}}
.bf{{display:block;height:12px;border-radius:0 4px 4px 0}}.gross{{background:var(--a)}}.cost{{background:var(--b)}}.need{{background:var(--c)}}.bv{{text-align:right;font-variant-numeric:tabular-nums}}
table{{border-collapse:collapse;width:100%;background:var(--card);font-size:14px}}td,th{{border-bottom:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:top}}.tw{{overflow-x:auto}}
</style></head><body><main>
<h1>Does more history rescue the month-end idea?</h1>
<p class="small">TRILLZZ TRUE OPUS · batch 7 · 2026-11-20 · research only · 2018-22 is extra development data (partly seen before), not a holdout · no 2025-26 FX prices</p>
<div class="verdict"><b>No.</b> S004 stays <b>BLOCKED</b>. The stock-market data it needs isn't freely and legally available for four of the five countries, and even if it were, the expected profit per trade is close to zero after costs. Nothing was traded, bought or downloaded in bulk ({inv['missing']} tick files, about {inv['est_missing_download_gb']:.1f} GB, deliberately <i>not</i> fetched).</div>

<h2>1 · The missing ingredient: daily stock-market data</h2>
<div class="tw"><table><tr><th>Country</th><th>What we found</th><th>Why it can't be used</th></tr>
<tr><td>US</td><td>S&amp;P 500 on FRED (daily)</td><td>Fits, but the owner's permission is needed beyond personal use</td></tr>
<tr><td>Euro area, UK, Australia, NZ</td><td>Nasdaq country indices on FRED (daily)</td><td>Priced in <b>US dollars</b> (so they already contain the currency move), close times unknown, owner pre-approval required</td></tr>
<tr><td>Official alternatives</td><td>ECB (monthly averages), RBA (month-end), STOXX / FTSE / NZX (licensed)</td><td>Wrong frequency or paid licence</td></tr></table></div>

<h2>2 · Even with the data: the expected profit, per pair (pips)</h2>
<div class="grid">{''.join(cards)}</div>
<p class="small">Assumes the paper's effect is fully real today (optimistic). With 84 month-ends a pooled test would expect t ≈ {pw['expected_panel_t_84m_approx']:.2f}; reliable detection needs about 3.3. The four currencies move together at the fix, so a month counts as about {pw['effective_independent_pairs_per_month']:.1f} independent observations, not 4.</p>

<h2>3 · Why short-term trading struggles at 0.01 lot</h2>
<div class="tw"><table><tr><th>Holding time</th><th>Typical EURUSD move (pips)</th><th>Cost as share of the move (EUR / AUD)</th><th>Observations</th><th>Edge needed per trade (Sharpe)</th></tr>{hrows}</table></div>
<p class="small">Fixed costs (about 2-3 pips) eat a quarter or more of an hourly move but only 1-3% of a weekly one. That's why the next ideas focus on slower, weekly-to-monthly mechanisms (NEXT_RESEARCH_PRIORITIES.md).</p>

<h2>4 · Is the tick-data clock right? (independent check with Fed announcements)</h2>
<div class="tw"><table><tr><th>Year</th><th>Where the 2 pm New York FOMC spike appears in the raw stamps</th></tr>{frows}</table></div>
<p class="small">Confirms the existing rule: 2018 files use New York time, 2019 onward European daylight-saving dates. Late-October weeks 2018-22 remain unchecked (no files).</p>
</main></body></html>"""
    open(OUT, "w", encoding="utf-8").write(page)
    print("wrote", OUT, len(page))


if __name__ == "__main__":
    main()
