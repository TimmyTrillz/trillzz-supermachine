"""TRILLZZ v13 mechanism registry: reconciles Opus S-series with Arena A1/D1/D2.

Read-only on every source.  Writes only into this folder.  No network, no holdout.
Usage:  python -I build_registry.py
"""
from pathlib import Path
import csv, json, hashlib
import pandas as pd

HERE = Path(__file__).resolve().parent
WS = HERE.parents[1]                       # workspace root
OPUS = WS / "trillzz_reconciliation_v13/snapshots/opus_batch6_20261120T2219Z/outputs"   # IMMUTABLE sealed batch-6 snapshot (read-only)

# ---------------------------------------------------------------- taxonomy
# Broad family (F) = economic channel.  Narrow mechanism (M) = the specific causal claim.
FAMILIES = {
 'F01': 'Trend / time-series momentum',
 'F02': 'Cross-sectional currency momentum',
 'F03': 'Benchmark-fix and month-end flow pressure',
 'F04': 'Session compression / breakout',
 'F05': 'Close-substitute relative value',
 'F06': 'Time-of-day market segmentation',
 'F07': 'Order clustering at round numbers',
 'F08': 'Monetary-policy announcement premium',
 'F09': 'Scheduled macro-news transmission',
 'F10': 'Interest-rate level / differential / shock',
 'F11': 'Commodity terms of trade',
 'F12': 'Risk sentiment / safe-haven USD',
 'F13': 'Liquidity provision / short-horizon reversal',
 'F14': 'Futures positioning (CFTC COT)',
 'F15': 'Dollar funding stress',
 'F18': 'Cross-market delayed information diffusion (lead-lag)',
 'F19': 'Option positioning / expiry pinning',
 'F20': 'Treasury auction flow',
 'F21': 'Signed customer order flow',
 'F22': 'Long-horizon currency value (reversal to fundamentals)',
 'F23': 'Holiday / thin-liquidity calendar',
 'F24': 'Japanese settlement-day USD demand',
}
MECH = {
 'M01': ('F01', 'Multi-week own-return time-series momentum'),
 'M02': ('F01', 'Intraday session momentum (open half-hour -> late session)'),
 'M03': ('F02', 'Rank 4 currencies on past return; long winner / short loser'),
 'M04': ('F03', 'Unconditional daily post-London-fix USD reversal (dealer inventory)'),
 'M05': ('F03', 'Month-end pre-fix move reversal'),
 'M06': ('F03', 'Month-end equity-hedge rebalancing flow'),
 'M07': ('F04', 'Narrow Asian range -> London breakout continuation'),
 'M08': ('F13', 'Asian-session band fade (liquidity provision)'),
 'M09': ('F05', 'AUD/NZD log-spread mean reversion'),
 'M10': ('F06', 'Home currency weak in home hours'),
 'M11': ('F07', 'Take-profit rejection at big figures'),
 'M12': ('F08', 'FOMC-day pre-announcement short-USD premium'),
 'M14': ('F18', 'Move in one USD pair catches up in a correlated pair'),
 'M15': ('F09', 'Post-08:30 ET US data-shock continuation'),
 'M16': ('F20', 'Treasury auction concession before macro release'),
 'M17': ('F20', 'Treasury auction demand surprise'),
 'M18': ('F09', 'Delayed weekly US labour-data change'),
 'M19': ('F10', 'Carry: hold high-rate vs low-rate currency'),
 'M20': ('F10', 'Policy-rate-differential change drift'),
 'M21': ('F10', 'Daily US Treasury-market shock, delayed transmission to AUDUSD'),
 'M22': ('F11', 'Commodity price change -> commodity-currency move'),
 'M23': ('F12', 'Risk-off shock -> USD up vs AUD'),
 'M24': ('F12', 'Equity variance-risk-premium -> risk-currency premium'),
 'M25': ('F13', 'Multi-day reversal after market-wide stress (proxy)'),
 'M26': ('F13', 'Previous-day large move partially reverses next London morning'),
 'M27': ('F13', 'Weekend reopen gap partially reverses'),
 'M28': ('F13', 'Mon-Thu weekly move reverses Friday afternoon'),
 'M29': ('F14', 'Dealer COT inventory change'),
 'M30': ('F14', 'Leveraged-fund crowding in hot market reverses'),
 'M31': ('F15', 'SOFR-DFF funding-stress spread -> USD demand'),
 'M33': ('F18', 'FX futures -> retail spot price discovery lag'),
 'M34': ('F19', 'Spot pinned toward large option strikes into expiry'),
 'M36': ('F09', 'Consensus-based macro surprise'),
 'M37': ('F21', 'Dealer signed order-flow imbalance'),
 'M38': ('F22', '5-year depreciation predicts next-month appreciation (value)'),
 'M39': ('F23', 'US federal-holiday thin USD liquidity drift'),
 'M40': ('F08', 'Non-FOMC macro-announcement-day risk premium'),
 'M41': ('F24', 'Gotobi / Tokyo-fix importer USD demand'),
 'M42': ('F02', 'Cross-sectional 1-week reversal (sign-flip of M03)'),
 'M99': ('F??', 'Unknown: source file not available'),
}

O = 'TRILLZZ_TRUE_OPUS_100/outputs/STRATEGY_CATALOG.csv + TRIAL_LEDGER.csv'
# id, lineage, name, mech, executed(Y/N/DIAG), status, relation_ids, relation_type, note, source
ROWS = [
 ('S001','OPUS','Daily time-series momentum (20d)','M01','Y','REJECT_DEV','','','',O),
 ('S002','OPUS','London-open half-hour -> late-session momentum','M02','Y','REJECT_DEV','','','',O),
 ('S003','OPUS','Post-London-fix dollar reversal','M04','Y','REJECT_DEV','D2-06','LATER_DUPLICATE','D2-06 re-tested the same mechanism (18:15 broker entry after the fix) on AUDUSD only',O),
 ('S004','OPUS','Month-end equity-hedge rebalancing at the London fix','M06','N','BLOCKED_DATA','','','Equity-index sample fetched in the Opus folder at 2026-11-20T22:12Z by another session; A concurrent Opus session (batch 6) reports the S004 power gate FAILED (24 month-ends, USD-only equity). Its files were not read into this registry.',O),
 ('S005','OPUS','Compressed Asian-range breakout','M07','Y','REJECT_DEV','','','',O),
 ('S006','OPUS','Asian-session band fade','M08','Y','REJECT_DEV','A1;D1-C;D1-F;S017','SAME_FAMILY','F13 liquidity-provision family',O),
 ('S007','OPUS','AUDUSD/NZDUSD spread reversion','M09','Y','REJECT_DEV','','','',O),
 ('S008','OPUS','Weekly cross-sectional currency momentum (20d rank)','M03','Y','REJECTED','D2-20;S008R','PARENT','Catalog decision REJECT_VAL (2024 chronological validation). Original v1 results later INVALID: per-symbol overlap filter dropped one leg in 42/82 weeks (S008_PAIR_INTEGRITY_AUDIT.md).',O),
 ('S008R','OPUS','S008 corrected two-leg basket','M03','Y','REJECTED','S008','CORRECTION_OF','Corrected basket lost -$124.59 vs the invalid +$53',O),
 ('S009','OPUS','Home-hours currency weakness','M10','Y','REJECT_DEV','','','',O),
 ('S010','OPUS','Big-figure first-touch rejection','M11','Y','REJECT_DEV','','','',O),
 ('S011','OPUS','FOMC-day short USD (pre-announcement)','M12','Y','RESEARCH_ONLY','','','Catalog said CANDIDATE at batch 2; downgraded to RESEARCH ONLY after audits v3-v4 (14:00 ET exit ambiguity, 16 events). Not validated.',O),
 ('S012','OPUS','US 08:30 data-shock continuation','M15','Y','REJECT_VAL','D2-11','LATER_DUPLICATE','D2-11 re-tested post-08:30 continuation on BLS days; its spec did not cite S012',O),
 ('S013','OPUS','Month-end London-fix pre-move reversal','M05','Y','REJECT_DEV','','','',O),
 ('S014','OPUS','Currency carry premium','M19','N','BLOCKED_DATA','S019','LATER_EXECUTED_AS','',O),
 ('S015','OPUS','Commodity terms-of-trade for AUD/NZD','M22','N','BLOCKED_DATA','D2-07;D2-16','LATER_EXECUTED_AS','',O),
 ('S016','OPUS','Safe-haven / risk-off USD demand','M23','N','BLOCKED_DATA','D2-03;D2-04;D2-10','LATER_EXECUTED_AS','',O),
 ('S017','OPUS','FX liquidity-stress reversal (proxy), AUDUSD 3-day','M25','DIAG','REJECTED','','','All 5 diagnostic gates failed; no strategy implemented','TRILLZZ_TRUE_OPUS_100/outputs/BATCH3_FROZEN_REGISTER.md'),
 ('S018','OPUS','Policy-rate-differential change drift (H-RD)','M20','DIAG','REJECTED','D2-01;D2-02;D2-05;D2-09','SAME_FAMILY','4 of 5 gates failed; ID retired','TRILLZZ_TRUE_OPUS_100/outputs/RATE_DIFFERENTIAL_EVENT_STUDY.md'),
 ('S019','OPUS','Equal-weight 4-currency carry vs USD, monthly','M19','DIAG','RESEARCH_ONLY','S014','FIRST_EXECUTION_OF','Theoretical +3.44%/yr fails project-wide threshold; no value beyond USD exposure; not executable under P0','TRILLZZ_TRUE_OPUS_100/outputs/CARRY_FROZEN_REGISTER.md'),
 ('H1_WEEKEND_REOPEN','OPUS','Weekend-reopen liquidity reversal (power gate)','M27','N','POWER_GATE_FAILED','D1-C','SAME_MECHANISM','Gate failed before any return was inspected; not an executed test','TRILLZZ_TRUE_OPUS_100/outputs/WEEKEND_REOPEN_POWER_GATE.md'),
 ('A1','ARENA','Previous-day AUDUSD reversal, London morning','M26','Y','REJECT_DEV','S006','SAME_FAMILY','','trillzz_lab/a1_results.json'),
 ('D1-B','ARENA','GBPUSD hour -> AUDUSD catch-up','M14','Y','INSUFFICIENT_EVENTS','D2-18','LATER_SIBLING','9 events','trillzz_discovery/trial_ledger.csv'),
 ('D1-C','ARENA','AUDUSD weekend gap fade','M27','Y','INSUFFICIENT_EVENTS','H1_WEEKEND_REOPEN','SAME_MECHANISM','5 events; Monday first bar is a proxy for the true reopen','trillzz_discovery/trial_ledger.csv'),
 ('D1-F','ARENA','Friday fade of Mon-Thu move','M28','Y','REJECT_DEV','S006;A1','SAME_FAMILY','','trillzz_discovery/trial_ledger.csv'),
 ('D1-OPT','ARENA','Option-expiry spot pinning (D1 register "D2-options")','M34','N','BLOCKED_DATA','D2-SLOT-OPT','SAME_MECHANISM','No rule registered','trillzz_discovery/02_HYPOTHESIS_REGISTER.md'),
 ('D3-MV','ARENA','Futures -> spot diffusion (D1 register "D3-multivenue")','M33','N','BLOCKED_DATA_AND_RULES','D2-SLOT-XV','SAME_MECHANISM','Latency arbitrage is prohibited by FundedNext','trillzz_discovery/02_HYPOTHESIS_REGISTER.md'),
 ('D2-01','ARENA','Front-end Treasury yield shock','M21','Y','REJECT_DEV','S018','SAME_FAMILY','','trillzz_economic_audit/outputs/cumulative_ledger_with_d20.csv'),
 ('D2-02','ARENA','Treasury curve steepening shock','M21','Y','INCONCLUSIVE_PIT_DEFECT','D2-01','SIBLING','KNOWN POINT-IN-TIME DEFECT: prior-day ALFRED rebuild covers 58/506 eligible days (448 missing); 2 selected observations were absent from prior-day snapshots. Results are NOT usable as evidence.','trillzz_factory/data/alfred_selected_event_audit.csv'),
 ('D2-03','ARENA','US equity selloff / risk-off','M23','Y','INCONCLUSIVE','S016','FIRST_EXECUTION_OF','','trillzz_economic_audit/outputs/cumulative_ledger_with_d20.csv'),
 ('D2-04','ARENA','VIX term backwardation','M23','Y','INCONCLUSIVE','D2-03','SIBLING','1 trade','trillzz_economic_audit/outputs/cumulative_ledger_with_d20.csv'),
 ('D2-05','ARENA','US breakeven-inflation increase','M21','Y','REJECT_DEV','D2-01','SIBLING','','trillzz_economic_audit/outputs/cumulative_ledger_with_d20.csv'),
 ('D2-06','ARENA','Daily post-fix inventory unwinding','M04','Y','REJECT_DEV','S003','DUPLICATE_OF','Spec cited only S013; S003 is the same mechanism (Krohn et al.), same 18:15 broker entry','trillzz_economic_audit/outputs/cumulative_ledger_with_d20.csv'),
 ('D2-07','ARENA','Copper terms-of-trade shock','M22','Y','REJECT_DEV','S015','FIRST_EXECUTION_OF','','trillzz_economic_audit/outputs/cumulative_ledger_with_d20.csv'),
 ('D2-08','ARENA','US initial-claims change','M18','Y','REJECT_DEV','S012;D2-11','SAME_FAMILY','','trillzz_economic_audit/outputs/cumulative_ledger_with_d20.csv'),
 ('D2-09','ARENA','US real-yield shock','M21','Y','REJECT_DEV','D2-01','SIBLING','','trillzz_economic_audit/outputs/cumulative_ledger_with_d20.csv'),
 ('D2-10','ARENA','High-yield credit distress','M23','Y','INCONCLUSIVE','D2-03','SIBLING','13 trades from 7 source dates, all in 2024','trillzz_economic_audit/outputs/cumulative_ledger_with_d20.csv'),
 ('D2-11','ARENA','Post-BLS 08:30 information diffusion','M15','Y','REJECT_DEV','S012','DUPLICATE_OF','Spec did not cite S012 (same continuation mechanism after US 08:30 releases)','trillzz_economic_audit/outputs/cumulative_ledger_with_d20.csv'),
 ('D2-12','ARENA','Dealer futures inventory shock (COT)','M29','Y','REJECT_DEV','D2-19','SAME_FAMILY','','trillzz_economic_audit/outputs/cumulative_ledger_with_d20.csv'),
 ('D2-13','ARENA','Equity implied-minus-realised variance','M24','Y','REJECT_DEV','D2-03','SAME_FAMILY','','trillzz_economic_audit/outputs/cumulative_ledger_with_d20.csv'),
 ('D2-14','ARENA','Treasury auction before macro release','M16','Y','REJECT_DEV','','','','trillzz_economic_audit/outputs/cumulative_ledger_with_d20.csv'),
 ('D2-15','ARENA','Treasury auction demand surprise','M17','Y','REJECT_DEV','D2-14','SAME_FAMILY','','trillzz_economic_audit/outputs/cumulative_ledger_with_d20.csv'),
 ('D2-16','ARENA','Crude-oil import-cost shock','M22','Y','REJECT_DEV','S015;D2-07','SIBLING','','trillzz_economic_audit/outputs/cumulative_ledger_with_d20.csv'),
 ('D2-17','ARENA','SOFR-DFF dollar funding stress','M31','N','BLOCKED_DATA','','','Frozen; FRED/NY Fed returned HTTP 403','trillzz_factory/05_FROZEN_NEXT_BATCH.md'),
 ('D2-18','ARENA','RBA announcement AUD -> NZD delayed diffusion','M14','Y','REJECT_DEV','D1-B','SIBLING','Spec said "not a transfer of D1-B"; economically the same catch-up claim','trillzz_economic_audit/outputs/cumulative_ledger_with_d20.csv'),
 ('D2-19','ARENA','Leveraged-fund hot-market reversal (COT)','M30','Y','INCONCLUSIVE','D2-12','SIBLING','3 trades','trillzz_economic_audit/outputs/cumulative_ledger_with_d20.csv'),
 ('D2-20','ARENA','Weekly 4-currency winner-minus-loser (Tue-Fri, 1/2 ATR)','M03','Y','REJECT_DEV','S008','CHILD_OF','NOT A NEW MECHANISM. Same family/mechanism as S008 with a different lookback (1w vs 20d), schedule (Tue vs Mon) and exits (1/2 ATR vs 2.5/5 ATR). The economic-audit report cited S041/S007 and omitted S008.','trillzz_economic_audit/outputs/cumulative_ledger_with_d20.csv'),
 ('D2-SLOT-SURP','ARENA','Macro-release surprise (consensus)','M36','N','BLOCKED_DATA','S012;D2-11','SAME_FAMILY','','trillzz_d2/programme_200_slots.csv'),
 ('D2-SLOT-COM','ARENA','Commodity export exposure','M22','N','BLOCKED_DATA','S015','SAME_MECHANISM','','trillzz_d2/programme_200_slots.csv'),
 ('D2-SLOT-OPT','ARENA','Option-expiry positioning','M34','N','BLOCKED_DATA','D1-OPT','SAME_MECHANISM','','trillzz_d2/programme_200_slots.csv'),
 ('D2-SLOT-FLOW','ARENA','Dealer order-flow imbalance','M37','N','BLOCKED_DATA','','','Tick count is not order flow','trillzz_d2/programme_200_slots.csv'),
 ('D2-SLOT-XV','ARENA','Cross-venue futures transmission','M33','N','BLOCKED_DATA_AND_RULES','D3-MV','SAME_MECHANISM','','trillzz_d2/programme_200_slots.csv'),
 ('N7','V13','Long-horizon currency value (5y nominal reversal, monthly, H.10 1999-2022)','M38','DIAG','UNDERPOWERED_UNRESOLVED_RESEARCH_ONLY','','','Frozen label NOT_SUPPORTED preserved. Power at a true 2%/yr gross premium = 2.7%; gross CI [-4.43,+2.88] cannot exclude 1-3%/yr. Net -2.68%/yr only under ASSUMED financing. Not executable under P0','trillzz_reconciliation_v13/research/outputs/n7_results.json; v14 n7/n7_reclassification.json'),
 ('S041','UNKNOWN','"Intraday single-pair momentum" (cited, file not supplied)','M99','UNKNOWN','SOURCE_MISSING','S002','POSSIBLY_SAME_FAMILY','Cited by trillzz_economic_audit/01_FROZEN_RESEARCH.md; no catalogue containing S041 is in either workspace','MISSING'),
 ('X01','UNKNOWN','"Generic weekday calendar screen" (cited, file not supplied)','M99','UNKNOWN','SOURCE_MISSING','','','Cited by trillzz_discovery/01_PREREGISTRATION.md','MISSING'),
]

def opus_numbers():
    p = OPUS / 'TRIAL_LEDGER.csv'
    if not p.exists():
        return {}, 'MISSING'
    t = pd.read_csv(p)
    out = {}
    for sid, g in t.groupby('strategy_id'):
        b = g[(g.config == 'PRIMARY') & (g.cost_model == 'BASE')]
        s = g[(g.config == 'PRIMARY') & (g.cost_model == 'STRESS')]
        if len(b):
            out[sid] = dict(trades=b.trades_2023_24.iloc[0], base_net=b.net_usd_total.iloc[0],
                            stress_net=(s.net_usd_total.iloc[0] if len(s) else None), ledger_rows=len(g))
        else:
            out[sid] = dict(ledger_rows=len(g))
    return out, hashlib.sha256(p.read_bytes()).hexdigest()

def arena_numbers():
    out = {}
    c = pd.read_csv(WS / 'trillzz_economic_audit/outputs/cumulative_ledger_with_d20.csv')
    for r in c.itertuples():
        out[r.id] = dict(trades=r.trades, base_net=r.base_net, stress_net=r.stress_net, mean_R=r.mean_R)
    p = pd.read_csv(WS / 'trillzz_d2/prior_session_ledger.csv')
    for sid, g in p.groupby('strategy'):
        b = g[g.scenario == 'base']; s = g[g.scenario == 'stress']
        out[sid] = dict(trades=b.trade_count.iloc[0], base_net=b.net_usd.iloc[0], stress_net=s.net_usd.iloc[0])
    return out

def main():
    on, opus_sha = opus_numbers(); an = arena_numbers()
    recs = []
    for (i, lin, name, m, ex, st, rel, rtype, note, src) in ROWS:
        fam = MECH[m][0]
        n = (on.get(i) if lin == 'OPUS' else an.get(i)) or {}
        if i == 'S008':
            n = dict(n, base_net_note='PRIMARY results INVALID (leg-drop bug); see S008R')
        recs.append(dict(id=i, lineage=lin, name=name, mechanism_id=m, mechanism=MECH[m][1], family_id=fam,
                         family=FAMILIES.get(fam, 'UNKNOWN'), executed=ex, status=st, related_ids=rel,
                         relation=rtype, independently_validated='NO', trades=n.get('trades'),
                         base_net_usd=n.get('base_net'), stress_net_usd=n.get('stress_net'),
                         opus_ledger_rows=n.get('ledger_rows'), note=(note + (' ' + n['base_net_note'] if 'base_net_note' in n else '')).strip(),
                         source=src))
    df = pd.DataFrame(recs)
    df.to_csv(HERE / 'mechanism_registry.csv', index=False)
    (HERE / 'mechanism_registry.json').write_text(json.dumps(json.loads(df.to_json(orient='records')), indent=1))

    ex = df[df.executed.isin(['Y', 'DIAG'])]
    fam_rows = []
    for f, title in FAMILIES.items():
        mem = df[df.family_id == f]
        if not len(mem):
            continue
        fam_rows.append(dict(family_id=f, family=title, narrow_mechanisms=';'.join(sorted(mem.mechanism_id.unique())),
                             members=';'.join(mem.id), executed_members=';'.join(mem[mem.executed.isin(['Y','DIAG'])].id),
                             best_status=('RESEARCH_ONLY' if (mem.status == 'RESEARCH_ONLY').any() else
                                          'INCONCLUSIVE' if mem.status.str.startswith('INCONCLUSIVE').any() else
                                          'REJECTED' if mem.executed.isin(['Y','DIAG']).any() else 'NOT_EXECUTED')))
    pd.DataFrame(fam_rows).to_csv(HERE / 'mechanism_families.csv', index=False)

    dup = df[df.relation.isin(['DUPLICATE_OF', 'CHILD_OF'])]
    counts = {
     'scope': 'Known registry only (Opus S001-S019 + Arena A1/D1/D2). Coverage INCOMPLETE: see coverage_gaps.csv. No global-novelty claim.',
     'executed_implementations': int(len(ex)),
     'executed_implementations_by_lineage': ex.lineage.value_counts().to_dict(),
     'executed_implementations_ids': list(ex.id),
     'economically_distinct_narrow_mechanisms_executed': int(ex.mechanism_id.nunique()),
     'economically_distinct_broad_families_executed': int(ex.family_id.nunique()),
     'narrow_mechanisms_registered_incl_blocked': int(df[df.mechanism_id != 'M99'].mechanism_id.nunique()),
     'implementations_that_repeat_an_earlier_mechanism': list(dup.id),
     'first_executions_of_previously_blocked_catalogue_ideas': list(df[df.relation == 'FIRST_EXECUTION_OF'].id),
     'independently_validated_candidates': 0,
     'research_only': list(df[df.status == 'RESEARCH_ONLY'].id),
     'opus_trial_ledger_config_scenario_rows': int(sum(v.get('ledger_rows', 0) or 0 for v in on.values())),
     'opus_trial_ledger_sha256': opus_sha,
    }
    (HERE / 'discovery_counts.json').write_text(json.dumps(counts, indent=1, default=int))

    gaps = [
     ('S041 catalogue', 'Cited by the Arena economic audit; not in either workspace', 'INCOMPLETE'),
     ('X01 weekday calendar screen', 'Cited by the D1 preregistration; not supplied', 'INCOMPLETE'),
     ('"200-strategy" original catalogue', 'Cited by trillzz_economic_audit/01_FROZEN_RESEARCH.md; not supplied', 'INCOMPLETE'),
     ('108-row historical CSV / 36 configurations / 2 placebos', 'Described in the D1 register; never imported. The current Opus TRIAL_LEDGER (476 rows) is a later, larger version, and it cannot be proven to contain the 108 rows', 'INCOMPLETE'),
     ('HANDOFF_TRILLZZ_TRUE_OPUS_ENGINE_V4_20261120.zip, outputs(4).zip', 'Listed as missing in uploads/00_ARENA_START_HERE.txt', 'INCOMPLETE'),
     ('Other agents / model runs', 'Not supplied; any of them may already have tested mechanisms listed here as new', 'INCOMPLETE'),
     ('Opus records', 'Frozen at the sealed batch-6 checkpoint 2026-11-20T22:19:07Z (handoff zip sha 71e5b4f6...). Later Opus changes are NOT included', 'FROZEN_VERSION'),
    ]
    with open(HERE / 'coverage_gaps.csv', 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['item', 'detail', 'coverage']); w.writerows(gaps)
    # corrected Arena cumulative ledger: original rows untouched, lineage columns appended
    c = pd.read_csv(WS / 'trillzz_economic_audit/outputs/cumulative_ledger_with_d20.csv')
    look = df.set_index('id')
    c['mechanism_id'] = c.id.map(look.mechanism_id); c['family_id'] = c.id.map(look.family_id)
    c['historical_parent_or_duplicate_of'] = c.id.map(lambda i: look.related_ids[i] if look.relation[i] in ('CHILD_OF','DUPLICATE_OF') else '')
    c['counts_as_new_mechanism'] = c.id.map(lambda i: 'NO' if look.relation[i] in ('CHILD_OF','DUPLICATE_OF','SIBLING','FIRST_EXECUTION_OF') else 'YES_WITHIN_KNOWN_REGISTRY')
    c['evidence_flag'] = c.id.map(lambda i: 'PIT_DEFECT_NOT_EVIDENCE' if i == 'D2-02' else '')
    c.to_csv(HERE / 'corrected_d2_ledger_with_lineage.csv', index=False)
    print(json.dumps(counts, indent=1, default=int))

if __name__ == '__main__':
    main()
