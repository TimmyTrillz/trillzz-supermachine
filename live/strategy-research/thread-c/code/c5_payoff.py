"""C5: challenge+funded payoff model (Stellar Lite $5k, 21-day/80% option).
EV in $ per attempt for iid trades with edge e (R), payoff W:1, risk r, 1 trade per trading day.
Breach rules: daily loss $200 counts the open trade at its stop (conservative), static floor $4,600.
Funded: payout at day 21 (calendar ~15 trading days) then every 14 cal days (~10 trading days) if balance>5000:
withdraw 80% of profit, balance reset to 5000. Fee $32.99 refunded at 3rd payout. Horizon in trading days."""
import numpy as np, sys
FEE=32.99
def run(e, W, r, horizon=504, n=20000, min_days=5, seed=1, rebuy=True):
    rng=np.random.default_rng(seed); p=(1+e)/(1+W)
    tot=np.zeros(n); passes=np.zeros(n); attempts=np.zeros(n)
    for k in range(n):
        d=0; cash=0.0; npass=0; natt=0
        while d<horizon:
            natt+=1; cash-=FEE
            # challenge phases
            ok=True
            for tgt in (400,200):
                bal=5000; days=0
                while True:
                    if d>=horizon: ok=False; break
                    if r>200 or bal-r<4600 and False: pass
                    out = r*W if rng.random()<p else -r
                    bal+=out; d+=1; days+=1
                    if bal<=4600: ok=False; break
                    if bal>=5000+tgt and days>=min_days: break
                if not ok: break
            if not ok:
                if not rebuy: break
                continue
            npass+=1
            # funded
            bal=5000; t=0; nxt=15; npay=0
            while d<horizon:
                out = r*W if rng.random()<p else -r
                bal+=out; d+=1; t+=1
                if bal<=4600: break
                if t>=nxt:
                    if bal>5000:
                        cash+=0.8*(bal-5000); bal=5000; npay+=1
                        if npay==3: cash+=FEE
                    nxt+=10
            if not rebuy: break
        tot[k]=cash; passes[k]=npass; attempts[k]=natt
    return tot.mean(), np.percentile(tot,[10,50,90]), passes.mean(), attempts.mean(), (tot>0).mean()
if __name__=='__main__':
    print('e W r | EV$ over horizon (rebuy) | p10 p50 p90 | passes attempts | P(profit)')
    for W in (1,2):
        for r in (25,37.5,50):
            for e in (-0.10,-0.05,0.0,0.05,0.10):
                m,q,ps,at,pp=run(e,W,r,n=4000)
                print(f'{e:+.2f} {W} {r:5.1f} | {m:8.1f} | {q[0]:7.0f} {q[1]:7.0f} {q[2]:7.0f} | {ps:4.2f} {at:5.1f} | {pp:.2f}',flush=True)
