"""C25 (PREREG f37b89e4) MOF weekly flows -> JPY; C26 (PREREG 59390b13) SNB sight deposits -> CHF."""
import sys, os, pandas as pd
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from flows_signals import mof, snb
from weekly_flow_run import run
from c10 import B
pd.set_option('display.width',250)
cols=['v','Dn','DmeanR','Dt','Vn','VmeanR','VgrossR','Vt','VsmeanR','twin_p','Vyears_pos','tpy','PF','p_holm','G1','G2','G3','G4','PASS']
which=sys.argv[1]
if which=='C25':
    R=run('C25',mof()[0],{'USDJPY':['USDJPY'],'JPY4':['USDJPY','EURJPY','GBPJPY','AUDJPY']},f'{B}/results/c25')
else:
    R=run('C26',snb()[0],{'EURCHF':['EURCHF'],'CHF2':['EURCHF','USDCHF']},f'{B}/results/c26')
R.to_csv(f'{B}/results/{which}_results.csv',index=False); print(R[[c for c in cols if c in R]].to_string())
