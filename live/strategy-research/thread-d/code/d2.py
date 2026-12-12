import sys, numpy as np, pandas as pd
sys.path.insert(0,'/mnt/project-files/strategy-research/thread-d/code'); import dsim, d1
from multiprocessing import Pool
B='/mnt/project-files/strategy-research/thread-d'
def F(r): return lambda s: r
def P(r1): return lambda s: r1 if s['phase']==0 else (r1/2 if s['phase']==1 else r1)
def C(x): return lambda s: float(np.clip(x/100*(s['bal']-4650),12.5,75))
def T50(s): return float(max(12.5,min(50,s['remaining']+25)))
def G50(s): return 25. if s['lir']>=3 else 50.
def V50(s):
    a=s['absr']; return 50. if len(a)<10 else float(50*np.clip(1/max(np.mean(a),1e-6),0.5,1.5))
RULES={'F25':F(25),'F37.5':F(37.5),'F50':F(50),'F62.5':F(62.5),'F75':F(75),'P50/25':P(50),'P75/37.5':P(75),'C10':C(10),'C15':C(15),'T50':T50,'G50':G50,'V50':V50}
MO=lambda r: max(1,int(150//max(r,1e-9)))
STREAMS={'S1':['K1_GAPFOLLOW','E1_PREFOMC'],'S2':['K1_GAPFOLLOW','E1_PREFOMC','K2_PEAD']}
def job(a):
    sn,cost,w0,w1,rn,fl,h=a
    tr=d1.combine(STREAMS[sn],cost,w0,w1,maxopen=6)[['entry','exit','R','sym']]
    return dict(stream=sn,cost=cost,window=w0[:4],rule=rn,floating=fl,horizon=h,**dsim.boot(tr,RULES[rn],MO,h,500,0,fl))
if __name__=='__main__':
    jobs=[(s,c,w0,w1,r,fl,365) for s in STREAMS for c in ('base','stress') for w0,w1 in (('2022-01-01','2025-01-01'),('2018-01-01','2025-01-01')) for r in RULES for fl in ('none','stop')]
    with Pool(4) as p: R=pd.DataFrame(p.map(job,jobs,chunksize=4))
    R.to_csv(f'{B}/results/D2_sizing.csv',index=False); pd.set_option('display.width',250)
    print(R[(R.window=='2022')].pivot_table(index=['stream','rule'],columns=['cost','floating'],values=['pass_','breach']).round(3).to_string())
