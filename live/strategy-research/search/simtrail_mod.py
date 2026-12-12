import numpy as np, numba as nb
@nb.njit(cache=True)
def simtrail(o,h,l,c,sig,stopd,trd,maxhold,cost,sx,swl,sws,nights,feas):
    n=len(o); out=np.zeros((n,4)); k=0; i=0
    while i<n-1:
        s=sig[i]
        if s==0 or not feas[i] or stopd[i]<=0 or o[i+1]!=o[i+1]:
            i+=1; continue
        e=o[i+1]; sd=stopd[i]; stop=e-s*sd; best=e; j=i+1; swp=0.0; last=min(i+maxhold,n-1)
        while True:
            if s>0:
                if o[j]<=stop and j>i+1: ex=o[j]-sx; break
                if l[j]<=stop: ex=stop-sx; break
            else:
                if o[j]>=stop and j>i+1: ex=o[j]+sx; break
                if h[j]>=stop: ex=stop+sx; break
            if j>=last: ex=c[j]; break
            swp+=nights[j]*(swl[j] if s>0 else sws[j])
            if s>0:
                if c[j]>best: best=c[j]
                ts=best-trd[i]
                if ts>stop: stop=ts
            else:
                if c[j]<best: best=c[j]
                ts=best+trd[i]
                if ts<stop: stop=ts
            j+=1
        out[k,0]=i+1; out[k,1]=j; out[k,2]=s; out[k,3]=(s*(ex-e)-cost[i]+swp)/sd; k+=1
        i=j
    return out[:k]
