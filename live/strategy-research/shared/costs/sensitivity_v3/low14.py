import pickle, glob, sys, numpy as np, pandas as pd
sys.path.insert(0,'/mnt/project-files/strategy-research/higher-risk/code'); from run_search import DSTART
ref=pd.read_csv('/mnt/project-files/strategy-research/shared/costs/REPRICE_HR_FX_NEARMISS.csv').set_index('vid')
rows=[]
for f in sorted(glob.glob('/home/claude/research/reprice/low_trades_*_base.pkl')):
    if 'ALL' in f: continue
    vs=2022 if 'B6_XFX10' in f else 2018
    for vid,df in pickle.load(open(f,'rb')).items():
        if vid not in ref.index or len(df)==0: continue
        B=50.0; R0=df.u50*df.pnl_u/B
        assert np.allclose(R0,df.R,atol=1e-9), (vid,'R mismatch')
        r2=df.risk_u+0.07; u2=np.floor(B/r2+1e-9); R2=u2*(df.pnl_u-0.07)/B
        et=pd.to_datetime(df.entry_t); y=et.dt.year; ds=pd.Timestamp(DSTART.get(vid.split('|')[0],'2015-01-01'))
        out=dict(vid=vid)
        for nm,R in (('low7',R0),('low14',R2)):
            for per,m in (('D',(et>=ds)&(y<vs)),('V',(y>=vs)&(y<2025))):
                x=R[m&(df.u50>0) if nm=='low7' else m&(u2>0)]; out[f'{nm}_mR{per}']=x.mean(); out[f'{nm}_t{per}']=x.mean()/x.std()*np.sqrt(len(x)); out[f'{nm}_n{per}']=len(x)
        rows.append(out)
d=pd.DataFrame(rows).set_index('vid')
j=d.join(ref[['low_mRD','low_mRV','low_flag','base_mRV']])
print('check low7 vs stored (D,V max abs diff):',(j.low7_mRD-j.low_mRD).abs().max(),(j.low7_mRV-j.low_mRV).abs().max(), 'n',len(j))
j['low14_flag']=(j.low14_tD>=2)&(j.low14_mRV>0)&(j.low14_tV>=2)
print(j[['low7_mRD','low7_tD','low7_mRV','low7_tV','low14_mRD','low14_tD','low14_mRV','low14_tV','low14_flag']].sort_values('low14_tD').tail(8).round(3).to_string())
print('mean shift D',(j.low14_mRD-j.low7_mRD).mean(),'V',(j.low14_mRV-j.low7_mRV).mean())
j.round(5).to_csv('/home/claude/sens/HR_LOW14.csv')
