"""Builds POWER_SCREEN_REPORT.md, RESEARCH_PRIORITY_TOP10.md, POWER_SCREEN_DASHBOARD.html and finalises POWER_SCREEN.csv (adds sufficiency + top-10 columns).
Run after power_screen.py, power_tests.py, power_grid.py:  python -I build_phase4_docs.py"""
import os, sys, csv, json, html
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')); OUT = os.path.join(ROOT, 'outputs')
scr = json.load(open(os.path.join(OUT, 'phase4_data', 'screen.json'))); M = scr['mechanisms']
planted = list(csv.DictReader(open(os.path.join(OUT, 'phase4_data', 'planted_effect.csv')))); grid = list(csv.DictReader(open(os.path.join(OUT, 'phase4_data', 'power_grid.csv'))))
checks = json.load(open(os.path.join(OUT, 'phase4_data', 'checks.json')))
rows = list(csv.DictReader(open(os.path.join(OUT, 'POWER_SCREEN.csv'), encoding='utf-8')))

PE = {  # plain-English explanations
 'M01': 'Big banks tend to buy and sell dollars around fixed daily "fixing" times. Research says the dollar drifts one way into those times and back after them. If it were big enough, you could ride it. Our own 2023-24 test found the drift much smaller than the paper and smaller than trading costs.',
 'M02': 'Same idea as above but around the Tokyo fixing, mainly for the Australian and New Zealand dollars. The paper\'s size is about the same as the cost of trading, so even if real it would leave almost nothing.',
 'M03': 'Orders from traders pile up at round prices like 1.0800 (profit-taking) and just beyond them (stop-losses). That could make price bounce at round numbers or rush past them. The paper gives probabilities, not pips, so the size is unknown - but our data has enough events to measure it cheaply.',
 'M04': 'A made-up idea: yesterday\'s move partly reverses at the start of the new day. No research found that supports it.',
 'M05': 'Pairs like EUR/USD and GBP/USD usually move together; bet on the gap closing. No research read supports it, and two legs mean two trading costs.',
 'M06': 'Pension and fund managers hedge currency at month-end, which might push prices before the 4pm fix. The paper needs stock-market returns we do not have, and two years give only about 22 month-ends - far too few.',
 'M07': 'Prices jump when economic news (jobs, inflation) differs from forecasts. Well documented, but we have no calendar of releases or forecasts.',
 'M08': 'Currencies with high interest rates tend to earn a premium (the "carry trade"). We have no interest-rate or swap data, and only four pairs.',
 'M09': 'Track what big futures traders are holding each week (CFTC reports). We have no such data and found no source to verify the idea.',
 'M10': 'Net buying or selling pressure moves prices. Research is strong, but it needs real buy/sell trade data; our tick_volume does not say who was buying.',
 'M11': 'Options prices reveal how nervous the market is about up versus down moves. No options data here.',
 'M12': 'Look at individual price quotes and spreads second by second. Needs tick data that we do not have.',
 'M13': 'Read news text for sentiment. No news data here.',
 'M14': 'Commodity prices drive the Australian and New Zealand dollars. No commodity data here.',
 'M15': 'Banks publish "support and resistance" price levels that traders watch. We would have to guess the levels with formulas, which is a different thing.',
 'M16': 'Trade only when the market is busy so costs are small relative to moves. Tested already: helps cost per move but did not make the losing strategies profitable.',
 'M17': 'Measure whether the market has been trending or snapping back and trade accordingly. Tested already: no predictive power and hourly trading is eaten by costs.',
 'M18': 'After an unusually busy bar, price may snap back. Tested already: no.',
 'M19': 'Price pokes above yesterday\'s high then falls back: bet on a reversal. Tested already: loses before costs.',
 'M20': 'Currencies that have been rising for months tend to keep rising (momentum). The good evidence is for monthly horizons over decades and many currencies; our 2 years and 4 pairs cannot test that.',
 'M21': 'The usual chart-indicator rules (breakouts, moving averages, pivots). Research says simple rules stopped working long ago; our tests agree.',
 'M22': 'Variants of fading stretched prices in quiet hours. Already tested; same idea repeated.',
 'M23': 'Trade the first moves of the London or New York session. Research shows those hours are volatile, not which direction.',
 'M24': 'Prices might have habits by time of day or weekday. Only stock-market evidence; our FX test failed.',
 'M25': 'One currency pair leading another. No research; our test failed.',
 'M26': 'Common dollar moves across all pairs - a repeat of the fixing and momentum ideas.',
 'M27': 'Reacting to sudden big bars. Volatility is predictable but direction is not.',
 'M28': 'Tight ranges followed by breakouts. Volatility can be predicted but not direction.',
 'M29': 'Guessing buying/selling pressure from candle shapes. These are weak stand-ins for real order flow.',
 'M30': 'Machine-learning wrappers and sizing rules. These are methods, not a market reason; and lot size may not be raised.',
}
def suff(m):
    if m.get('N_usable') in (None, ''): return 'n/a'
    mde, c, cl = float(m['MDE80_alpha_adj']), float(m['cost_base_pips']), int(m['clusters'])
    if cl < 40 or mde > 4 * c: return 'INSUFFICIENT'
    if mde <= c: return 'SUFFICIENT (cost-sized effects detectable)'
    if mde <= 2 * c: return 'MARGINAL'
    return 'INSUFFICIENT'
for mid, m in M.items(): m['sufficiency'] = suff(m); m['plain'] = PE[mid]
cand = sorted([mid for mid in M if M[mid]['class'] in ('A', 'B', 'C')], key=lambda k: -M[k]['priority_score'])
top10 = cand[:10]
for i, mid in enumerate(top10, 1): M[mid]['top10_rank'] = i
# finalise POWER_SCREEN.csv
for r in rows:
    m = M[r['mechanism_id']]; r['sample_sufficiency'] = m['sufficiency']; r['top10_rank_of_mechanism'] = m.get('top10_rank', ''); r['plain_english'] = m['plain']
    r['caveat_effect_applied'] = 'Published EUR-pair effect applied to all pairs for $ estimate: optimistic upper bound' if r['mechanism_id'] == 'M01' and r['expected_gross_pips'] != 'UNKNOWN' else ''
cols = list(rows[0].keys())
with open(os.path.join(OUT, 'POWER_SCREEN.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(rows)
from collections import Counter
idea_cls = Counter(r['class'] for r in rows); mech_cls = Counter(m['class'] for m in M.values())
n_idea = len(rows); n_mech = len(M); n_distinct_sourced = sum(1 for m in M.values() if m['indep'] > 0 and m['evid'] >= 3)

def fm(x, d=2):
    try: return f'{float(x):.{d}f}'
    except: return str(x)
# ------------------------------------------------------------------------ REPORT
L = ['# POWER SCREEN REPORT (phase 4)', '', '> **Research feasibility is not demonstrated profitability.** Classes A-E are research priorities. No hypothesis here has been shown to make money; nothing was back-tested in this phase.', '',
     '## 1. What was done', f'- Audited all **{n_idea}** remaining ideas (S021-S100: 69 planned + 11 data-blocked) and collapsed them into **{n_mech} mechanisms**; only **{n_distinct_sourced}** of those are genuinely distinct *and* backed by a source with substantive evidence (evidence score >= 3.5 of 5). The "69 independent hypotheses" claim would be false: most are variants of generic indicators, repeats of tested clusters, or unsupported guesses.',
     '- Additional credibly sourced hypotheses beyond the registry: none that are testable. Sources newly verified (abstract level): Osler 2003 (round numbers), Evans-Lyons 2002 (order flow), Andersen-Bollerslev-Diebold-Vega 2003 (announcements), Menkhoff et al 2012 (carry); all but Osler are blocked by missing data and Osler gives probabilities not pips.',
     '- Full methods were inspected only for Krohn et al., Breedon-Ranaldo and Evans (see `research_downloads/`); everything else is abstract/summary level and is marked so in POWER_SCREEN.csv (`methods_inspected`).',
     '- Power: 2023-2024 bars only; cluster-robust (calendar-week) standard errors; Bonferroni alpha over the K distinct testable mechanisms; MDE at 80% and 90% power; planted-effect simulations; 11/11 verification checks (POWER_ANALYSIS_TESTS.md).', '',
     f'## 2. Classification results', f'Alpha: 0.05 unadjusted; **alpha_adj = 0.05/{scr["K"]} = {scr["alpha_adj"]:.4f}** (K = {", ".join(scr["distinct_testable"])}).', '',
     f'| Class | Meaning | Ideas | Mechanisms |', '|---|---|---|---|']
meaning = {'A': 'plausible, testable, sufficiently powered', 'B': 'plausible but needs more/different development data or effect calibration', 'C': 'interesting but blocked by missing research inputs', 'D': 'implausible under modelled costs', 'E': 'unsupported, duplicated or unsuitable'}
for c in 'ABCDE': L.append(f'| **{c}** | {meaning[c]} | {idea_cls.get(c,0)} | {mech_cls.get(c,0)} |')
L += ['', f'**There is no Class A hypothesis.** The two reasons: (1) only the fixing literature gives effect sizes convertible to pips, and those (about 2-4 pips gross) sit at or below the minimum detectable effect of a 2-year, 4-pair sample; (2) every other supported idea either lacks a pip-size effect or needs data we do not have.', '',
      '## 3. Mechanism table (distinct units)', '', '| Mech | Class | Mechanism | Source / methods read | Published gross (pips) | Cost base / stress (pips) | MDE80 / MDE90 (a_adj) | Events/yr | N usable / independent | Sample | Power status |', '|---|---|---|---|---|---|---|---|---|---|---|']
for mid in sorted(M, key=lambda k: (-{'A': 5, 'B': 4, 'C': 3, 'D': 2, 'E': 1}[M[k]['class']], -M[k]['priority_score'])):
    m = M[mid]; src = m.get('source_short') or ''
    L.append(f"| {mid} | {m['class']} | {m['name']} | {m['status'][:60]} | {m['expected_gross_pips']} | {fm(m.get('cost_base_pips'),2) if m.get('cost_base_pips') not in (None,'') else '-'} / {fm(m.get('cost_stress_pips'),2) if m.get('cost_stress_pips') not in (None,'') else '-'} | {m.get('MDE80_alpha_adj','-')} / {m.get('MDE90_alpha_adj','-')} | {m.get('events_per_year','-')} | {m.get('N_usable','-')} / {m.get('N_independent_effective','-')} | {m['sufficiency']} | {m['power_status'][:110]} |")
L += ['', '## 4. Economic viability (Task B)',
      f"- **Effect sizes are available in comparable units for only two mechanisms**, both from Krohn et al. (annualised % converted to pips with mean 2023-24 prices, 252 days): EUR post-London +6.87%/yr = {scr['effects_pips']['EUR_L']:.2f} pips/day and pre-ECB -8.87%/yr = {scr['effects_pips']['EUR_E']:.2f} pips/day; AUD -7.15%/yr = {scr['effects_pips']['AUD_PRE']:.2f} and NZD -8.53%/yr = {scr['effects_pips']['NZD_PRE']:.2f} pips/day before the Tokyo fix. Every other mechanism is **UNKNOWN**; none was invented.",
      '- **Minimum gross movement for positive after-cost expectancy** = the modelled cost per trade (base about 1.2-1.9 pips; stressed about 2.2-3.2 pips incl. spread x1.5, slippage and $0.07 commission). Monthly-horizon holds also need swap data (UNMODELLED), and gaps are handled by engine v2.',
      f"- Fix mechanism (M01): published EUR gross {M['M01']['expected_gross_pips']} pips vs base cost {M['M01']['cost_base_pips']} -> net about {M['M01']['expected_net_pips_base']} pips per trade in principle, but 2023-24 phase-3 data measured only +0.4 to +0.8 pips gross. Even at the published size, ~{int(float(M['M01']['events_per_year']))} trades a year at 0.01 lot would earn about ${M['M01']['annual_net_usd_at_published_effect_0.01lot']} a year (**an optimistic upper bound** since it applies the EUR size to all four pairs; AUD/NZD were negative in our data) = {M['M01']['annual_net_pct_of_5000']}% of $5,000, far below an 8% challenge target.",
      f"- Tokyo window (M02): published about {M['M02']['expected_gross_pips']} pips vs base cost {M['M02']['cost_base_pips']} and stressed {M['M02']['cost_stress_pips']}: Class D (not robust to stress).",
      '- **Position size on the provisional $5,000 account:** 0.01 lot = $0.10 per pip; stops of 25-70 pips risk $2.5-7 (0.05-0.14%). Minimum lot is not binding; lot size is NOT increased. The binding constraint is that small per-trade edges times 0.01 lot make tiny dollar results, so statistical significance of a ~1 pip edge would still be economically negligible for a funded-account target.',
      '- **Significance versus usefulness:** the high-N templates (M03 with 7,698 events, M17 with 49,709) can detect effects below cost, which is exactly the regime where a statistically real effect can be worthless; the planted-effect tables show gross effects of 0.5-1.0 pips detected while NET profitability is detected 0% of the time.', '',
      '## 5. Statistical power (Task C)', 'Generic MDE (80% power, alpha_adj) by events per year per pair (4 pairs) and holding horizon; cost about 1.4 pips:', '', '| hold bars | events/yr/pair | N | independent N | MDE80 | MDE90 | MDE80 (a=0.05) |', '|---|---|---|---|---|---|---|']
for g in grid: L.append(f"| {g['hold_bars']} | {g['events_per_year_per_pair']} | {g['N']} | {g['n_effective']} | {g['MDE80_alpha_adj']} | {g['MDE90_alpha_adj']} | {g['MDE80_alpha_0.05']} |")
L += ['', '- A 2-year, 4-pair sample can resolve cost-sized effects (about 1.4 pips) only for short holds (4-8 bars) with at least ~100-250 events per pair-year, and cannot resolve them for 24-96 bar holds at any frequency (the table saturates at 1.8-6.6 pips).',
      '- **NOT DETECTABLE WITH AVAILABLE DATA** (insufficient, not failed): M01 (published 2.95 pips vs MDE80 2.77: borderline; leg E MDE80 4.35 vs 3.77), M06 (88 events, 22 monthly clusters, MDE ~15 pips), M20 (104 monthly changes, 24 clusters, MDE ~111 pips), M05 and M02 marginal.',
      '- **FAILED ECONOMICALLY** (sample powerful enough, net negative): M17 (MDE80 0.25 pips, post-cost -1.48), M19 (MDE80 1.08, post-cost -1.72), M18 (MDE80 1.28, post-cost -1.60). Both statuses come from the phase-3 pre-registered tests.', '',
      '## 6. Limitations', '- Effect sizes in pips exist for only the fixing mechanisms and were converted from annual percentages in institutional indicative quotes of 1999-2019. MDE formulas are slightly optimistic (about 3 points of power at the nominal 80%). Template SDs are unconditional; real event samples can differ. Classes depend on my scoring weights (documented in RESEARCH_PRIORITY_TOP10.md); they are not statistical results. All sources except three were read at abstract level only. FundedNext limits remain unverified secondary figures.', '',
      '## 7. Decision for pre-registration (Task F)', '**No Class A hypothesis exists, therefore no strategy pre-registration was written and nothing was implemented.** The best-supported untested mechanism, M03 (round-number order clustering), is Class B: powered to detect cost-sized effects (MDE80 0.94 pips) but with an UNKNOWN effect size. See RESEARCH_PRIORITY_TOP10.md for its promotion path.']
open(os.path.join(OUT, 'POWER_SCREEN_REPORT.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')

# ------------------------------------------------------------------------ TOP10
T = ['# RESEARCH PRIORITY TOP 10 (distinct mechanisms)', '', '> Ranking is for research prioritisation only. It is not evidence of profitability, and no item has a demonstrated after-cost edge.', '',
     'Scoring (0-5 each, weights in brackets): evidence quality [0.30] (full-text FX peer-reviewed 5, abstract-level FX 3.5-4, analogy 1.5-2, none 0.5); data availability [0.15] (testable 5, proxy-only 2, blocked 0); estimated after-cost potential [0.20] ((published gross - cost)/cost x 2.5 capped; unknown = 1.5; blocked = 0.5); statistical power [0.15] (5 x min(1, effect-or-cost / MDE80)); executability on the $5,000 account [0.10] (intraday flat = 4, multi-day or swap = 3, blocked = 1); independence from tested mechanisms [0.10] (never tested 5, tested = 1, duplicate = 0). Only Class A-C mechanisms are ranked: D (implausible under costs) and E (unsupported/duplicate/tested-and-failed) are excluded by definition.', '',
     '| Rank | Mech | Class | Mechanism | Score | Evidence | Data | After-cost | Power | Executability | Independence |', '|---|---|---|---|---|---|---|---|---|---|---|']
for mid in top10:
    m = M[mid]; T.append(f"| {m['top10_rank']} | {mid} | {m['class']} | {m['name']} | {m['priority_score']} | {m['score_evidence']} | {m['score_data']} | {m['score_after_cost']} | {m['score_power']} | {m['score_executability']} | {m['score_independence']} |")
T += ['', '## Notes per item', '']
for mid in top10:
    m = M[mid]; T += [f"### {m['top10_rank']}. {mid} - {m['name']} (Class {m['class']})", f"- **Plain English:** {m['plain']}", f"- **Status:** {m['status']}", f"- **Why this class:** {m['class_reason']}",
                      f"- **Effect / power:** published gross {m['expected_gross_pips']}; {m['power_status']}" + (f"; N={m.get('N_usable')}, independent N={m.get('N_independent_effective')}, MDE80={m.get('MDE80_alpha_adj')} pips, cost={m.get('cost_base_pips')} pips." if m.get('N_usable') not in (None, '') else '.'), '']
T += ['## What would move items up', '- **M03 (rank 2)**: the only untested, source-backed mechanism that can be examined with current data. Its effect size is UNKNOWN; the sample can detect effects of about 0.94 pips or more. DRAFT (not registered, not authorised, Class B): an unconditional event study of the 8-bar return after touches (+-1 pip) of 50-pip round numbers, bounce vs continuation, 2023 vs 2024 and week-block CI. If the net-of-cost mean is positive with CI99 lower bound > 0 it would become Class A. No strategy is to be written before that.',
      '- **M01 (rank 1)**: needs data from other periods (2018-2022 and earlier) or tick bid/ask to see whether the 2.9-3.8 pip published size exists at all in this broker data.',
      '- **M20, M06**: need years of history and more currencies; no amount of M15 data from 2023-2024 helps.',
      '- **M07, M08, M10, M12**: need the specific datasets listed in DATA_REQUIREMENTS.md.', '', '## Why M02 (Tokyo fix) is not in the top 10', 'Published size about 1.97 pips is below the stressed cost, so it is Class D; it is excluded from ranking by rule (it would otherwise place third).']
open(os.path.join(OUT, 'RESEARCH_PRIORITY_TOP10.md'), 'w', encoding='utf-8').write('\n'.join(T) + '\n')

# ------------------------------------------------------------------------ DASHBOARD
data = {'alpha_adj': scr['alpha_adj'], 'K': scr['K'], 'mech': [dict(id=mid, **{k: v for k, v in m.items() if k not in ('class_reason',)}, class_reason=m['class_reason']) for mid, m in M.items()],
        'ideas': [{k: r[k] for k in ('idea_id', 'idea', 'mechanism_id', 'class', 'distinctness', 'testable_with_authorised_development_data')} for r in rows],
        'planted': planted, 'grid': grid, 'checks': checks, 'templates': scr['templates'], 'effects': scr['effects_pips'], 'counts': {'ideas': dict(idea_cls), 'mech': dict(mech_cls)}}
TEMPLATE = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'dashboard_template.html'), encoding='utf-8').read()
open(os.path.join(OUT, 'POWER_SCREEN_DASHBOARD.html'), 'w', encoding='utf-8').write(TEMPLATE.replace('/*__DATA__*/null', json.dumps(data, default=str)))
print('built; ideas', dict(idea_cls), 'mech', dict(mech_cls), 'top10', top10)
