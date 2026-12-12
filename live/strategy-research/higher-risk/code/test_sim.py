import numpy as np, pandas as pd
from sim import *
# synthetic EURUSD-like bars, spread table 1.0 pip, slip 0.3 pip normal, 1.3 pip on stop
idx = pd.date_range('2015-03-02 08:00', periods=8, freq='15min')
m = pd.DataFrame({'o':[1.1000,1.1005,1.1010,1.0990,1.1020,1.1030,1.1040,1.1050],
                  'h':[1.1008,1.1012,1.1015,1.0995,1.1025,1.1035,1.1045,1.1055],
                  'l':[1.0998,1.1003,1.0985,1.0980,1.1015,1.1025,1.1035,1.1045],
                  'c':[1.1005,1.1010,1.0990,1.0992,1.1030,1.1040,1.1050,1.1052],
                  'spr':[np.nan]*8,'server':idx}, index=idx)
cm = CostModel('EURUSD')
# long at bar0, stop 20 pips, no target, time exit bar 6
df = simulate('EURUSD', m, cm, [0], [1], [0.0020], [0], [6])
e = 1.1000 + 0.0001 + 0.00003
assert abs(df.entry[0]-e) < 1e-9, df.entry[0]
# stop = e-0.0020 = 1.09813; bar2 low 1.0985 > stop; bar3 low 1.0980 <= stop -> stop at stop - 1.3 pip
stop = e - 0.0020
assert df.how[0] == 1 and df.xx[0] == 3 and abs(df.exit[0]-(stop-0.00013)) < 1e-9
assert abs(df.pnl_u[0] - ((stop-0.00013-e)*1000 - 0.14)) < 1e-9
# short at bar0, stop 40 pips, target 10 pips: entry bid - slip; target hit when ask low <= tgt
df = simulate('EURUSD', m, cm, [0], [-1], [0.0040], [0.0010], [7])
e = 1.1000 - 0.00003; tgt = e - 0.0010
# ask lows: bar0 1.0999, bar1 1.1004, bar2 1.0986 <= tgt (1.09897) -> target bar2; ask high bar2 1.1016 < stop 1.10397
assert df.how[0] == 2 and df.xx[0] == 2 and abs(df.exit[0]-tgt) < 1e-9, df
# time exit long: bar4 entry, exit at bar6 open bid - slip
df = simulate('EURUSD', m, cm, [4], [1], [0.0050], [0], [6])
assert df.how[0] == 0 and abs(df.exit[0]-(1.1040-0.00003)) < 1e-9
# gap through stop at open (short): entry bar3 open 1.0990, stop 10 pips -> stop 1.10997; bar4 ask open 1.1021 > stop
df = simulate('EURUSD', m, cm, [3], [-1], [0.0010], [0], [7])
assert df.how[0] == 1 and df.xx[0] == 4 and abs(df.exit[0]-(1.1020+0.0001+0.00013)) < 1e-9
# nights: Tue 20:00 -> Thu 22:00 crosses Tue 21 (1) + Wed 21 (3) = 4
assert nights_21utc([pd.Timestamp('2015-03-03 20:00')],[pd.Timestamp('2015-03-05 22:00')])[0] == 4+1  # + Thu 21:00
assert nights_21utc([pd.Timestamp('2015-03-06 20:00')],[pd.Timestamp('2015-03-09 22:00')])[0] == 2  # Fri + Mon
# short time exit: buy back at ask open + slip
df = simulate('EURUSD', m, cm, [4], [-1], [0.0050], [0], [6])
assert df.how[0] == 0 and abs(df.exit[0]-(1.1040+0.0001+0.00003)) < 1e-9
# round trip of a flat market costs spread + 2 slips + commission
m2 = m.copy(); m2[['o','h','l','c']] = 1.1
df = simulate('EURUSD', m2, cm, [0], [1], [0.0050], [0], [4])
assert abs(df.pnl_u[0] - (-(0.0001+0.00006)*1000 - 0.14)) < 1e-9
assert abs(df.risk_u[0] - ((0.0050+0.00013)*1000 + 0.14)) < 1e-9
# index: US500 long, flat market, spread 0.6, slip 0.15/side, $0.1 per point per unit
idx2 = pd.date_range('2019-03-04 14:00', periods=6, freq='15min')
mi = pd.DataFrame({'o':[2800.0]*6,'h':[2800.0]*6,'l':[2800.0]*6,'c':[2800.0]*6,'spr':[np.nan]*6,'server':idx2}, index=idx2)
ci = CostModel('US500')
df = simulate('US500', mi, ci, [0], [1], [10.0], [0], [4])
assert abs(df.pnl_u[0] - (-(0.6+0.3)*0.1)) < 1e-9, df.pnl_u[0]
assert abs(df.risk_u[0] - (10.0+0.15+0.6)*0.1) < 1e-9
assert nights_21utc([pd.Timestamp('2019-03-08 20:00')],[pd.Timestamp('2019-03-11 10:00')], triple=4)[0] == 3
print('all sim tests passed')
