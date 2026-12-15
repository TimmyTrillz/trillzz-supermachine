"""Builds TRIAL_LEDGER.csv, STRATEGY_CATALOG.csv, DEVELOPMENT_REPORT.md, TOP_FIVE_FROZEN.json, FINAL_STATUS.md from batches/*_results.json + *_ledger.csv.
Re-runnable after every batch. Usage: python -I report.py"""
import os, sys, csv, json, glob, hashlib, datetime as dt
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
OUT = os.path.join(ROOT, 'outputs')
SYMS = ['AUDUSD', 'NZDUSD', 'EURUSD', 'GBPUSD']

CAT = {  # id: (family, name, hypothesis, why_persist, features, entry, exit, stop, holding, failure, sources, code)
'S001': ('trend / time-series momentum', 'Daily TSMOM', 'A currency that rose over the last N days keeps drifting the same way over the next day.', 'Slow-moving capital, central-bank policy persistence, under-reaction to news.', 'Completed daily closes (broker NY-close day), 10-day mean daily range', 'At 00:15 broker (first bar of the day) BUY if close[d-1] > close[d-1-N] else SELL', 'Target 1.5x mean daily range or stop or time', 'Stop 1.0x mean daily range (10d)', '92 bars (~23h), flat before weekends', 'Range-bound / reversing markets; costs small vs ~70p stops but drift is weak', 'R02;R05', 'code/strategies1.py:g001'),
'S002': ('mean reversion', 'Low-activity-hours z-score fade', 'In thin Asian-hours trading, price stretches that are due to temporary liquidity imbalance revert.', 'Inventory/liquidity-provision effects; bid-ask bounce (Heston et al.) ', 'Rolling mean/std of close over L bars, M15 mean range', 'Broker 00:00-07:45 only: SELL if z>=k, BUY if z<=-k', 'Target 2x mean M15 range, stop, or time', 'Stop 3x mean M15 range (96 bars)', '16 bars', 'Trending breakouts out of the Asian session; news in thin markets', 'R11;R01', 'code/strategies1.py:g002'),
'S003': ('FX fixing reversal', 'Post-London-fix reversal of cross-pair USD move', 'Dealers who absorbed USD demand into the 4pm London fix reverse after it, so pre-fix USD moves fade.', 'Dealer inventory risk (Krohn et al. 2024).', 'USD factor = -mean of 4 pairs normalised 1-2h return before 18:00 broker', 'At 18:00 broker, fade the USD move on pairs that moved with the factor', 'Target 2x, stop 3x mean M15 range, or time', '3x mean M15 range', '8 bars', 'Broker clock/DST mismatch (UK vs US DST weeks); reversal faster than M15; retail costs', 'R03', 'code/strategies1.py:g003'),
'S004': ('volatility compression -> expansion', 'Compression percentile breakout', 'After unusually narrow ranges, price breaks out and trends (volatility clustering).', 'Volatility is predictable (Bollerslev et al.), compression precedes expansion.', 'Box high/low of last W bars, trailing 480-bar percentile rank of box width', 'First close beyond narrow box -> trade the break', 'Target 1.5x box width', 'Box width', '24 bars', 'False breakouts in chop; costs vs small box widths', 'R08', 'code/strategies1.py:g004'),
'S005': ('session opening effect', 'Asian-range breakout at London open', 'London liquidity arrival releases the Asian-session compression directionally.', 'Session transitions concentrate activity (Ito & Hashimoto; Andersen & Bollerslev).', 'Asian (00:00-07:59 broker) high/low', 'First 09:00-11:45 close beyond range (+buffer)', 'Target tm x range, stop, or time', '0.75x Asian range (min 8p)', '32 bars', 'Wrong London-open hour (broker clock unverified); fake-outs', 'R01;R09', 'code/strategies1.py:g005'),
'S006': ('cross-pair information', 'AUD/NZD lead-lag catch-up', 'Highly correlated pairs adjust at slightly different speeds; the lagger catches up.', 'Slow information diffusion across related markets (hypothesis; no peer-reviewed source checked).', 'Normalised L-bar returns of AUDUSD and NZDUSD', 'Buy/sell the lagging pair in the direction of the leader when gap>=k', 'Target 2x, stop 2.5x mean M15 range', '2.5x mean M15 range', '8 bars', 'Spread cost > catch-up size; correlation breakdown', 'none', 'code/strategies1.py:g006'),
'S007': ('volatility shock', 'Wide-range shock-bar continuation / fade', 'Bars far wider than usual closing at an extreme either continue (information) or overshoot (liquidity).', 'Volatility persistence (R08); direction ambiguous so both modes pre-declared and logged.', 'Bar range vs previous 96-bar mean, close location', 'Trade (or fade) in the bar direction', 'Target = stop = 0.75x shock-bar range', '0.75x shock-bar range', '8 bars', 'News whipsaw; wide spreads at the shock', 'R08;R09', 'code/strategies1.py:g007'),
'S008': ('time-of-day seasonality', 'Same-slot persistence', 'The return sign of a given 15-min slot persists over days (Heston et al. equities).', 'Recurring daily order schedules.', 'Last D same-slot bar returns, t-stat', 'Trade the next bar in the direction of the mean if |t|>=thr', 'Time exit after 1 bar (wide stop/target)', '3x mean M15 range', '1 bar', 'FX has no clear schedule-driven flows; each trade pays full spread for a fraction of a pip edge', 'R11;R01', 'code/strategies1.py:g008'),
'S009': ('range exhaustion', 'Average-daily-range exhaustion fade', 'When the day has already moved ~1 ADR from open, further extension is less likely.', 'Bounded ranges from liquidity provision (hypothesis; no source).', 'Day open, 20-day mean daily range', 'Broker 15:00-21:00: fade if |move|>=m x ADR', 'Target 0.4 ADR', 'sm x ADR', '24 bars', 'Trend days', 'none', 'code/strategies1.py:g009'),
'S010': ('gap', 'Monday weekend-gap fade', 'Weekend-open gaps partially fill.', 'Thin weekend liquidity overshoot (hypothesis; no source).', 'Friday last close, Monday first bar close', 'After first Monday bar fade gap >= g pips', 'Target tf x gap (min 4p)', '1.5x gap (min 8p)', '32 bars', 'Gaps that are real news repricings; wide Monday-open spreads', 'none', 'code/strategies1.py:g010'),
'S011': ('trend / breakout', 'Donchian N-day channel breakout', 'Close beyond the prior N completed days high/low starts a multi-day move.', 'Under-reaction / stop-order cascades beyond obvious levels.', 'Prior N-day high/low, 10-day mean daily range', 'First close beyond channel (once per day per side)', 'Target 1.5x daily range', '1.0x mean daily range', '92 bars', 'False breakouts in range markets', 'R05', 'code/strategies2.py:g011'),
'S012': ('trend / noise filter', 'Efficiency-ratio gated continuation', 'Smooth directional moves (high efficiency ratio) persist a short while; noisy ones do not.', 'Signal/noise gating of short-horizon momentum.', 'Net move / path length over L bars', 'Trade direction of net move when ER>=thr', 'Target=stop=3x M15 range', '3x mean M15 range', '16 bars', 'Reversals right after smooth moves', 'R05', 'code/strategies2.py:g012'),
'S013': ('cross-pair USD factor momentum', 'USD-factor momentum', 'A USD move common to all four pairs reflects USD-wide flow that persists.', 'Common-factor under-reaction.', 'Mean normalised N-day return of 4 pairs', 'Trade pairs that moved with the USD factor at day start', 'Target 1.5x daily range', '1.0x daily range', '92 bars', 'Pair-specific shocks (EUR/GBP vs AUD/NZD) dominate', 'R02', 'code/strategies2.py:g013'),
'S014': ('cross-sectional momentum', 'Rank winner/loser among 4 pairs', 'Buy the strongest, sell the weakest USD pair of the last N days.', 'Menkhoff et al. currency momentum.', 'N-day returns of 4 pairs', 'Daily: BUY top-ranked, SELL bottom-ranked', 'Target 1.5x daily range', '1.0x daily range', '92 bars', 'Only 4 highly correlated majors', 'R06', 'code/strategies2.py:g014'),
'S015': ('trend / H4 smoothing', 'H4 EMA slope', 'A rising/falling H4 EMA marks a persistent 4-hour trend.', 'Smoothed trend persistence at lower turnover than M15.', 'Completed H4 closes, EMA span, 20-block mean range', 'At H4 block end, trade EMA slope if |slope|>=thr', 'Target 2x H4 range', '1.5x mean H4 range', '16 bars', 'MA-rule decay (R05); chop', 'R05', 'code/strategies2.py:g015'),
'S016': ('weekly-open momentum', 'Follow the first H hours of the week', 'The direction set in the first hours after the weekly open persists through Monday.', 'Weekend news absorbed during early trading (hypothesis).', 'Monday open, close after H hours, 10-day mean daily range', 'Follow the move if >= thr x daily range', 'Target 1.0x daily range', '0.75x daily range', 'until Tuesday 00:00', 'Gap fades; few trades', 'none', 'code/strategies2.py:g016'),
'S017': ('short-horizon persistence', 'Consecutive hourly runs', 'R successive same-direction hourly closes signal order-splitting that continues.', 'Metaorder execution persistence.', 'Hourly closes (broker hour end)', 'Trade run direction after R consecutive hours', 'Target 2x, stop 3x mean M15 range', '3x mean M15 range', '8 bars', 'Bid-ask/liquidity reversal (R11)', 'R11', 'code/strategies2.py:g017'),
'S018': ('trend pullback', 'H4 trend pullback to EMA', 'Buy dips to the H4 EMA in an uptrend (sell rallies in a downtrend).', 'Pullback entries improve reward/risk in persistent trends.', 'H4 EMA, slope over 3 blocks, mean H4 range', 'Once per H4 block when price touches EMA (or 0.5 range beyond)', 'Target 1.5x H4 range', '2x mean H4 range', '32 bars', 'Trend reversals', 'R05', 'code/strategies2.py:g018'),
'S019': ('breakout / volatility-gated', 'Prior-day extreme breakout, vol-ratio gated', 'Breaks of yesterday high/low continue when short-term volatility is above normal.', 'Volatility clustering (R08).', 'Prior-day high/low/range, 24-bar vs 96-bar mean range', 'First close beyond prior-day extreme (+buffer)', 'Target 0.75x prior-day range', '0.5x prior-day range (min 10)', '48 bars', 'Fake-outs', 'R08', 'code/strategies2.py:g019'),
'S020': ('breakout / weekly', 'Prior-week high/low breakout', 'Breaks of last week range extreme start multi-day trends.', 'Stop-run beyond widely watched weekly levels.', 'Prior ISO-week high/low', 'First close beyond prior-week extreme per week', 'Target 0.75x weekly range', 'sf x weekly range', '96 or 192 bars', 'Few trades; false breaks', 'R05', 'code/strategies2.py:g020'),
}


def fmt(x, d=1): return f"{x:,.{d}f}"


led = []
for f in sorted(glob.glob(os.path.join(OUT, 'batches', '*_ledger.csv'))):
    led += list(csv.DictReader(open(f)))
keys = []
for r in led:
    for k in r:
        if k not in keys: keys.append(k)
with open(os.path.join(OUT, 'TRIAL_LEDGER.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(led)

R = {}; B = {}
for f in sorted(glob.glob(os.path.join(OUT, 'batches', '*_results.json'))):
    j = json.load(open(f)); R.update(j['results']); B = j['bench_buyhold_usd']

# ---- catalog
with open(os.path.join(OUT, 'STRATEGY_CATALOG.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    w.writerow(['ID', 'distinct_mechanism_family', 'name', 'hypothesis', 'why_edge_could_persist', 'input_features', 'entry', 'exit', 'stop', 'holding', 'failure_regime', 'research_sources', 'code_path', 'selected_config', 'validation_decision'])
    for sid in sorted(R):
        c = CAT[sid]; r = R[sid]
        w.writerow([sid, c[0], c[1], c[2], c[3], c[4], c[5], c[6], c[7], c[8], c[9], c[10], c[11], json.dumps(r['params']), r['decision']])

# ---- development report
L = []
L.append('# DEVELOPMENT REPORT (internal development backtest, NOT a profitability claim)\n')
L.append('Model: Sonnet 5.5. Data: 4 USD pairs, M15 BID, 2023-01-01..2024-12-31 for P&L (2022 warm-up only). Costs modelled (hypotheses): spread EUR 0.8/GBP 1.1/AUD 1.1/NZD 1.6 pips (x2 at broker hours 23-00), slippage 0.1 pip per side; stress 1.5x (+0.3p slip, $0.07 commission) and 2x (+0.5p, $0.14). 0.01 lot = $0.10/pip, paper balance $5,000, one position per strategy-symbol, no compounding, no swap/financing. Not tick-based.\n')
L.append('## Headline\n')
surv = [s for s in R if R[s]['decision'].startswith('SURVIVES')]
L.append(f"- Candidates implemented and tested: {len(R)}. Survived all development gates: **{len(surv)}**. Every one of the {len(R)} tested candidates was rejected under the pre-declared rule (see decision column). No strategy is claimed profitable.\n")
pos = [s for s in sorted(R) if R[s]['by_year']['2023']['usd'] > 0 and R[s]['by_year']['2024']['usd'] > 0]
L.append(f"- Selected configs positive in BOTH years at base cost: {pos if pos else 'none'}. Each of these still fails at least one gate (see rejection reasons); with {len(led)} variants tried, a few positive-looking results are expected by chance.\n")
L.append('## Per-strategy results (selected variant, base cost, closed + daily-floating equity)\n')
L.append('| ID | Name | Params | n2023 | n2024 | Net$ 2023 | Net$ 2024 | Exp pips 2023 | Exp pips 2024 | PF 23/24 | Win% 23/24 | MaxDD$ 23/24 | Sharpe(d) 23/24 | Net$ @1.5x (23+24) | Net$ @2x (23+24) | Decision |')
L.append('|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|')
for sid in sorted(R):
    r = R[sid]; a, b = r['by_year']['2023'], r['by_year']['2024']
    s15 = r['scen']['s15']['2023']['usd'] + r['scen']['s15']['2024']['usd']; s20 = r['scen']['s20']['2023']['usd'] + r['scen']['s20']['2024']['usd']
    L.append(f"| {sid} | {CAT[sid][1]} | {json.dumps(r['params'])} | {a['n']} | {b['n']} | {fmt(a['usd'])} | {fmt(b['usd'])} | {a['exp_pips']:.2f} | {b['exp_pips']:.2f} | {min(a['pf'],99):.2f}/{min(b['pf'],99):.2f} | {100*a['win']:.0f}/{100*b['win']:.0f} | {fmt(a['maxdd_usd'])}/{fmt(b['maxdd_usd'])} | {a['sharpe_daily']:.2f}/{b['sharpe_daily']:.2f} | {fmt(s15)} | {fmt(s20)} | {'REJECT' if r['decision'].startswith('REJECT') else 'SURVIVES'} |")
L.append('\nRejection reasons:\n')
for sid in sorted(R): L.append(f"- **{sid}**: {R[sid]['decision']}")
L.append('\n## Per-currency net USD (base cost) 2023 / 2024\n')
L.append('| ID | ' + ' | '.join(SYMS) + ' |'); L.append('|---|' + '---|' * len(SYMS))
for sid in sorted(R):
    L.append(f"| {sid} | " + ' | '.join(f"{fmt(R[sid]['by_sym'][s]['2023']['usd'])} / {fmt(R[sid]['by_sym'][s]['2024']['usd'])} (n={R[sid]['by_sym'][s]['2023']['n']}/{R[sid]['by_sym'][s]['2024']['n']})" for s in SYMS) + ' |')
L.append('\n## 2024 chronological validation by quarter (config frozen from 2023-only selection), net USD base cost (n)\n')
L.append('| ID | Q1 | Q2 | Q3 | Q4 |'); L.append('|---|---|---|---|---|')
for sid in sorted(R):
    L.append(f"| {sid} | " + ' | '.join(f"{fmt(R[sid]['by_q2024'][str(q)]['usd'])} ({R[sid]['by_q2024'][str(q)]['n']})" for q in (1, 2, 3, 4)) + ' |')
L.append('\n## Benchmarks\n')
L.append('- Do-nothing: $0.00 in every period (no risk, no cost).')
L.append('- Passive buy-and-hold 0.01 lot, price change only (no swap, no spread; $): ' + '; '.join(f"{s}: 2023 {B[s]['2023']:+.2f}, 2024 {B[s]['2024']:+.2f}" for s in SYMS))
L.append('- Do-nothing is the reference: a strategy must beat $0 in both years after costs. ' + ('; '.join(f"{s} ({R[s]['by_year']['2023']['n']}/{R[s]['by_year']['2024']['n']} trades, ${R[s]['by_year']['2023']['usd']:+.1f}/${R[s]['by_year']['2024']['usd']:+.1f})" for s in pos) if pos else 'No selected config beat it in both years.') + ' - these are the only ones positive in both years; see rejection reasons. All others lost money in at least one year at base cost.\n')
L.append('## Multiple testing and uncertainty\n')
tt = len(led)
L.append(f"- Idea count tested: {len(R)}. Parameter-variant trials logged: **{tt}** (TRIAL_LEDGER.csv, all kept, including rejected). The p-value adjustment is a simple Bonferroni across all variants tried so far (normal approx. of the trade-level t-stat, ignoring overlap and fat tails, so only indicative). Variants positive in both years at base cost: {sum(1 for r in led if float(r['net_usd_2023'])>0 and float(r['net_usd_2024'])>0)} of {tt}; at 1.5x costs: {sum(1 for r in led if float(r['net_usd_2023'])>0 and float(r['net_usd_2024'])>0 and float(r['net_usd_s15'])>0)}. A few such results are expected from chance alone.")
L.append('- Per-trade t-stats treat trades as independent; M15 trades on four correlated USD pairs are not. True uncertainty is larger than shown.')
L.append('- 2024 is not a pristine test: it is shown in the ledger for every variant and informed our judgement of which ideas to continue.')
L.append('- Risk of ruin: with 0.01 lot and $5,000 paper balance the maximum drawdowns above (all well under $500) are small relative to balance, but this is because exposure is tiny, not because the rules are good; negative expectancy guarantees eventual loss.\n')
L.append('## Beginner notes: what the rules mean and why they failed\n')
for sid in sorted(R):
    c = CAT[sid]; L.append(f"- **{sid} {c[1]}** - Idea: {c[2]} Entry: {c[5]}. Could fail because: {c[9]}.")
open(os.path.join(OUT, 'DEVELOPMENT_REPORT.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')

# ---- frozen top five
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
frozen = []
for sid in surv[:5]:
    frozen.append({'id': sid, 'config': R[sid]['params'], 'signals_file': f'outputs/signals/{sid}.csv', 'signals_sha256': sha(os.path.join(OUT, 'signals', sid + '.csv')),
                   'code_sha256': {'strategies1.py': sha(os.path.join(OUT, 'code', 'strategies1.py')), 'engine.py': sha(os.path.join(OUT, 'code', 'engine.py'))}})
json.dump({'frozen_ids': frozen, 'note': 'Empty list = no candidate passed all pre-declared development gates.' if not frozen else 'See weaknesses in DEVELOPMENT_REPORT.md; referee forward test required.'}, open(os.path.join(OUT, 'TOP_FIVE_FROZEN.json'), 'w'), indent=1)

# ---- final status
sig_total = sum(len(open(p).read().splitlines()) - 1 for p in glob.glob(os.path.join(OUT, 'signals', 'S*.csv')))
trades_total = sum(R[s]['by_year'][y]['n'] for s in R for y in ('2023', '2024'))
reg = list(csv.DictReader(open(os.path.join(OUT, 'CANDIDATE_REGISTRY.csv'))))
blocked = sum(1 for r in reg if r['status_at_registration'] == 'BLOCKED_DATA')
F = f"""# FINAL STATUS ({dt.date.today()}) - Model: Sonnet 5.5
**State: PARTIAL / CHECKPOINT after batch 2 (S001-S020). This is not a completed 100-strategy deliverable.**

| Item | Value |
|---|---|
| Candidate IDs pre-registered | 100 (CANDIDATE_REGISTRY.csv) |
| Fully implemented (code + signal CSV) | {len(R)} ({min(R)}-{max(R)}) |
| Conceptual only / planned, not yet implemented | {100 - len(R) - blocked} |
| Blocked by unavailable data (documented in EVIDENCE_GAPS.md) | {blocked} |
| Implemented AND tested | {len(R)} |
| Ideas tested vs genuinely distinct mechanism clusters | {len(R)} ideas; **11 clusters** per DISTINCTNESS_AUDIT.csv (quality gate correction: earlier text overstated distinctness; variants of one cluster are not independent discoveries) |
| Parameter variants trialled (all logged) | {tt} |
| Data used | 4 pairs M15 BID, 2022-10-21..2024-12-31; 2022 warm-up only; P&L 2023-2024 |
| Signals written (selected configs, rows) | {sig_total} |
| Uncensored simulated trades of selected configs (base cost, after overlap filter) | {trades_total} |
| Candidates surviving development gates | {len(surv)} |
| Frozen top five | {len(frozen)} (empty list) |
| Merits referee holdout? | **No.** None passed; nothing should be called profitable. |

## Failures / caveats
- No pandas/numpy available: pure-Python engine, tested on synthetic bars (ENGINE_TESTS.txt) and a look-ahead truncation audit (ENGINE_AUDIT.md).
- Sources R02, R04, R12 were not re-read (403/redirect). S006, S009, S010 are hypothesis-only.
- Costs are modelled assumptions; broker timezone unverified; swaps ignored.
- This is a checkpoint after batch 2. It was NOT caused by a usage limit being hit; later batches simply have not been run yet.

## Continuation checklist
1. `cd outputs/code`; add `strategies3.py` (same interface: STRATS dict, grid pre-declared BEFORE running) for the next IDs from CANDIDATE_REGISTRY.csv.
2. Run `python -I run_batch.py strategies3 batch3 <cumulative prior trials = {tt}>` so the multiple-test adjustment keeps growing.
3. Run `python -I report.py` (extend CAT dict with the new IDs first). Update ENGINE_AUDIT counts.
4. Expected: most fail (R05). Next families by priority: S025-S038 mean reversion, S039-S052 sessions, S053-S066 volatility, S067-S078 cross-pair, S021-S024 regime.
5. If any survives: rolling re-selection in 2024 (not just frozen-from-2023), 1.5x/2x cost, then freeze hashes into TOP_FIVE_FROZEN.json.
6. Never edit existing signal files; new variants go to new IDs.
"""
open(os.path.join(OUT, 'FINAL_STATUS_batch2.md'), 'w', encoding='utf-8').write(F)
print('ok', len(R), tt, sig_total, trades_total)
