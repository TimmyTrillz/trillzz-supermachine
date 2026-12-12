import pickle,sys,numpy as np,pandas as pd
sys.path.insert(0,'/mnt/project-files/strategy-research/shared'); import challenge_sim as cs
def stream(d, B=37.5, cap=5000):
    u=np.minimum(np.floor(B/d.risk_u+1e-9),np.floor(cap/d.entry))
    tr=pd.DataFrame({'entry':pd.to_datetime(d.entry_t),'exit':pd.to_datetime(d.exit_t),'R':u*d.pnl_u/B})[u>0]
    return tr.sort_values('entry').reset_index(drop=True)
def maxopen(tr, k):
    keep=[]; ex=[]
    for i,(e,x) in enumerate(zip(tr.entry,tr.exit)):
        ex=[z for z in ex if z>e]
        if len(ex)<k: keep.append(i); ex.append(x)
    return tr.iloc[keep].reset_index(drop=True)
if __name__=='__main__':
    cs.INACTIVE=10**6   # deployment places a minimal keep-alive trade each month
    T=pickle.load(open(sys.argv[1],'rb'))
    for v in sys.argv[2:]:
        tr=maxopen(stream(T[v]),2)
        print(v,'n',len(tr),'mR',tr.R.mean().round(3),'perYr',round(len(tr)/10,1))
        for risk in (25,37.5):
            for hz in (365,1095):
                rp=cs.replay(tr,risk,horizon=hz); print('  risk',risk,'hz',hz, rp.result.value_counts(normalize=True).round(2).to_dict())
