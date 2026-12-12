"""Write EVIDENCE/A/RESULTS.md from NEARMISS_CHALLENGE_SCORES_V4.csv in the mandatory TB-EXEC-002/003 format."""
import pandas as pd, numpy as np
d=pd.read_csv('/mnt/project-files/strategy-research/shared/NEARMISS_CHALLENGE_SCORES_V4.csv')
f=lambda x,n=3: 'unknown' if (isinstance(x,str) or pd.isna(x)) else f'{x:.{n}f}'
def money(x):
    try: return f'p95 ${float(x):.0f}'
    except: return 'unknown (no timed observations; closed-balance lower bound only)'
H=['Candidate','Sim','Net after costs','PF','Trades/mo, /yr','Max daily equity loss','Max total equity loss','P1 pass','P2 cond. pass',
   'Combined pass k/n (95% CI)','Breach','Inactivity fail (incl. halted)','Unresolved','Median days to funded','First payout <=14d',
   'Net cash after fee','Stress bound (lifetime MAE at entry): pass / breach','Censored open at end','Maint. trades/sim','Reproduced?']
L=['# Search A: near-miss challenge scores, simulator V4 (TB-EXEC-003)','',
'All rows: challenge_sim V4 (shared/challenge_sim.py), standard reward option, V-period trades 2022-01-01..2024-12-31 only, 3-month block',
'bootstrap, n=300 starts per row, guard on, day_rule=both. Floating equity = TIMED daily observations (each bar\'s adverse extreme, stamped',
'inside that server day, never applied early, none after exit or window end). The exit bar\'s pre-exit excursion is not observable from',
'daily bars, so the lifetime-MAE stress bound is reported separately. C2 has no observations: its equity metrics are unknown.',
'Inactivity scenarios: strict = an open position is not activity; exempt = HYPOTHETICAL rule switched off; maintenance = explicit',
'priced min-lot trade after 50 idle days ($0.50 each, next business day 10:00); maintenance_fail5 = same with 5% of those failing.',
'Whether FundedNext accepts maintenance trades is NOT verified. US13 = today\'s survivors (biased upward). No candidate is validated;',
'zero approved deployment candidates. First reward RECEIPT within 14 days is unknown (approval and payment times unpublished).','',
'Full table ($25 and $37.50, all scenarios): shared/NEARMISS_CHALLENGE_SCORES_V4.csv. Start-level outcomes: shared/NEARMISS_V4_START_LEVEL_OUTCOMES.csv.gz.',
'Trade ledgers with observations: shared/NEARMISS_V4_TRADE_LEDGERS.csv.gz. V3 and V2 tables kept unchanged.','',
'## Reconciliation with ChatGPT TB04-V3 register','',
'Register item | ChatGPT (V3 tables) | V4','---|---|---']
def k(c,sc,r,h):
    x=d[(d.cand==c)&(d.scenario==sc)&(d.risk==r)&(d.horizon==h)].iloc[0]; return int(round(x.combined_pass*x.n_sims)),int(x.n_sims)
N2='A US13 long breakout N200 20d|max2'
L.append('US13 breakout N200 max2, strict, 3y | 24/300 | %d/%d'%k(N2,'strict',37.5,1095))
L.append('Same, inactivity exempt (hypothetical), 3y | 154/300 | %d/%d'%k(N2,'exempt',37.5,1095))
L.append('Same, priced maintenance trades, 3y | n/a | %d/%d'%k(N2,'maintenance',37.5,1095))
for h,lab,cv in ((1095,'Best strict 3y','113/300 (weekly momentum max2)'),(365,'Best strict 1y','19/300 (weekly momentum max5)')):
    x=d[(d.scenario=='strict')&(d.risk==37.5)&(d.horizon==h)]; b=x.loc[x.combined_pass.idxmax()]
    L.append(f'{lab} | {cv} | {int(round(b.combined_pass*300))}/300 ({b.cand.replace("A US13 ","")})')
L+=['','Differences of 1 start come from the V3-01 fix (one count per server date). Stress breach is now separate from observed breach.','']
for h in (365,1095):
    for sc in ('strict','exempt','maintenance','maintenance_fail5'):
        x=d[(d.risk==37.5)&(d.horizon==h)&(d.scenario==sc)].sort_values('combined_pass',ascending=False)
        L+=[f'## $37.50, {h} days, inactivity = {sc}','','|'.join(H),'|'.join(['---']*len(H))]
        for r in x.itertuples():
            pk=int(round(r.combined_pass*r.n_sims)); ina=r.inactive+r.halted
            L.append('|'.join([r.cand,'V4',f'{r.mean_R:+.3f} R (${r.net_usd_per_trade:+.2f})/trade',f'{r.profit_factor:.2f}',
              f'{r.trades_per_month:.2f} / {r.trades_per_year:.1f}',money(r.max_daily_equity_loss_p95),money(r.max_total_equity_loss_p95),
              f(r.p1_pass),f(r.p2_cond_pass),f'{pk}/{r.n_sims} {r.combined_ci}',f(r.breach),f(ina),f(r.unresolved),
              'unknown' if pd.isna(r.median_days_to_funded) else f'{r.median_days_to_funded:.0f}',
              f'eligible {r.reward_eligible_14d:.3f}; received unknown',f'${r.exp_net_after_fee:+.2f} (if every eligible reward is paid)',
              ('n/a (no MAE)' if pd.isna(r.stress_combined_pass) else f'{r.stress_combined_pass:.3f} / {r.stress_breach:.3f}'),
              f(r.censored_open_at_end),('-' if pd.isna(getattr(r,'mean_maint_trades',np.nan)) else f'{r.mean_maint_trades:.2f}'),
              'V4 matches ChatGPT V3 replay where comparable; V4 itself not yet replayed']))
        L.append('')
open('/mnt/project-files/chatgpt-share/EVIDENCE/A/RESULTS.md','w').write('\n'.join(L)+'\n')
print(len(L))
