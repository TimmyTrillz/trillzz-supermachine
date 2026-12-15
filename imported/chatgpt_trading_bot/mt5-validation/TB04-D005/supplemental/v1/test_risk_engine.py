import datetime as dt
from risk_engine import Account, Position, Limits, server_day
T=lambda s: dt.datetime.fromisoformat(s)
P={'EURUSD':1.1000}
def acct(**kw): return Account(lim=Limits(**kw))
def test_sizing_fx():  # 50-pip stop at $25: cost-free 0.05 lots; D 0.13 adds $14 RT commission + 0.8 pip slip -> 0.04 lots
    a=acct(); lots,_=a.size(1.1000,1.0950,100000); assert abs(lots-0.04)<1e-9
    a=acct(commission_side=0,slip_price=0,stop_slip_price=0); lots,_=a.size(1.1000,1.0950,100000); assert abs(lots-0.05)<1e-9
def test_worst_stop_loss_within_risk():  # A's tester saw $41.16 on $37.50; with costs in sizing the stopped loss incl. slip stays <= risk
    a=acct(risk_per_trade=37.5); lots,_=a.size(1.1000,1.0980,100000)
    loss=(0.0020+a.lim.slip_price+a.lim.stop_slip_price)*100000*lots+2*7*lots; assert loss<=37.5
def test_floor_room_shrinks_trade():
    a=acct(risk_per_trade=37.5,max_open=4,max_open_risk=150); a.balance=4680; a.day_start_balance=4680
    lots,why=a.can_enter(T('2026-01-06 10:00'),1.1,1.095,100000,P); assert lots>0 and 'shrunk' in why and not a.frozen
def test_frozen_when_no_room():
    a=acct(risk_per_trade=37.5,max_open=4,max_open_risk=150); a.balance=4655; a.day_start_balance=4655
    lots,why=a.can_enter(T('2026-01-06 10:00'),1.1,1.095,100000,P); assert lots==0 and why=='floor guard' and a.frozen
def test_min_lot_too_big():  # gold 0.01 lot = 1 oz; $40 stop on 1 oz > $25
    a=acct(); lots,why=a.size(2000,1960,100); assert lots==0 and 'min lot' in why
def test_rollover_and_weekend_blocks():
    a=acct()
    assert a.can_enter(T('2030-01-07 21:30'),1.1,1.095,100000,P)[1]=='rollover window'
    assert a.can_enter(T('2030-01-06 23:00'),1.1,1.095,100000,P)[0]==0      # Sunday
    assert a.can_enter(T('2030-01-11 19:30'),1.1,1.095,100000,P)[1]=='Friday cutoff'
    assert a.can_enter(T('2030-01-08 10:00'),1.1,1.095,100000,P)[0]>0
def test_daily_guard_blocks_before_firm_limit():
    a=acct(risk_per_trade=37.5,max_open=6,max_open_risk=1000); t=T('2030-01-08 10:00')
    for i in range(4):
        lots,_=a.can_enter(t,1.1,1.095,100000,P); assert lots>0
        a.on_open(Position(str(i),'EURUSD',1,lots,1.1,1.095,t,100000),t)
    lots,why=a.can_enter(t,1.1,1.095,100000,P)   # 4*37.5=150 + 37.5 = 187.5 > 200-40
    assert lots==0 and why=='daily loss guard'
def test_net_daily_and_kill_switch():
    a=acct(); t=T('2030-01-08 10:00'); a.roll(t)
    a.on_open(Position('w','EURUSD',1,0.05,1.1,1.095,t,100000),t); a.on_close('w',1.1100,t+dt.timedelta(hours=1))  # +$50
    a.on_open(Position('x','EURUSD',1,0.30,1.1,1.090,t,100000),t+dt.timedelta(hours=2))
    acts=a.check(t+dt.timedelta(hours=3),{'EURUSD':1.0930})   # floating -$210, net day -$160 -> no kill yet (kill at 180)
    assert 'FLATTEN_ALL' not in acts
    acts=a.check(t+dt.timedelta(hours=3),{'EURUSD':1.0922})   # floating -$234, net -$184 -> kill
    assert 'FLATTEN_ALL' in acts
def test_server_day_rollover():  # 21:59 UTC Jan (UTC+2) is 23:59 server; 22:00 UTC is next server day
    assert server_day(T('2030-01-08 21:59'))!=server_day(T('2030-01-08 22:00'))
    assert server_day(T('2030-07-08 20:59'))!=server_day(T('2030-07-08 21:00'))  # summer UTC+3
def test_min_hold_and_keepalive():
    a=acct(); t=T('2030-01-08 10:00'); a.on_open(Position('q','EURUSD',1,0.01,1.1,1.095,t,100000),t)
    assert not a.can_close('q',t+dt.timedelta(seconds=20)) and a.can_close('q',t+dt.timedelta(seconds=61))
    a.on_close('q',1.1001,t+dt.timedelta(seconds=61))
    assert 'KEEPALIVE_DUE' in a.check(t+dt.timedelta(days=51),P)
def test_trading_days_count_nonzero_only():
    a=acct(); t=T('2030-01-08 10:00'); a.on_open(Position('z','EURUSD',1,0.01,1.1,1.095,t,100000),t); a.on_close('z',1.1,t+dt.timedelta(minutes=5))
    assert len(a.trading_days)==0
if __name__=='__main__':
    for k,f in list(globals().items()):
        if k.startswith('test_'): f(); print('ok',k)
