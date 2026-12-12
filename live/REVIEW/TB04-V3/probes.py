import challenge_sim as c, pandas as pd
def frame(rows):
 return c._prep(pd.DataFrame(rows,columns=['entry','exit','R','mae']))
def day(n): return pd.Timestamp('2024-01-01')+pd.Timedelta(days=n)
def t(n,r=1,m=0):return (day(n),day(n)+pd.Timedelta(hours=1),r,m)
def funded(rows):
 return c._phase(frame(rows),25,0,start=day(0),end=day(28),funded=True)['payouts']
print('late first trade',funded([t(10),t(14)]))
print('no subsequent event',funded([t(0)]))
print('single trade MAE -225',c._phase(frame([t(0,1,-9)]),25,400,floating='mae'))
print('one entry date two exits',c._phase(frame([t(0,8),(day(0)+pd.Timedelta(minutes=5),day(1),8,0)]),25,400))
print('missing payout timestamp',c.run_challenge(frame([t(0,8),t(1,8),t(2,4),t(3,4),t(4),t(20)]),25,end=day(28)))
