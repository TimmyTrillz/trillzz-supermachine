//+------------------------------------------------------------------+
//| TRZ RiskEngine.mqh - FundedNext Stellar Lite $5K risk engine      |
//| Port of shared/risk_engine/risk_engine.py. Paper/demo research.   |
//| Server day = TimeTradeServer() date (broker midnight reset).      |
//+------------------------------------------------------------------+
#property strict
#ifndef TRZ_RISKENGINE_MQH
#define TRZ_RISKENGINE_MQH

struct TRZLimits
  {
   double initial, floor_, daily, floor_buffer, daily_buffer, kill_buffer;
   double risk_per_trade, max_open_risk;
   int    max_open, min_hold_s, keepalive_days, friday_cutoff_utc, week_open_block_h;
   int    rollover_from_utc, rollover_to_utc;   // block entries when hour in [from,24) or [0,to)
   double commission_side, slip_points, stop_slip_points, min_risk;   // D 0.13: costs in sizing; smallest risk worth taking
   void   Defaults()
     {
      initial=5000; floor_=4600; daily=200; floor_buffer=50; daily_buffer=40; kill_buffer=20;
      risk_per_trade=25; max_open_risk=75; max_open=2; min_hold_s=60; keepalive_days=50;
      friday_cutoff_utc=19; week_open_block_h=4; rollover_from_utc=20; rollover_to_utc=1;
      commission_side=7.0; slip_points=3; stop_slip_points=5; min_risk=10.0;
     }
  };

struct TRZPos
  {
   long     id; string symbol; int side; double lots, entry, stop, target; datetime opened; string module;
   int      max_hold_bars; int bars_held;
  };

class CTRZRiskEngine
  {
public:
   TRZLimits L;
   double   balance, day_start_balance; datetime day; int closed, quick, trading_days; datetime last_trade;
   datetime last_tday; string halted; string frozen;   // frozen: no room left above the floor buffer (D 0.13)
   TRZPos   pos[]; 

            CTRZRiskEngine(void) { L.Defaults(); balance=L.initial; day_start_balance=balance; day=0; closed=0; quick=0;
                                   trading_days=0; last_trade=0; last_tday=0; halted=""; frozen=""; ArrayResize(pos,0); }
   datetime ServerDay(datetime server_time) { MqlDateTime s; TimeToStruct(server_time,s); s.hour=0; s.min=0; s.sec=0; return StructToTime(s); }
   void     Roll(datetime server_time) { datetime d=ServerDay(server_time); if(d!=day){ day=d; day_start_balance=balance; } }

   // value of a 1.0 price move for 1 lot, in account currency
   double   ValuePerPoint(string sym)
     {
      double tv=SymbolInfoDouble(sym,SYMBOL_TRADE_TICK_VALUE_LOSS), ts=SymbolInfoDouble(sym,SYMBOL_TRADE_TICK_SIZE);
      return (ts>0 ? tv/ts : 0);
     }
   double   PosPnL(const TRZPos &p, double price) { return p.side*(price-p.entry)*ValuePerPoint(p.symbol)*p.lots; }
   double   MarkPrice(const TRZPos &p) { return p.side>0 ? SymbolInfoDouble(p.symbol,SYMBOL_BID) : SymbolInfoDouble(p.symbol,SYMBOL_ASK); }
   double   Floating(void) { double f=0; for(int i=0;i<ArraySize(pos);i++) f+=PosPnL(pos[i],MarkPrice(pos[i])); return f; }
   double   Equity(void) { return balance+Floating(); }
   double   WorstOpen(void) { double w=0; for(int i=0;i<ArraySize(pos);i++) w+=MathMax(0.0,-PosPnL(pos[i],pos[i].stop)); return w; }

   double   Size(string sym, double entry, double stop, double risk, string &why)
     {
      // D 0.13: $ loss per lot if stopped = distance + round-trip commission + entry slippage + stop slippage (gap/tick past stop)
      double pt=SymbolInfoDouble(sym,SYMBOL_POINT), vpp=ValuePerPoint(sym);
      double per_lot=(MathAbs(entry-stop)+(L.slip_points+L.stop_slip_points)*pt)*vpp+2*L.commission_side;
      double mn=SymbolInfoDouble(sym,SYMBOL_VOLUME_MIN), st=SymbolInfoDouble(sym,SYMBOL_VOLUME_STEP), mx=SymbolInfoDouble(sym,SYMBOL_VOLUME_MAX);
      if(per_lot<=0 || st<=0){ why="bad stop or symbol spec"; return 0; }
      double lots=MathFloor(risk/per_lot/st+1e-9)*st;
      if(lots<mn){ why=StringFormat("min lot risks $%.2f > $%.2f",mn*per_lot,risk); return 0; }
      why="ok"; return MathMin(lots,mx);
     }

   bool     TimeBlocked(datetime utc, string &why)
     {
      MqlDateTime u; TimeToStruct(utc,u);
      if(u.hour>=L.rollover_from_utc || u.hour<L.rollover_to_utc){ why="rollover window"; return true; }
      if(u.day_of_week==6 || u.day_of_week==0){ why="weekend"; return true; }
      if(u.day_of_week==1 && u.hour<L.week_open_block_h){ why="week-open block"; return true; }
      if(u.day_of_week==5 && u.hour>=L.friday_cutoff_utc){ why="Friday cutoff"; return true; }
      return false;
     }

   // returns lots (0 = refuse) and a reason
   double   CanEnter(string sym, double entry, double stop, double risk, string &why)
     {
      datetime srv=TimeTradeServer(); Roll(srv);
      if(halted!=""){ why="halted: "+halted; return 0; }
      if(TimeBlocked(TimeGMT(),why)) return 0;
      if(ArraySize(pos)>=L.max_open){ why="max open positions"; return 0; }
      if(risk<=0) risk=L.risk_per_trade;
      double lots=Size(sym,entry,stop,risk,why); if(lots<=0) return 0;
      double wo=WorstOpen(), new_risk=risk;
      if(wo+new_risk>L.max_open_risk){ why="max open risk"; return 0; }
      double realized_today=day_start_balance-balance;
      if(realized_today+wo+new_risk>L.daily-L.daily_buffer){ why="daily loss guard"; return 0; }
      double room=balance-wo-(L.floor_+L.floor_buffer);
      if(new_risk>room)
        {
         // D 0.13: shrink the trade to the room left above the floor buffer (never larger than asked; no escalation)
         if(room>=L.min_risk){ lots=Size(sym,entry,stop,room,why); if(lots<=0) return 0; why="ok (shrunk to floor room)"; return lots; }
         if(ArraySize(pos)==0) frozen=StringFormat("balance %.2f leaves $%.2f above floor+buffer (< $%.2f min risk)",balance,room,L.min_risk);
         why="floor guard"; return 0;
        }
      why="ok"; return lots;
     }

   void     OnOpen(TRZPos &p) { Roll(TimeTradeServer()); int n=ArraySize(pos); ArrayResize(pos,n+1); pos[n]=p; last_trade=TimeTradeServer(); }
   bool     CanClose(int i) { return (TimeTradeServer()-pos[i].opened)>=L.min_hold_s; }
   double   OnClose(int i, double price, double costs)
     {
      datetime srv=TimeTradeServer(); Roll(srv);
      double pnl=PosPnL(pos[i],price)-costs; balance+=pnl; closed++; last_trade=srv;
      if(srv-pos[i].opened<30) quick++;
      if(MathAbs(pnl)>1e-9 && ServerDay(srv)!=last_tday){ trading_days++; last_tday=ServerDay(srv); }
      int n=ArraySize(pos); for(int k=i;k<n-1;k++) pos[k]=pos[k+1]; ArrayResize(pos,n-1);
      if(balance<L.floor_) halted="floor breached";
      if(frozen!="" && balance-(L.floor_+L.floor_buffer)>=L.min_risk) frozen="";
      return pnl;
     }
   // actions: 1 = flatten all, 2 = keep-alive due, 4 = quick-strike warning
   int      Check(void)
     {
      datetime srv=TimeTradeServer(); Roll(srv); int a=0; double eq=Equity();
      if(ArraySize(pos)>0 && (day_start_balance-eq>=L.daily-L.kill_buffer || eq<=L.floor_+L.kill_buffer/2)) a|=1;
      if(last_trade>0 && (srv-last_trade)>=L.keepalive_days*86400 && halted=="") a|=2;
      if(closed>0 && (double)quick/closed>=0.25) a|=4;
      return a;
     }
  };
#endif
