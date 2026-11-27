#property strict
#property version "1.00"
#property tester_file "stellar-news.csv"
#include <Trade/Trade.mqh>

enum Phase { Study, Phase1, Phase2, Funded };
input Phase Mode=Phase1;
input double Allocation=5000;
input double VerifiedLossFloor=0;
input double FirmRiskPercent=3.0;
input int MinimumDays=2;
input long ApprovedLogin=0;
input datetime PhaseStartedServer=0;
input bool EnableAccountOrders=false;
input long Magic=26011205;
input int WinterOffsetHours=2;
input bool ServerUsesUsDst=true;
input double CommissionPerLot=14.0; // Total estimated opening and closing fee per lot.
input double TesterChargePerLot=0.0; // Use only on a tester group with zero native commission.
input double ExtraSlippagePips=0.0;
input double SpreadMultiplier=1.0;
input bool ResearchWithoutCalendar=false;
input string NewsFile="stellar-news.csv";
input string AuditFile="stellar-audit.csv";

const double Pip=0.0001;
CTrade trade;
bool tester, history_dirty=true, history_ok=false, entered=false, stopped=false;
bool news_ok=false, request_pending=false;
int audit=INVALID_HANDLE, guard=INVALID_HANDLE, server_day=-1, london_day=-1;
int filled_days=0;
double daily_closed=0, phase_closed=0, positive=0, quick_positive=0;
double tester_fees=0, submitted_budget=0;
datetime news_from, news_until, events[];
datetime signal_bar=0, attempted=0, last_minute=0, warning_day=0;
bool signal_buy=false;
double signal_close=0, signal_stop=0;
int daily_locked_on=-1;
string lock_key;
ulong tracked_id=0;
double minimum_move=0, maximum_move=0, trade_peak=0, trade_drawdown=0, stop_requested=0;
double entry_price=0, entry_volume=0;
datetime entry_time=0;
int entry_direction=0;
datetime last_entry=0;
datetime last_close_attempt=0;
ulong last_close_ticket=0;

datetime DateAt(const int y,const int m,const int d,const int h=0)
{
   MqlDateTime t={};
   t.year=y; t.mon=m; t.day=d; t.hour=h;
   return StructToTime(t);
}
int Weekday(const datetime time) { MqlDateTime t; TimeToStruct(time,t); return t.day_of_week; }
int LastSunday(const int y,const int m) { return 31-Weekday(DateAt(y,m,31)); }
datetime LondonTime(const datetime utc)
{
   MqlDateTime t; TimeToStruct(utc,t);
   const bool summer=utc>=DateAt(t.year,3,LastSunday(t.year,3),1) &&
                     utc<DateAt(t.year,10,LastSunday(t.year,10),1);
   return utc+(summer?3600:0);
}
datetime UtcTime(const datetime server)
{
   MqlDateTime t; TimeToStruct(server,t);
   datetime begin=DateAt(t.year,3,LastSunday(t.year,3),1);
   datetime end=DateAt(t.year,10,LastSunday(t.year,10),1);
   if(ServerUsesUsDst)
   {
      begin=DateAt(t.year,3,8+(7-Weekday(DateAt(t.year,3,8)))%7,7);
      end=DateAt(t.year,11,1+(7-Weekday(DateAt(t.year,11,1)))%7,6);
   }
   // Compare in server wall time, with the offset in effect before each transition.
   const bool summer=server>=begin+WinterOffsetHours*3600 &&
                     server<end+(WinterOffsetHours+1)*3600;
   return server-(WinterOffsetHours+(summer?1:0))*3600;
}
int DateKey(const datetime value) { return (int)(value/86400); }

double PriceRound(const double value)
{
   const double step=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE);
   return NormalizeDouble(MathRound(value/step)*step,_Digits);
}
void Log(const datetime time,const string action,const string detail)
{
   if(audit!=INVALID_HANDLE)
      FileWrite(audit,TimeToString(time,TIME_DATE|TIME_SECONDS),
                TimeToString(LondonTime(UtcTime(time)),TIME_DATE|TIME_SECONDS),action,detail);
}
bool ReadCalendar()
{
   const int file=FileOpen(NewsFile,FILE_READ|FILE_CSV|FILE_ANSI,',');
   if(file==INVALID_HANDLE) return false;
   const string start=FileReadString(file);
   const string finish=FileReadString(file);
   news_from=StringToTime(start);
   news_until=StringToTime(finish);
   ArrayResize(events,0);
   bool ok=news_from>0 && news_until>news_from;
   while(ok && !FileIsEnding(file))
   {
      const string value=FileReadString(file);
      if(value=="") continue;
      const datetime event=StringToTime(value);
      if(event<news_from || event>news_until) { ok=false; break; }
      const int index=ArraySize(events);
      ArrayResize(events,index+1);
      events[index]=event;
   }
   FileClose(file);
   ArraySort(events);
   return ok;
}
// -1 is uncovered; zero is clear; one is inside the execution embargo.
int CalendarState(const datetime utc,const int padding=900)
{
   if(tester && ResearchWithoutCalendar) return 0;
   if(!news_ok || utc-padding<news_from || utc+padding>news_until) return -1;
   int first=0, last=ArraySize(events);
   while(first<last)
   {
      const int middle=(first+last)/2;
      if(events[middle]<utc-padding) first=middle+1;
      else last=middle;
   }
   if(first<ArraySize(events) && events[first]<=utc+padding) return 1;
   return 0;
}

void RefreshHistory(const datetime now)
{
   history_ok=HistorySelect(PhaseStartedServer,now);
   if(!history_ok) return;
   daily_closed=0; phase_closed=0; positive=0; quick_positive=0; tester_fees=0;
   filled_days=0; entered=false; last_entry=0;
   int last_day=-1;
   ulong current_position=0;
   datetime opened=0;
   double net=0;
   const int today=DateKey(now);
   const int london_today=DateKey(LondonTime(UtcTime(now)));
   double adjustment=0;
   for(int i=0;i<HistoryDealsTotal();i++)
   {
      const ulong d=HistoryDealGetTicket(i);
      const ENUM_DEAL_TYPE kind=(ENUM_DEAL_TYPE)HistoryDealGetInteger(d,DEAL_TYPE);
      const datetime at=(datetime)HistoryDealGetInteger(d,DEAL_TIME);
      const ENUM_DEAL_ENTRY entry=(ENUM_DEAL_ENTRY)HistoryDealGetInteger(d,DEAL_ENTRY);
      const bool market_deal=kind==DEAL_TYPE_BUY || kind==DEAL_TYPE_SELL;
      const double test_fee=tester && market_deal && entry==DEAL_ENTRY_IN
         ? TesterChargePerLot*HistoryDealGetDouble(d,DEAL_VOLUME) : 0;
      const double result=HistoryDealGetDouble(d,DEAL_PROFIT)+HistoryDealGetDouble(d,DEAL_COMMISSION)+
                          HistoryDealGetDouble(d,DEAL_SWAP)+HistoryDealGetDouble(d,DEAL_FEE)-test_fee;
      tester_fees+=test_fee;
      if(kind==DEAL_TYPE_BUY || kind==DEAL_TYPE_SELL || kind==DEAL_TYPE_COMMISSION ||
         kind==DEAL_TYPE_COMMISSION_DAILY || kind==DEAL_TYPE_COMMISSION_MONTHLY)
      {
         if(DateKey(at)==today) daily_closed+=result;
         phase_closed+=result;
      }
      if(HistoryDealGetInteger(d,DEAL_MAGIC)!=Magic || HistoryDealGetString(d,DEAL_SYMBOL)!=_Symbol)
         continue;
      const ulong ident=(ulong)HistoryDealGetInteger(d,DEAL_POSITION_ID);
      if(entry==DEAL_ENTRY_IN)
      {
         if(current_position!=ident) { opened=at; net=0; current_position=ident; }
         const int key=DateKey(at);
         if(key!=last_day) { filled_days++; last_day=key; }
         last_entry=at;
         if(DateKey(LondonTime(UtcTime(at)))==london_today) entered=true;
         net+=result;
      }
      else if(current_position==ident && (entry==DEAL_ENTRY_OUT || entry==DEAL_ENTRY_OUT_BY))
      {
         net+=result;
         if(net>0)
         {
            positive+=net;
            if(at-opened<=30) quick_positive+=net;
            if(Mode==Funded && CalendarState(UtcTime(at),300)==1) adjustment+=0.60*net;
            else if(Mode==Funded && CalendarState(UtcTime(opened),300)==1) adjustment+=0.60*net;
         }
         net=0;
      }
   }
   if(Mode==Funded) phase_closed-=adjustment;
   history_dirty=false;
}

void Lock(const datetime now,const string reason)
{
   if(!stopped) Log(now,"lock",reason);
   stopped=true;
   if(!tester) GlobalVariableSet(lock_key,1);
}
void CloseOwned(const ulong ticket,const datetime now,const string reason)
{
   if(!tester && last_close_ticket==ticket && now-last_close_attempt<5) return;
   last_close_ticket=ticket;
   last_close_attempt=now;
   if(!trade.PositionClose(ticket) || trade.ResultRetcode()!=TRADE_RETCODE_DONE)
      Log(now,"close_retry",reason+" "+trade.ResultRetcodeDescription());
   else Log(now,"exit_request",reason);
}
void MoveMark(const double value)
{
   minimum_move=MathMin(minimum_move,value);
   maximum_move=MathMax(maximum_move,value);
   trade_peak=MathMax(trade_peak,value);
   trade_drawdown=MathMax(trade_drawdown,trade_peak-value);
}
void EmitClosed(const double exit_price,const datetime now,const double gross,const long reason)
{
   MoveMark((exit_price-entry_price)*entry_direction);
   if(audit!=INVALID_HANDLE)
      FileWrite(audit,TimeToString(now,TIME_DATE|TIME_SECONDS),
                TimeToString(LondonTime(UtcTime(now)),TIME_DATE|TIME_SECONDS),"closed",
                TimeToString(entry_time,TIME_DATE|TIME_SECONDS),entry_direction,
                DoubleToString(entry_price,_Digits),DoubleToString(exit_price,_Digits),
                DoubleToString(stop_requested,_Digits),DoubleToString(entry_volume,8),
                DoubleToString(minimum_move/Pip,4),DoubleToString(maximum_move/Pip,4),
                DoubleToString(trade_drawdown/Pip,4),DoubleToString(gross,2),reason);
   tracked_id=0;
}
void OnTradeTransaction(const MqlTradeTransaction &tx,const MqlTradeRequest &request,
                        const MqlTradeResult &result)
{
   history_dirty=true;
   if(tx.type!=TRADE_TRANSACTION_DEAL_ADD || !HistoryDealSelect(tx.deal)) return;
   if(HistoryDealGetInteger(tx.deal,DEAL_MAGIC)!=Magic || HistoryDealGetString(tx.deal,DEAL_SYMBOL)!=_Symbol)
      return;
   const long side=HistoryDealGetInteger(tx.deal,DEAL_ENTRY);
   const ulong id=(ulong)HistoryDealGetInteger(tx.deal,DEAL_POSITION_ID);
   const datetime at=(datetime)HistoryDealGetInteger(tx.deal,DEAL_TIME);
   const double price=HistoryDealGetDouble(tx.deal,DEAL_PRICE);
   if(side==DEAL_ENTRY_IN)
   {
      request_pending=false;
      if(tracked_id!=id)
      {
         tracked_id=id; entry_price=price; entry_time=at;
         entry_direction=(HistoryDealGetInteger(tx.deal,DEAL_TYPE)==DEAL_TYPE_BUY?1:-1);
         entry_volume=0; minimum_move=0; maximum_move=0; trade_peak=0; trade_drawdown=0;
      }
      const double filled=HistoryDealGetDouble(tx.deal,DEAL_VOLUME);
      entry_price=(entry_price*entry_volume+price*filled)/(entry_volume+filled);
      entry_volume+=filled;
   }
   else if(id==tracked_id && (side==DEAL_ENTRY_OUT || side==DEAL_ENTRY_OUT_BY))
      EmitClosed(price,at,HistoryDealGetDouble(tx.deal,DEAL_PROFIT),
                 HistoryDealGetInteger(tx.deal,DEAL_REASON));
}
bool OwnPosition(ulong &ticket)
{
   for(int i=0;i<PositionsTotal();i++)
   {
      const ulong item=PositionGetTicket(i);
      if(PositionGetString(POSITION_SYMBOL)==_Symbol && PositionGetInteger(POSITION_MAGIC)==Magic)
      { ticket=item; return true; }
   }
   return false;
}
void CancelOwnedOrders(const datetime now)
{
   for(int i=OrdersTotal()-1;i>=0;i--)
   {
      const ulong item=OrderGetTicket(i);
      if(item>0 && OrderGetInteger(ORDER_MAGIC)==Magic && OrderGetString(ORDER_SYMBOL)==_Symbol)
         if(!trade.OrderDelete(item) || trade.ResultRetcode()!=TRADE_RETCODE_DONE)
            Log(now,"cancel_retry",trade.ResultRetcodeDescription());
   }
}
bool ManagePosition(const MqlTick &tick,const datetime now,const int calendar,
                    const int hour,const int daily_lock)
{
   ulong ticket=0;
   if(!OwnPosition(ticket)) return false;
   const double open=PositionGetDouble(POSITION_PRICE_OPEN);
   const double stop=PositionGetDouble(POSITION_SL);
   const double take=PositionGetDouble(POSITION_TP);
   const bool buy=PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY;
   const double volume=PositionGetDouble(POSITION_VOLUME);
   const double mark=(buy?tick.bid:tick.ask);
   if(tracked_id!=0) MoveMark((mark-open)*(buy?1:-1));
   if(OrdersTotal()>0) CancelOwnedOrders(now);
   if(daily_lock || stopped || hour>=12 || hour<8 || calendar!=0 || stop<=0)
   {
      if(stop<=0) Lock(now,"missing_stop");
      CloseOwned(ticket,now,stop<=0?"missing_stop":calendar!=0?"calendar":stopped||daily_lock?"risk":"time");
      return true;
   }
   if(!tester && submitted_budget>0)
   {
      double stop_profit=0;
      const ENUM_ORDER_TYPE side=buy?ORDER_TYPE_BUY:ORDER_TYPE_SELL;
      if(!OrderCalcProfit(side,_Symbol,volume,open,stop,stop_profit) ||
         -stop_profit+volume*(CommissionPerLot+5.0)>submitted_budget+0.01)
      {
         Lock(now,"fill_exceeded_risk");
         CloseOwned(ticket,now,"fill_exceeded_risk");
         return true;
      }
   }
   const double goal=PriceRound(open+2.0*(open-stop));
   if((buy && mark>=goal) || (!buy && mark<=goal))
      CloseOwned(ticket,now,"actual_fill_target");
   else if(MathAbs(take-goal)>SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE)/2)
   {
      if(!trade.PositionModify(ticket,stop,goal) || trade.ResultRetcode()!=TRADE_RETCODE_DONE)
      {
         Log(now,"target_modify_failed",trade.ResultRetcodeDescription());
         CloseOwned(ticket,now,"target_modify_failed");
      }
   }
   return true;
}

void TryEntry(const MqlTick &tick,const datetime now,const datetime london)
{
   MqlDateTime clock; TimeToStruct(london,clock);
   const int minute=clock.hour*60+clock.min;
   if(clock.day_of_week==0 || clock.day_of_week==6 || minute<525 || minute>630 ||
      minute%15!=0 || clock.sec>=30)
      return;
   const datetime boundary=now-clock.sec;
   if(attempted==boundary) return;
   MqlRates candle[];
   if(signal_bar!=boundary)
   {
      const datetime range_open=boundary-(minute-480)*60;
      if(CopyRates(_Symbol,PERIOD_M15,range_open+900,2,candle)!=2 ||
         candle[0].time!=range_open || candle[1].time!=range_open+900) return;
      const double high=MathMax(candle[0].high,candle[1].high);
      const double low=MathMin(candle[0].low,candle[1].low);
      if(CopyRates(_Symbol,PERIOD_M15,boundary-900,2,candle)!=2 ||
         candle[0].time!=boundary-1800 || candle[1].time!=boundary-900) return;
      signal_bar=boundary;
      if((high-low)/Pip<8-1e-7 || (high-low)/Pip>30+1e-7)
      { attempted=boundary; Log(now,"skip","opening_range"); return; }
      const bool buy=candle[0].close<=high && candle[1].close>=high+0.5*Pip-1e-10;
      const bool sell=candle[0].close>=low && candle[1].close<=low-0.5*Pip+1e-10;
      if(!buy && !sell) { attempted=boundary; return; }
      signal_buy=buy;
      signal_close=candle[1].close;
      signal_stop=PriceRound(buy?candle[1].low-Pip:candle[1].high+Pip);
   }
   const bool buy=signal_buy;
   const double price=buy?tick.ask:tick.bid;
   const double spread=(tick.ask-tick.bid)/Pip;
   if(spread*SpreadMultiplier>1.2+1e-7 || MathAbs(price-signal_close)>1.5*Pip+1e-10) return;
   attempted=boundary;
   const double stop=signal_stop;
   const double distance=MathAbs(price-stop);
   const double broker=SymbolInfoInteger(_Symbol,SYMBOL_TRADE_STOPS_LEVEL)*_Point;
   if(distance/Pip<6-1e-7 || distance/Pip>25+1e-7 ||
      (buy?tick.bid-stop:stop-tick.ask)<=broker)
   { Log(now,"skip","stop_distance"); return; }
   const ENUM_ORDER_TYPE type=buy?ORDER_TYPE_BUY:ORDER_TYPE_SELL;
   double loss=0;
   if(!OrderCalcProfit(type,_Symbol,1,price,stop,loss) || loss>=0) return;
   const double cost_per_lot=-loss+CommissionPerLot+(0.5+2*ExtraSlippagePips)*10.0;
   const double step=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP);
   double budget=Allocation*0.0025;
   if(Mode!=Study)
   {
      const double floor=VerifiedLossFloor>0?VerifiedLossFloor:Allocation*0.92;
      budget=MathMin(budget,AccountInfoDouble(ACCOUNT_EQUITY)-tester_fees-MathMax(floor,Allocation*0.95)-0.01);
      budget=MathMin(budget,Allocation*0.0075+MathMin(0,daily_closed)-0.01);
      if(Mode==Funded) budget=MathMin(budget,Allocation*FirmRiskPercent/100.0);
   }
   const double volume=NormalizeDouble(MathFloor(MathMin(budget/cost_per_lot,
                                       SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX))/step+1e-9)*step,8);
   if(volume<SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN))
   { Log(now,"skip","minimum_volume"); return; }
   stop_requested=stop;
   submitted_budget=budget;
   const double take=PriceRound(price+2.0*(price-stop));
   trade.SetDeviationInPoints((ulong)MathRound(0.5*Pip/_Point));
   request_pending=true;
   trade.PositionOpen(_Symbol,type,volume,price,stop,take,"London ORB");
   const uint code=trade.ResultRetcode();
   if(code!=TRADE_RETCODE_PLACED && code!=TRADE_RETCODE_TIMEOUT && code!=TRADE_RETCODE_CONNECTION &&
      code!=TRADE_RETCODE_DONE && code!=TRADE_RETCODE_DONE_PARTIAL) request_pending=false;
   if(code==TRADE_RETCODE_TIMEOUT || code==TRADE_RETCODE_CONNECTION)
      Lock(now,"ambiguous_entry");
   Log(now,"order",StringFormat("%s %.8f %u %.2f",buy?"buy":"sell",volume,code,spread));
}
void Run(const bool fresh)
{
   MqlTick tick;
   if(!SymbolInfoTick(_Symbol,tick) || tick.bid<=0 || tick.ask<tick.bid) return;
   const datetime now=fresh?tick.time:TimeTradeServer();
   if(now<=0) return;
   const datetime utc=UtcTime(now), local=LondonTime(utc);
   const int new_server=DateKey(now), new_london=DateKey(local);
   if(new_server!=server_day || new_london!=london_day)
   { server_day=new_server; london_day=new_london; history_dirty=true; }
   if(history_dirty) RefreshHistory(now);
   if(!tester && now/60!=last_minute)
   { last_minute=now/60; news_ok=ReadCalendar(); }
   if(!tester && now-MathMax(last_entry,PhaseStartedServer)>=25*86400 &&
      MathMax(last_entry,PhaseStartedServer)>0 && warning_day!=new_server)
   { warning_day=new_server; Log(now,"warning","inactivity"); }
   const double balance=AccountInfoDouble(ACCOUNT_BALANCE)-tester_fees;
   const double equity=AccountInfoDouble(ACCOUNT_EQUITY)-tester_fees;
   const double floor=VerifiedLossFloor>0?VerifiedLossFloor:Allocation*0.92;
   if(Mode!=Study && daily_closed+equity-balance<=-Allocation*0.0075 && daily_locked_on!=new_server)
   {
      daily_locked_on=new_server;
      Log(now,"day_lock","daily_loss");
      if(!tester) GlobalVariableSet(lock_key+".day",daily_locked_on);
   }
   const bool daily=daily_locked_on==new_server;
   if(Mode!=Study && MathMin(balance,equity)<=MathMax(floor,Allocation*0.95))
      Lock(now,"account_floor");
   const int calendar=CalendarState(utc);
   MqlDateTime t; TimeToStruct(local,t);
   if(stopped || daily || calendar!=0 || t.hour>=12) CancelOwnedOrders(now);
   if(ManagePosition(tick,now,calendar,t.hour,daily)) return;
   const double target=Mode==Phase1?0.08:Mode==Phase2?0.04:0;
   if(target>0 && history_ok && phase_closed>=Allocation*target && filled_days>=MinimumDays &&
      (positive<=0 || quick_positive/positive<0.30)) Lock(now,"phase_ready");
   if(!fresh || stopped || daily || !history_ok || entered ||
      request_pending || PositionsTotal()>0 || OrdersTotal()>0 || calendar!=0)
      return;
   TryEntry(tick,now,local);
}
int OnInit()
{
   tester=(bool)MQLInfoInteger(MQL_TESTER);
   if(SymbolInfoString(_Symbol,SYMBOL_CURRENCY_BASE)!="EUR" ||
      SymbolInfoString(_Symbol,SYMBOL_CURRENCY_PROFIT)!="USD" ||
      AccountInfoString(ACCOUNT_CURRENCY)!="USD" || Allocation<=0 || Allocation>=50000 ||
      CommissionPerLot<0 || TesterChargePerLot<0 || SpreadMultiplier<1 || ExtraSlippagePips<0 ||
      MinimumDays<1 || FirmRiskPercent<=0 || FirmRiskPercent>3 ||
      (!tester && (Mode==Study || ResearchWithoutCalendar || TesterChargePerLot!=0 ||
                   ExtraSlippagePips!=0 || SpreadMultiplier!=1)))
      return INIT_PARAMETERS_INCORRECT;
   if(!tester)
   {
      const long login=AccountInfoInteger(ACCOUNT_LOGIN);
      if(!EnableAccountOrders || ApprovedLogin!=login || VerifiedLossFloor<=0 ||
         PhaseStartedServer<=0 || PhaseStartedServer>TimeTradeServer()) return INIT_PARAMETERS_INCORRECT;
      const string instance=StringFormat("StellarORB.%I64d.%I64d",login,Magic);
      lock_key=StringFormat("%s.%d.%I64d",instance,(int)Mode,(long)PhaseStartedServer);
      guard=FileOpen(instance+".lock",FILE_WRITE|FILE_BIN|FILE_COMMON);
      if(guard==INVALID_HANDLE) return INIT_FAILED;
      stopped=GlobalVariableCheck(lock_key) && GlobalVariableGet(lock_key)>0;
      if(GlobalVariableCheck(lock_key+".day")) daily_locked_on=(int)GlobalVariableGet(lock_key+".day");
   }
   trade.SetExpertMagicNumber(Magic);
   trade.SetTypeFillingBySymbol(_Symbol);
   news_ok=ReadCalendar();
   audit=FileOpen(AuditFile,FILE_READ|FILE_WRITE|FILE_CSV|FILE_ANSI|FILE_COMMON,',');
   if(audit==INVALID_HANDLE) return INIT_FAILED;
   FileSeek(audit,0,SEEK_END);
   if(!tester) EventSetTimer(1);
   return INIT_SUCCEEDED;
}
void OnTick() { Run(true); }
void OnTimer() { Run(false); }
void OnDeinit(const int reason)
{
   EventKillTimer();
   if(audit!=INVALID_HANDLE) FileClose(audit);
   if(guard!=INVALID_HANDLE) FileClose(guard);
}
