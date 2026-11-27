"""Offline beginner dashboard for the batch-8 currency-value gate. Reads outputs/b8/value_power.json and value_account.json.
Writes outputs/VALUE_BEGINNER_DASHBOARD.html."""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B8 = os.path.join(ROOT, "outputs", "b8")
OUT = os.path.join(ROOT, "outputs", "VALUE_BEGINNER_DASHBOARD.html")


def main():
    pw = json.load(open(os.path.join(B8, "value_power.json")))
    ac = json.load(open(os.path.join(B8, "value_account.json")))
    need = pw["thresholds"]["binding_t"]
    A = pw["model_A"]["primary_1999_2024_4ccy"]
    Bbest = pw["model_B"]["primary_1999_2024_4ccy"]["HL3_phi1"]
    vmax = need * 1.12
    rows = ""
    for h in ("3", "6", "12", "24", "36"):
        for lab, v, cls in (("Value across currencies (paper's evidence)", A[h]["expected_t"], "a"), ("Slow return to fair value (best case)", Bbest[h]["expected_t"], "b")):
            rows += (f'<div class="br"><span class="bl">{h} months · {lab}</span><span class="bt"><span class="bf {cls}" style="width:{100*v/vmax:.1f}%" '
                     f'title="Expected t = {v:.2f}"></span><span class="line" style="left:{100*need/vmax:.1f}%"></span></span><span class="bv">{v:.2f}</span></div>')
    eur = ac["per_pair"]["EURUSD"]["horizons"]
    acc = "".join(f"<tr><td>{h} months</td><td>{eur[h]['stop_room_pips_after_cost_and_swap']:.0f} pips</td><td>{100*eur[h]['P_stop_hit_before_horizon']:.0f}%</td>"
                  f"<td>{100*ac['P1_book']['4_legs_same_direction_vs_USD'][f'P_reach_minus_150_within_{h}m']:.0f}% / {100*ac['P1_book']['2_long_2_short_cross_section'][f'P_reach_minus_150_within_{h}m']:.0f}%</td></tr>"
                  for h in ("3", "6", "12", "24", "36"))
    ph = ac["phase1_target"]
    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Currency Value Check</title><style>
:root{{--bg:#fbfaf7;--card:#fff;--ink:#1f2328;--muted:#5b616b;--line:#e3e0d8;--a:#3a6ea5;--b:#a8c1dc;--need:#b42318;--bad:#b42318;--badbg:#fef3f2}}
@media (prefers-color-scheme:dark){{:root:not([data-theme="light"]){{--bg:#16181c;--card:#1f2228;--ink:#e8e6e1;--muted:#a2a7b0;--line:#33363d;--a:#7fa9d6;--b:#3f5f82;--need:#f97066;--bad:#f97066;--badbg:#3a1d1b}}}}
:root[data-theme="dark"]{{--bg:#16181c;--card:#1f2228;--ink:#e8e6e1;--muted:#a2a7b0;--line:#33363d;--a:#7fa9d6;--b:#3f5f82;--need:#f97066;--bad:#f97066;--badbg:#3a1d1b}}
body{{margin:0;background:var(--bg);color:var(--ink);font:15px/1.55 system-ui,-apple-system,Segoe UI,sans-serif}}
main{{max-width:1000px;margin:0 auto;padding:24px 16px 64px}}h1{{font-size:26px;margin:0 0 4px}}h2{{font-size:19px;margin:32px 0 8px}}
.small{{color:var(--muted);font-size:13px}}.verdict{{border:2px solid var(--bad);background:var(--badbg);border-radius:8px;padding:14px 16px;margin:16px 0}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:12px 14px}}
.br{{display:grid;grid-template-columns:minmax(150px,330px) 1fr 44px;gap:8px;align-items:center;margin:4px 0;font-size:13px}}
.bt{{position:relative;height:14px}}.bf{{display:block;height:14px;border-radius:0 4px 4px 0}}.bf.a{{background:var(--a)}}.bf.b{{background:var(--b)}}
.line{{position:absolute;top:-3px;bottom:-3px;width:2px;background:var(--need)}}.bv{{text-align:right;font-variant-numeric:tabular-nums}}
table{{border-collapse:collapse;width:100%;background:var(--card);font-size:14px}}td,th{{border-bottom:1px solid var(--line);padding:6px 8px;text-align:left}}.tw{{overflow-x:auto}}
</style></head><body><main>
<h1>Currency value: worth testing on our account?</h1>
<p class="small">TRILLZZ TRUE OPUS · batch 8 · 2026-11-20 · research only · no 2025-26 data · no returns tested · no strategy built</p>
<div class="verdict"><b>Verdict B: not enough evidence possible.</b> With only four currency pairs that all share the US dollar, even 26 years of data can't reliably detect the effect. Separately, holding positions for months doesn't fit the account's $12.50-per-trade stop or the unknown overnight swap costs.</div>

<h2>1 · The idea in plain words</h2>
<div class="card">Currencies that have become "cheap" in real terms (prices adjusted) tend to earn a bit more over the next year or so than "expensive" ones. Researchers (Menkhoff, Sarno, Schmeling &amp; Schrimpf) found this across <b>22 currencies</b> from 1970 to 2014, with a Sharpe ratio of about 0.5. Their stronger version needs economic data that wasn't known in real time, so we can't use it honestly.</div>

<h2>2 · Could a test on our 4 pairs detect it?</h2>
<div class="card">{rows}<p class="small">Bars show the expected test strength (t-statistic) if the effect is as large as the research suggests. The red line ({need:.2f}) is what's needed to be convincing after the 20+ ideas this project has already tried. The four pairs move together (correlation {pw['crosspair_corr_monthly']:.2f}), so they count as only about {pw['m_eff']:.2f} independent pairs.</p></div>

<h2>3 · Would it fit the account? (EURUSD, one 0.01 lot)</h2>
<div class="tw"><table><tr><th>Holding time</th><th>Room left in the $12.50 stop after costs and swaps</th><th>Chance the stop is hit first</th><th>Chance a 4-leg book hits −$150 (same direction / long-short)</th></tr>{acc}</table></div>
<p class="small">Assumes swaps of 0.5 pip a night (real swaps are unknown). On the optimistic research numbers, a long-short book would earn about ${ph['expected_usd_per_year_P1_cross_section']:.0f} a year before swaps: about {ph['years_to_400_before_swaps']:.0f} years to reach the $400 Phase-1 target, and less than zero after swaps.</p>

<h2>4 · Recommendation</h2>
<ul><li>Don't register or test this idea now.</li>
<li>Pause the search for slow macro strategies until we have: verified broker costs and swaps, a wider set of currencies, or better point-in-time data.</li></ul>
<p class="small">Sources: outputs/b8/value_power.json · value_account.json · power preregistration sha256 {pw['preregistration_sha256'][:16]}…</p>
</main></body></html>"""
    open(OUT, "w", encoding="utf-8").write(page)
    print("wrote", OUT, len(page))


if __name__ == "__main__":
    main()
