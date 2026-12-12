import pandas as pd, numpy as np, sys
from load import load
from strategies import run_h1, run_h2, run_h3
hx=load('XAUUSD'); ha=load('AUDUSD'); hj=load('USDJPY')
out={}
for stress in (False, True):
    tag='stress' if stress else 'base'
    out[('H1',tag)]=run_h1(hx,stress)
    out[('H2',tag)]=run_h2(hx,hj,ha,stress)
    out[('H3',tag)]=run_h3(hx,stress)
pd.to_pickle(out,'/home/claude/research/results.pkl')
print('done')
