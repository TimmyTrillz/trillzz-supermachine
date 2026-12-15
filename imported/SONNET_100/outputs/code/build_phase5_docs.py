"""Builds M03_STATISTICAL_REPORT.md, M03_VISUAL_DASHBOARD.html, M03_INDEPENDENT_VERDICT.md, UPDATED_FINAL_STATUS.md from the diagnostic outputs. Run after m03_diagnostic.py, m03_power.py, m03_verify.py."""
import os, sys, csv, json, shutil, hashlib, datetime as dt
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')); OUT = os.path.join(ROOT, 'outputs')
rows = list(csv.DictReader(open(os.path.join(OUT, 'M03_EVENT_RESULTS.csv'), encoding='utf-8')))
dash = json.load(open(os.path.join(OUT, 'phase5_data', 'm03_dash.json'))); power = json.load(open(os.path.join(OUT, 'phase5_data', 'm03_power.json')))
ver = json.load(open(os.path.join(OUT, 'phase5_data', 'm03_verify.json'))); pc = list(csv.DictReader(open(os.path.join(OUT, 'phase5_data', 'power_corrected.csv'))))
run1 = {r['analysis_id']: r for r in csv.DictReader(open(os.path.join(OUT, 'phase5_data', 'M03_EVENT_RESULTS_run1_float_boundary_defect.csv')))}
reg_ok = hashlib.sha256(open(os.path.join(OUT, 'M03_FROZEN_REGISTER.md'), 'rb').read()).hexdigest() == open(os.path.join(OUT, 'M03_FROZEN_REGISTER.sha256')).read().split()[0]
R = {r['analysis_id']: r for r in rows}; P = R['P0']
def fl(x): return float(x)
def f(x, d=2):
    try: return f'{float(x):.{d}f}'
    except: return '-'
P1 = P['P1_net_positive_all_criteria'] == 'True'; P2 = P['P2_excess_over_control'] == 'True'
pm = power['primary_mean_test']; mde80 = fl(pm['calibrated_MDE80_adj']); cost = fl(pm['mean_cost_base'])
if P1 and P2: verdict = 'SUPPORTED (diagnostic)'
elif P2: verdict = 'ROUND NUMBERS DIFFER BUT NOT NET-EXPLOITABLE'
elif P1: verdict = 'NET POSITIVE BUT NOT ROUND-NUMBER-SPECIFIC'
elif mde80 <= cost: verdict = 'NOT SUPPORTED (adequately powered)'
else: verdict = 'INCONCLUSIVE (underpowered)'
vtext = (f"Fading first touches of round prices (endings 00/50) during New York hours lost {f(-fl(P['net_mean']))} pips per event after cost (gross {f(P['gross_mean'])}, cost {f(P['cost_base_mean'])}), negative in both years; "
         f"the excess over ordinary prices was {f(P['excess_gross'])} pips (95% CI {f(P['excess_ci95_lo'])} to {f(P['excess_ci95_hi'])}). A cost-sized effect (MDE80 {f(mde80)} < cost {f(cost)} pips) would have been detected. No support for a tradable round-number bounce.")
# QC items
qc = [{'name': 'Frozen register hash matches at run time', 'ok': reg_ok, 'detail': 'sha256 ' + open(os.path.join(OUT, 'M03_FROZEN_REGISTER.sha256')).read().split()[0][:16] + '...'},
      {'name': 'Independent re-implementation (integer price points, no shared code) reproduces events and means', 'ok': bool(ver['all_match']), 'detail': f"round n {ver['independent_n_round']} vs {ver['main_n_round']}, control n {ver['independent_n_control']} vs {ver['main_n_control']}, identical event sets: {ver['same_event_set_round']} / {ver['same_event_set_control']}"},
      {'name': 'FIRST RUN DEFECT (disclosed): float-pip boundary handling', 'ok': False, 'detail': f"first run gave n=1806 vs independent 1811; cause: float rounding at the exact +-1 pip tolerance edge; fixed to integer points; run-1 files kept (phase5_data/*run1*). Conclusion unchanged: run-1 net {f(run1['P0']['net_mean'])} vs final {f(P['net_mean'])}, excess {f(run1['P0']['excess_gross'])} vs {f(P['excess_gross'])}"},
      {'name': 'Calibrated MDE achieves its nominal power on fresh resamples', 'ok': abs(fl(pm['power_at_calibrated_MDE80_fresh_resamples']) - 0.8) < 0.03, 'detail': f"MDE80 {f(pm['calibrated_MDE80_adj'],3)} -> detection {f(pm['power_at_calibrated_MDE80_fresh_resamples'],3)}; excess-test MDE80 {f(power['excess_MDE80_adj'],3)} -> {f(power['excess_power_at_cal80_check'],3)}"}]
dash.update({'verdict': verdict, 'verdict_text': vtext, 'power': power, 'verify': ver, 'qc': qc})
tmpl = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm03_dashboard_template.html'), encoding='utf-8').read()
open(os.path.join(OUT, 'M03_VISUAL_DASHBOARD.html'), 'w', encoding='utf-8').write(tmpl.replace('/*__DATA__*/null', json.dumps(dash, default=str)))

# exploratory summary
expl = [r for r in rows if r['tier'] == 'EXPLORATORY' and r.get('excess_ci95_lo', '') != '']
pos = [r['analysis_id'] for r in expl if fl(r['excess_ci95_lo']) > 0]; neg = [r['analysis_id'] for r in expl if fl(r['excess_ci95_hi']) < 0]
netpos = [r['analysis_id'] for r in rows if r.get('net_mean', '') != '' and fl(r['net_mean']) > 0]
grosspos95 = [r['analysis_id'] for r in rows if r.get('gross_ci95_lo', '') != '' and fl(r['gross_ci95_lo']) > 0]

# ------------------------------------------------------------------ STATISTICAL REPORT
L = ['# M03 STATISTICAL REPORT - round-number event study (diagnostic only)', '',
     '> Not a strategy and not a profit claim. Costs are modelled; data are 2023-2024 M15 bid bars for AUDUSD, NZDUSD, EURUSD, GBPUSD; the frozen register (`M03_FROZEN_REGISTER.md`, SHA-256 verified at run time) fixed the primary definition before any return was computed.', '',
     f'## Verdict: {verdict}', vtext, '', '## 1. Research basis (Task 1)',
     'Full texts read: Osler, *Currency Orders and Exchange-Rate Dynamics* (NY Fed SR 125, Mar 2001) and *Stop-Loss Orders and Price Cascades in Currency Markets* (SR 150, Jun 2002), saved in `research_downloads/`.',
     '- **Documented:** 9,667 stop-loss/take-profit orders at one large dealing bank (Sep 1999 - Apr 2000); take-profit orders cluster AT round numbers (00 strongest, then 50), stop-loss orders just beyond; Reuters minute quotes, NY hours, 1996-98, three pairs; level "reached" within 0.01%; reversal frequency at round numbers 59.3% vs 54.8% at arbitrary numbers (USD/DEM), excess 15-minute move after crossing 0.061% vs 0.054%; significant for hours, not days; USD/GBP reversal not significant.',
     '- **Assumptions needed with OHLC bars (not documented):** M15 bars instead of minute quotes; a fixed 1-pip tolerance; a causal rule for classifying touch/break/failed-break from the touch bar (the paper classifies using the price 15 minutes later); broker clock mapping NY 09:00-16:00 = broker 16:00-23:00; persistence of 1999-2000 order clustering into 2023-24 (untestable: no order data); the paper reports no trading costs and no pip-denominated directional edge, so **the expected comparable pip effect is UNKNOWN**.', '',
     '## 2. Primary result (frozen definition)',
     'TOUCH of a level (multiples of 50 pips) within +-1 pip, approached from the side of the prior bar close, no trade-through; broker 16:00-22:45; fade; entry next bar open; exit close of 8th bar; one stream per pair, non-overlapping; engine-v2 cost mechanics. Control = same procedure on non-round grids (offsets 14/26/39 pips).', '',
     '| Item | Round (primary) | Control (3 non-round grids) |', '|---|---|---|',
     f"| Events | {P['n_round']} (2023: {P['n_round_2023']}, 2024: {P['n_round_2024']}) | {P['n_control']} |",
     f"| Gross mean (pips) | {f(P['gross_mean'])} (95% CI {f(P['gross_ci95_lo'])} to {f(P['gross_ci95_hi'])}; 99.5% {f(P['gross_ci995_lo'])} to {f(P['gross_ci995_hi'])}) | {f(P['control_gross_mean'])} |",
     f"| Gross 2023 / 2024 | {f(P['gross_2023'])} / {f(P['gross_2024'])} | |",
     f"| Cost, base (pips) | {f(P['cost_base_mean'])} | |", f"| **Net mean, base cost** | **{f(P['net_mean'])}** (95% {f(P['net_ci95_lo'])} to {f(P['net_ci95_hi'])}; 99.5% {f(P['net_ci995_lo'])} to {f(P['net_ci995_hi'])}) | {f(P['control_net_mean'])} |",
     f"| Net 2023 / 2024 | {f(P['net_2023'])} / {f(P['net_2024'])} | |", f"| Net, stressed cost | {f(P['net_stress_mean'])} | |", f"| Share of events with net > 0 | {f(fl(P['share_net_positive'])*100,1)}% | |",
     f"| **Excess gross (round - control)** | **{f(P['excess_gross'])}** (95% {f(P['excess_ci95_lo'])} to {f(P['excess_ci95_hi'])}; 99.5% {f(P['excess_ci995_lo'])} to {f(P['excess_ci995_hi'])}) | |", '',
     f"Criteria: P1 (net > 0, CI99.5 lower bound > 0, positive in both years, >= 100 events a year) = **{P1}**; P2 (excess > 0 with CI99.5 lower bound > 0) = **{P2}**. Net movement is negative in both years and the net 99.5% interval excludes zero on the negative side.", '',
     '### Dependence and independent event count',
     f"Events are clustered by calendar week ({P['clusters_weeks']} weeks) and bootstrapped in week blocks (4,000 resamples, seed 20261120). Design effect (cluster-robust variance / iid variance) = {f(P['design_effect'])}; because it is below 1 there is no evidence of positive within-week dependence, so the independent event count is capped at N ({f(P['n_effective_independent'],0)}). Non-overlapping 8-bar holds were enforced per pair ({'skipped for overlap: ' + P['note'].split('skipped(round): ')[1].split(';')[0] if 'skipped(round)' in P['note'] else ''}). Four pairs share USD exposure, which the weekly blocks absorb; the pair-level splits below show the pairs do not agree (EURUSD negative, GBPUSD positive gross).", '',
     '## 3. Distinguishing touches, genuine breaks and failed breaks (Task 3)', 'Pre-assigned directions, same costs/controls; descriptive only and not promoted.', '',
     '| Class | Direction (pre-assigned) | Events | Gross | Net | Net 2023 / 2024 | Excess vs control (95% CI) |', '|---|---|---|---|---|---|---|']
for k, lab, dr in (('P0', 'TOUCH', 'fade (primary)'), ('S_BREAK', 'BREAK', 'continuation'), ('S_FAILED_BREAK', 'FAILED_BREAK', 'fade of the break')):
    r = R[k]; L.append(f"| {lab} | {dr} | {r['n_round']} | {f(r['gross_mean'])} | {f(r['net_mean'])} | {f(r['net_2023'])} / {f(r['net_2024'])} | {f(r['excess_gross'])} ({f(r['excess_ci95_lo'])} to {f(r['excess_ci95_hi'])}) |")
L += ['', f"- FAILED_BREAK shows a gross movement of {f(R['S_FAILED_BREAK']['gross_mean'])} pips (95% CI {f(R['S_FAILED_BREAK']['gross_ci95_lo'])} to {f(R['S_FAILED_BREAK']['gross_ci95_hi'])}) in the fade direction, i.e. after a failed break price tended to move in the direction of the break; its 99.5% interval includes zero ({f(R['S_FAILED_BREAK']['gross_ci995_lo'])} to {f(R['S_FAILED_BREAK']['gross_ci995_hi'])}) and its excess over control {f(R['S_FAILED_BREAK']['excess_gross'])} is not decision-bearing. **It must not be turned into a continuation strategy after the fact**; it would need its own pre-registration and would still lose to a cost of {f(R['S_FAILED_BREAK']['cost_base_mean'])} pips unless the effect were larger.",
      '- GAP_THROUGH (whole bar beyond a level) produced 0 events at both round and control levels in M15 data at this 50-pip spacing and 1-pip tolerance, so gap-over-level treatment cannot be assessed.', '',
      '## 4. Power and the correction (Tasks 6-7)',
      '**Why the phase-4 MDE detected only ~77%:** the formula assumed a known standard error and a normal critical value. The real test uses a cluster-robust SE estimated from ~105 weekly clusters (noisy) and, properly, a t(G-1) reference. The corrected MDE is found by simulation: the same test, planted effects, week-block resamples, bisection to the effect that reaches 80% (or 90%).', '',
      '| Template | N | clusters | formula MDE80 | corrected MDE80 | ratio | power at formula MDE (z) | power at corrected (fresh resamples) | corrected MDE90 | cost-sized effect detectable? |', '|---|---|---|---|---|---|---|---|---|---|']
for r in pc: L.append(f"| {r['template']} | {r['N']} | {r['clusters']} | {r['formula_MDE80_adj']} | {r['calibrated_MDE80_adj']} | {r['ratio_cal_over_formula_80']} | {r['power_at_formula_MDE80_zcrit']} | {r['power_at_calibrated_MDE80_fresh_resamples']} | {r['calibrated_MDE90_adj']} | {r['cost_sized_effect_detectable_80']} |")
L += ['', f"- Corrections are small (calibrated/formula ratios between 0.98 and 1.05; largest for the templates with only 22-24 monthly clusters: M06 and M20; a few ratios are slightly below 1, i.e. the formula was marginally conservative there). Monte-Carlo error of each power figure is about +-1.3 points, so the earlier 77% for the single M01L template was partly noise (fresh resamples give {[r['power_at_formula_MDE80_zcrit'] for r in pc if r['template']=='M01L'][0]} at its formula MDE) and partly the systematic effect above. Calibrated MDEs achieve 78-81% on fresh resamples.",
      f"- **M03 primary:** corrected MDE80 = {f(pm['calibrated_MDE80_adj'],3)} pips (MDE90 {f(pm['calibrated_MDE90_adj'],3)}) for the gross-mean test at alpha 0.005; excess-over-control test MDE80 = {f(power['excess_MDE80_adj'],3)} pips. Base cost = {f(cost,3)} pips. **The sample could detect a cost-sized effect, so the null result is informative, not a power failure.** The paper's own effect is UNKNOWN in pips, so no stronger statement about 'the expected effect' is possible; the observed gross (-0.42, 95% CI {f(P['gross_ci95_lo'])} to {f(P['gross_ci95_hi'])}) is not consistent with any positive effect larger than about {f(P['gross_ci95_hi'])} pips, below cost.",
      '- Distinction: **NOT DETECTABLE WITH AVAILABLE DATA** does not apply to M03 at cost size; it would apply to a hypothetical effect smaller than 1.2 pips (such an effect would be economically worthless at 1.45 pips of cost anyway).', '',
      '## 5. Exploratory analyses (Task 8; all pre-listed, none selectable)', f"{len(expl)} exploratory rows with a control comparison; at the 95% level {len(pos)} show a significantly positive excess ({', '.join(pos) if pos else 'none'}) and {len(neg)} a significantly negative excess ({', '.join(neg) if neg else 'none'}). With about {len(expl)} rows, roughly {len(expl)*0.025:.1f} per tail would be expected by chance alone. Rows with positive NET mean: {', '.join(netpos) if netpos else 'none'}. Rows with gross CI95 lower bound > 0: {', '.join(grosspos95) if grosspos95 else 'none'}.", '',
      '| ID | Subset | Events | Gross | Cost | Net | Excess (95% CI) |', '|---|---|---|---|---|---|---|']
for r in rows:
    if r['tier'] == 'EXPLORATORY' and r.get('gross_mean', '') != '': L.append(f"| {r['analysis_id']} | {r['subset']} | {r['n_round']} | {f(r['gross_mean'])} | {f(r['cost_base_mean'])} | {f(r['net_mean'])} | {f(r['excess_gross'])} ({f(r['excess_ci95_lo'])} to {f(r['excess_ci95_hi'])}) |")
L += ['', 'Reading the exploratory results without picking winners:',
      '- **Session hours:** gross is near zero in Asia hours (+0.10) and late hours (0.00) and negative in Europe (-0.35) and overlap (-0.51); no session beats cost; no session has a significantly positive excess.',
      '- **Volatility:** the low-, mid- and high-volatility terciles all have net below -1.4 pips.',
      '- **Price precision:** tolerances 0.5, 1 (primary) and 2 pips and the Osler-style 0.01% relative tolerance give gross between -0.74 and -0.13; level class 00 is worse (-0.83) than class 50 (+0.05), both below cost.',
      '- **Gap treatment:** including windows that cross gaps changes little (-0.46); no GAP_THROUGH events exist.', '- **Event overlap:** allowing overlapping holds gives 3,330 events with gross -0.23: the extra events are the same market episodes, not new independent information.',
      '- **Pairs:** gross by pair AUD -0.28, NZD -0.48, EUR -1.60, GBP +0.57 (net -0.84 for GBP, 95% CI includes 0); the pairs disagree, so a pooled claim would be unsafe either way.', '- **Years:** gross -0.68 (2023) and -0.14 (2024); both negative.', '',
      '## 6. Significance versus usefulness', 'Even the most favourable exploratory cell (GBPUSD, gross +0.57, +0.05 for level class 50) is below modelled cost; statistical significance of any such cell would not make it economically useful. At 0.01 lot ($0.10 per pip) the primary loses about $0.19 per event.', '',
      '## 7. Defect found and fixed (disclosed)', f"The first run used float pip arithmetic at the exact tolerance edge and produced {run1['P0']['n_round']} round events; the independent re-implementation found {ver['independent_n_round']}. The code now uses integer price points and matches the independent implementation exactly ({ver['main_n_round']} round, {ver['main_n_control']} control events, identical event sets). The first-run outputs are preserved as `phase5_data/*run1*`. The primary conclusion did not change.", '',
      '## 8. Limitations', '- 2 years only, bid-only M15 bars, modelled costs; 15-minute classification of the paper cannot be reproduced; order data unavailable; the paper concerns 1996-2000. 2023 and 2024 were both seen in earlier phases, but this diagnostic was frozen before its outcomes were computed. No 2025-2026 data exist in this workspace.']
open(os.path.join(OUT, 'M03_STATISTICAL_REPORT.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')
print(verdict); print('pos', pos, 'neg', neg, 'netpos', netpos, 'grosspos', grosspos95)
