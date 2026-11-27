#property strict
#property version "1.01"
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
input string AuditFile="stellar-recovery-audit.csv";
input bool TestRestarts=false;
input double TestMinimumLot=0;

const double Pip=0.0001;
CTrade trade;
bool tester, history_dirty=true, history_ok=false, entered=false, stopped=false;
bool news_ok=false, request_pending=false;
int audit=INVALID_HANDLE, checkpoint=INVALID_HANDLE, server_day=-1, london_day=-1;
int filled_days=0;
double daily_closed=0, phase_closed=0, positive=0, quick_positive=0;
double tester_fees=0, submitted_budget=0;
datetime news_from, news_until, events[];
datetime signal_bar=0, attempted=0;
bool signal_buy=false;
double signal_close=0, signal_stop=0;
int daily_locked_on=-1;
string lock_key;
ulong tracked_id=0;
double minimum_move=0, maximum_move=0, trade_peak=0, trade_drawdown=0, stop_requested=0;
double entry_price=0, entry_volume=0;
datetime entry_time=0;
int entry_direction=0;

// One write-ahead entry record per symbol, magic and tester run.
struct EntryIntent
{
   datetime boundary;
   double budget;
   double stop;
   double lots;
   int direction;
   ulong order;
   double low;
   double high;
   double peak;
   double drawdown;
   bool resumed;
};
EntryIntent intent={};
string state_file;
bool recovery_blocked=false, recovery_due=true;
bool checked_open=false, checked_closed=false, open_ok=false, closed_ok=false;
int submissions=0, minimum_skips=0, duplicates=0, last_submission_day=-1;
datetime closed_entry=0;
ulong checked_position=0, audited_position=0;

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
   filled_days=0; entered=false;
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
   GlobalVariableSet(lock_key,1);
}
void CloseOwned(const ulong ticket,const datetime now,const string reason)
{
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
void BlockRecovery(const datetime now,const string reason)
{
   if(recovery_blocked) return;
   recovery_blocked=true;
   const int marker=FileOpen(state_file+".blocked",FILE_WRITE|FILE_BIN);
   if(marker!=INVALID_HANDLE) { FileWriteInteger(marker,1); FileFlush(marker); FileClose(marker); }
   Log(now,"recovery_blocked",reason);
   Print("RECOVERY blocked reason=",reason);
}

bool SaveIntent()
{
   if(checkpoint==INVALID_HANDLE) return false;
   // Replace any torn trailing record. Keep the last full record available during the write.
   const long size=sizeof(EntryIntent);
   const long end=(long)FileSize(checkpoint)/size*size;
   ResetLastError();
   if(!FileSeek(checkpoint,end,SEEK_SET) || FileWriteStruct(checkpoint,intent)!=size)
   {
      PrintFormat("RECOVERY checkpoint write_error=%d",GetLastError());
      return false;
   }
   FileFlush(checkpoint);
   const int flush_error=GetLastError();
   if(flush_error!=0) PrintFormat("RECOVERY checkpoint flush_error=%d",flush_error);
   return flush_error==0;
}

bool LoadIntent()
{
   ZeroMemory(intent);
   if(checkpoint==INVALID_HANDLE) return false;
   const long length=(long)FileSize(checkpoint);
   if(length==0) return true;
   const long size=sizeof(EntryIntent);
   const long end=length/size*size;
   if(end==0 || !FileSeek(checkpoint,end-size,SEEK_SET) || FileReadStruct(checkpoint,intent)!=size) return false;
   if(intent.boundary==0) return intent.budget==0 && intent.stop==0 && intent.lots==0 && intent.order==0 && intent.direction==0;
   return intent.boundary>0 && MathIsValidNumber(intent.budget) && intent.budget>0 &&
          intent.budget<=Allocation*0.0025+1e-8 && MathIsValidNumber(intent.stop) && intent.stop>0 &&
          MathIsValidNumber(intent.lots) && intent.lots>0 && (intent.direction==1 || intent.direction==-1) &&
          MathIsValidNumber(intent.low) && MathIsValidNumber(intent.high) && MathIsValidNumber(intent.peak) &&
          MathIsValidNumber(intent.drawdown) && intent.low<=0 && intent.high>=0 && intent.peak>=0 && intent.drawdown>=0;
}

void ClearIntent(const datetime now)
{
   const EntryIntent prior=intent;
   ZeroMemory(intent);
   if(!SaveIntent())
   { intent=prior; BlockRecovery(now,"state_clear_failed"); return; }
   tracked_id=0;
   submitted_budget=0;
}

string EntryComment() { return StringFormat("ORB-%I64d",(long)intent.boundary); }

void EmitClosed(const double exit_price,const datetime now,const double gross,const long reason)
{
   MoveMark((exit_price-entry_price)*entry_direction);
   closed_entry=entry_time;
   audited_position=tracked_id;
   if(audit!=INVALID_HANDLE)
   {
      FileWrite(audit,TimeToString(now,TIME_DATE|TIME_SECONDS),
                TimeToString(LondonTime(UtcTime(now)),TIME_DATE|TIME_SECONDS),"closed",
                TimeToString(entry_time,TIME_DATE|TIME_SECONDS),entry_direction,
                DoubleToString(entry_price,_Digits),DoubleToString(exit_price,_Digits),
                DoubleToString(stop_requested,_Digits),DoubleToString(entry_volume,8),
                DoubleToString(minimum_move/Pip,4),DoubleToString(maximum_move/Pip,4),
                DoubleToString(trade_drawdown/Pip,4),DoubleToString(gross,2),reason,
                tracked_id,DoubleToString(submitted_budget,8),intent.resumed);
      FileFlush(audit);
   }
   PrintFormat("RECOVERY closed position=%I64u budget=%.8f resumed=%d",tracked_id,submitted_budget,intent.resumed);
}
void OnTradeTransaction(const MqlTradeTransaction &tx,const MqlTradeRequest &request,
                        const MqlTradeResult &result)
{
   history_dirty=true;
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
// RefreshHistory has selected the ledger. Reconcile the persisted request to its broker fills.
void RecoverTrade(const datetime now,const bool reloading)
{
   ulong ticket=0;
   const bool owned=OwnPosition(ticket);
   const ulong open_id=owned?(ulong)PositionGetInteger(POSITION_IDENTIFIER):0;
   const double open_volume=owned?PositionGetDouble(POSITION_VOLUME):0;
   const double open_price=owned?PositionGetDouble(POSITION_PRICE_OPEN):0;
   const double open_stop=owned?PositionGetDouble(POSITION_SL):0;
   const int open_direction=owned?(PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY?1:-1):0;
   if(intent.boundary==0)
   {
      if(owned) BlockRecovery(now,"owned_position_without_original_budget");
      return;
   }

   ulong id=0;
   double volume_in=0, value_in=0, volume_out=0, value_out=0, gross=0;
   datetime opened=0, closed=0;
   long reason=0;
   for(int i=0;i<HistoryDealsTotal();i++)
   {
      const ulong deal=HistoryDealGetTicket(i);
      if(HistoryDealGetInteger(deal,DEAL_ENTRY)!=DEAL_ENTRY_IN || HistoryDealGetInteger(deal,DEAL_MAGIC)!=Magic ||
         HistoryDealGetString(deal,DEAL_SYMBOL)!=_Symbol) continue;
      const datetime at=(datetime)HistoryDealGetInteger(deal,DEAL_TIME);
      if(at<intent.boundary) continue;
      const ulong order=(ulong)HistoryDealGetInteger(deal,DEAL_ORDER);
      if(intent.order!=0 ? order!=intent.order : HistoryOrderGetString(order,ORDER_COMMENT)!=EntryComment()) continue;
      const ulong candidate=(ulong)HistoryDealGetInteger(deal,DEAL_POSITION_ID);
      const long side=HistoryDealGetInteger(deal,DEAL_TYPE);
      if(candidate==0 || (id!=0 && candidate!=id) || side!=(intent.direction==1?DEAL_TYPE_BUY:DEAL_TYPE_SELL))
      { BlockRecovery(now,"unexpected_entry_deal"); return; }
      id=candidate;
      if(opened==0 || at<opened) opened=at;
      const double volume=HistoryDealGetDouble(deal,DEAL_VOLUME);
      volume_in+=volume;
      value_in+=volume*HistoryDealGetDouble(deal,DEAL_PRICE);
   }
   if(id==0)
   {
      if(reloading || owned) Print("RECOVERY waiting reason=entry_deal_unconfirmed");
      return; // An unresolved order request keeps the entry gate closed.
   }
   for(int i=0;i<HistoryDealsTotal();i++)
   {
      const ulong deal=HistoryDealGetTicket(i);
      if((ulong)HistoryDealGetInteger(deal,DEAL_POSITION_ID)!=id || HistoryDealGetString(deal,DEAL_SYMBOL)!=_Symbol) continue;
      const long entry=HistoryDealGetInteger(deal,DEAL_ENTRY);
      if(entry!=DEAL_ENTRY_OUT && entry!=DEAL_ENTRY_OUT_BY) continue;
      const double volume=HistoryDealGetDouble(deal,DEAL_VOLUME);
      volume_out+=volume;
      value_out+=volume*HistoryDealGetDouble(deal,DEAL_PRICE);
      gross+=HistoryDealGetDouble(deal,DEAL_PROFIT);
      const datetime at=(datetime)HistoryDealGetInteger(deal,DEAL_TIME);
      if(at>=closed) { closed=at; reason=HistoryDealGetInteger(deal,DEAL_REASON); }
   }
   const double volume_left=volume_in-volume_out;
   const double fill=volume_in>0?value_in/volume_in:0;
   if(volume_in<=0 || volume_in>intent.lots+1e-8 || volume_left<-1e-8 || fill<=0 ||
      (owned && (open_id!=id || MathAbs(volume_left-open_volume)>1e-8 || open_direction!=intent.direction ||
                 MathAbs(open_price-fill)>_Point || MathAbs(open_stop-intent.stop)>_Point/2)))
   { BlockRecovery(now,"position_does_not_match_intent_and_fills"); return; }
   if(!owned && (MathAbs(volume_left)>1e-8 || volume_out<=0 || OrdersTotal()>0)) return;

   entered=entered || DateKey(LondonTime(UtcTime(opened)))==DateKey(LondonTime(UtcTime(now)));
   tracked_id=id;
   entry_time=opened;
   entry_price=fill;
   entry_volume=volume_in;
   entry_direction=intent.direction;
   stop_requested=intent.stop;
   submitted_budget=intent.budget;
   minimum_move=intent.low;
   maximum_move=intent.high;
   trade_peak=intent.peak;
   trade_drawdown=intent.drawdown;
   request_pending=false;
   if(reloading)
   {
      intent.resumed=true;
      if(!SaveIntent()) BlockRecovery(now,"resume_checkpoint_failed");
      recovery_due=false;
      PrintFormat("RECOVERY restored position=%I64u budget=%.8f fill=%.5f stop=%.5f volume=%.8f opened=%s owned=%d",
                  id,submitted_budget,entry_price,stop_requested,entry_volume,TimeToString(entry_time,TIME_DATE|TIME_SECONDS),owned);
   }
   if(!owned)
   {
      if(audited_position!=id) EmitClosed(value_out/volume_out,closed,gross,reason);
      ClearIntent(now);
   }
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
   if(tracked_id!=0)
   {
      MoveMark((mark-entry_price)*entry_direction);
      if(!recovery_blocked && (minimum_move!=intent.low || maximum_move!=intent.high ||
         trade_peak!=intent.peak || trade_drawdown!=intent.drawdown))
      {
         intent.low=minimum_move; intent.high=maximum_move;
         intent.peak=trade_peak; intent.drawdown=trade_drawdown;
         if(!SaveIntent()) BlockRecovery(now,"excursion_checkpoint_failed");
      }
   }
   if(OrdersTotal()>0) CancelOwnedOrders(now);
   if(daily_lock || stopped || hour>=12 || hour<8 || calendar!=0 || stop<=0)
   {
      if(stop<=0) Lock(now,"missing_stop");
      CloseOwned(ticket,now,stop<=0?"missing_stop":calendar!=0?"calendar":stopped||daily_lock?"risk":"time");
      return true;
   }
   if(submitted_budget>0)
   {
      double stop_profit=0;
      const ENUM_ORDER_TYPE side=buy?ORDER_TYPE_BUY:ORDER_TYPE_SELL;
      if(!OrderCalcProfit(side,_Symbol,volume,open,stop,stop_profit) ||
         -stop_profit+volume*(CommissionPerLot+(0.5+2*ExtraSlippagePips)*10.0)>submitted_budget+0.01)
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
   const double minimum=MathMax(SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN),TestMinimumLot);
   if(volume<minimum)
   {
      minimum_skips++;
      Log(now,"skip","minimum_volume");
      if(TestMinimumLot>0)
         PrintFormat("VERIFY minimum_skip budget=%.8f minimum_risk=%.8f minimum=%.8f",budget,minimum*cost_per_lot,minimum);
      return;
   }
   ZeroMemory(intent);
   intent.boundary=boundary; intent.budget=budget; intent.stop=stop;
   intent.lots=volume; intent.direction=buy?1:-1;
   if(!SaveIntent()) { BlockRecovery(now,"intent_write_failed"); return; }
   const double take=PriceRound(price+2.0*(price-stop));
   trade.SetDeviationInPoints((ulong)MathRound(0.5*Pip/_Point));
   request_pending=true;
   const int day=DateKey(london);
   if(day==last_submission_day) duplicates++;
   last_submission_day=day;
   submissions++;
   trade.PositionOpen(_Symbol,type,volume,price,stop,take,EntryComment());
   const uint code=trade.ResultRetcode();
   if(trade.ResultOrder()!=0)
   {
      intent.order=trade.ResultOrder();
      if(!SaveIntent()) BlockRecovery(now,"order_ticket_checkpoint_failed");
   }
   if(intent.order==0 && trade.ResultDeal()==0 && (code==TRADE_RETCODE_REJECT || code==TRADE_RETCODE_REQUOTE ||
      code==TRADE_RETCODE_PRICE_CHANGED || code==TRADE_RETCODE_INVALID_STOPS || code==TRADE_RETCODE_INVALID_VOLUME ||
      code==TRADE_RETCODE_MARKET_CLOSED || code==TRADE_RETCODE_NO_MONEY || code==TRADE_RETCODE_PRICE_OFF))
   { request_pending=false; ClearIntent(now); }
   if(code==TRADE_RETCODE_TIMEOUT || code==TRADE_RETCODE_CONNECTION)
      Lock(now,"ambiguous_entry");
   history_dirty=true;
   PrintFormat("VERIFY submit number=%d london_day=%d budget=%.8f order=%I64u result=%u",submissions,day,budget,intent.order,code);
   Log(now,"order",StringFormat("%s %.8f %u %.2f",buy?"buy":"sell",volume,code,spread));
}
bool EntryStateClear()
{
   return history_ok && !entered && !recovery_blocked && intent.boundary==0 &&
          !request_pending && PositionsTotal()==0 && OrdersTotal()==0;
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
   if(history_dirty)
   {
      RefreshHistory(now);
      if(history_ok) RecoverTrade(now,recovery_due);
   }
   const double balance=AccountInfoDouble(ACCOUNT_BALANCE)-tester_fees;
   const double equity=AccountInfoDouble(ACCOUNT_EQUITY)-tester_fees;
   const double floor=VerifiedLossFloor>0?VerifiedLossFloor:Allocation*0.92;
   if(Mode!=Study && daily_closed+equity-balance<=-Allocation*0.0075 && daily_locked_on!=new_server)
   {
      daily_locked_on=new_server;
      Log(now,"day_lock","daily_loss");
      GlobalVariableSet(lock_key+".day",daily_locked_on);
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
   if(!fresh || stopped || daily || !EntryStateClear() || calendar!=0)
      return;
   TryEntry(tick,now,local);
}
int OnInit()
{
   tester=(bool)MQLInfoInteger(MQL_TESTER);
   if(!tester || MQLInfoInteger(MQL_OPTIMIZATION) || EnableAccountOrders ||
      TestMinimumLot<0 || (TestRestarts && TestMinimumLot>0) || StringLen(AuditFile)>46 || AuditFile=="" ||
      SymbolInfoString(_Symbol,SYMBOL_CURRENCY_BASE)!="EUR" ||
      SymbolInfoString(_Symbol,SYMBOL_CURRENCY_PROFIT)!="USD" ||
      AccountInfoString(ACCOUNT_CURRENCY)!="USD" || Allocation<=0 || Allocation>=50000 ||
      CommissionPerLot<0 || TesterChargePerLot<0 || SpreadMultiplier<1 || ExtraSlippagePips<0 ||
      MinimumDays<1 || FirmRiskPercent<=0 || FirmRiskPercent>3)
      return INIT_PARAMETERS_INCORRECT;
   state_file=AuditFile+".intent";
   lock_key="Recovery."+AuditFile;
   stopped=GlobalVariableCheck(lock_key) && GlobalVariableGet(lock_key)>0;
   if(GlobalVariableCheck(lock_key+".day")) daily_locked_on=(int)GlobalVariableGet(lock_key+".day");
   trade.SetExpertMagicNumber(Magic);
   trade.SetTypeFillingBySymbol(_Symbol);
   news_ok=ReadCalendar();
   audit=FileOpen(AuditFile,FILE_READ|FILE_WRITE|FILE_CSV|FILE_ANSI|FILE_COMMON,',');
   if(audit==INVALID_HANDLE) return INIT_FAILED;
   FileSeek(audit,0,SEEK_END);
   checkpoint=FileOpen(state_file,FILE_READ|FILE_WRITE|FILE_BIN);
   recovery_blocked=FileIsExist(state_file+".blocked");
   if(!LoadIntent())
   {
      ZeroMemory(intent);
      BlockRecovery(TimeCurrent(),"missing_or_invalid_checkpoint");
   }
   recovery_due=intent.boundary>0;
   PrintFormat("RECOVERY init restored_intent=%d blocked=%d",intent.boundary>0,recovery_blocked);
   return INIT_SUCCEEDED;
}
bool RestartOnTick(const datetime now)
{
   if(!TestRestarts || (checked_open && checked_closed)) return false;
   ulong ticket=0;
   const bool owned=OwnPosition(ticket);
   const datetime local=LondonTime(UtcTime(now));
   MqlDateTime clock; TimeToStruct(local,clock);
   // The archived 10 January trade closed before the final entry window.
   const bool open_case=!checked_open && owned && tracked_id!=0 && DateKey(local)==DateKey(D'2025.01.10');
   const bool closed_case=checked_open && !checked_closed && !owned && audited_position==checked_position &&
      intent.boundary==0 && closed_entry>0 && DateKey(LondonTime(UtcTime(closed_entry)))==DateKey(local);
   if(!open_case && !closed_case) return false;

   if(open_case) { checked_open=true; checked_position=tracked_id; }
   else checked_closed=true;
   const double original_budget=submitted_budget;
   const ulong original_id=tracked_id;
   const datetime original_entry=entry_time;
   const double original_fill=entry_price, original_stop=stop_requested, original_volume=entry_volume;
   const int before=submissions;
   OnDeinit(REASON_RECOMPILE);
   audit=INVALID_HANDLE; checkpoint=INVALID_HANDLE; history_dirty=true; history_ok=false; recovery_due=true;
   server_day=-1; london_day=-1; entered=false; request_pending=false;
   stopped=false; daily_locked_on=-1;
   attempted=0; signal_bar=0; signal_buy=false; signal_stop=0; signal_close=0;
   submitted_budget=0; tracked_id=0; entry_price=0; entry_time=0; entry_volume=0; entry_direction=0;
   stop_requested=0; minimum_move=0; maximum_move=0; trade_peak=0; trade_drawdown=0;
   ZeroMemory(intent);
   const int initialized=OnInit();
   if(initialized==INIT_SUCCEEDED) Run(true);
   const bool matches=tracked_id==original_id && entry_time==original_entry && MathAbs(entry_price-original_fill)<1e-8 &&
                      MathAbs(stop_requested-original_stop)<1e-8 && MathAbs(entry_volume-original_volume)<1e-8 &&
                      MathAbs(submitted_budget-original_budget)<1e-8 && original_budget>0 && intent.resumed;
   const bool blocked=!EntryStateClear();
   const bool flat=tracked_id==0 && !OwnPosition(ticket) && intent.boundary==0 && !request_pending && OrdersTotal()==0;
   const bool before_cutoff=clock.hour*60+clock.min<630 || (clock.hour*60+clock.min==630 && clock.sec<30);
   const bool pass=initialized==INIT_SUCCEEDED && history_ok && entered && blocked && !recovery_blocked &&
                   before==submissions && (open_case?matches && OwnPosition(ticket):flat && before_cutoff);
   if(open_case) open_ok=pass; else closed_ok=pass;
   PrintFormat("VERIFY restart case=%s pass=%d entered=%d blocked=%d before=%d after=%d budget_before=%.8f budget_after=%.8f tracked=%I64u london=%s in_entry_window=%d",
               open_case?"open":"closed",pass,entered,blocked,before,submissions,original_budget,submitted_budget,tracked_id,
               TimeToString(local,TIME_DATE|TIME_SECONDS),before_cutoff);
   if(initialized!=INIT_SUCCEEDED) TesterStop();
   return true;
}

void OnTick()
{
   const datetime now=TimeCurrent();
   if(now>=D'2025.01.01' && now<D'2025.04.01' && !RestartOnTick(now)) Run(true);
}

double OnTester()
{
   const bool pass=TestRestarts?checked_open && checked_closed && open_ok && closed_ok && duplicates==0 && !recovery_blocked:
                  TestMinimumLot>0?minimum_skips>0 && submissions==0 && !recovery_blocked:false;
   PrintFormat("VERIFY summary pass=%d submissions=%d duplicates=%d minimum_skips=%d open=%d closed=%d blocked=%d",
               pass,submissions,duplicates,minimum_skips,open_ok,closed_ok,recovery_blocked);
   return pass?1:0;
}
void OnDeinit(const int reason)
{
   if(audit!=INVALID_HANDLE) FileClose(audit);
   if(checkpoint!=INVALID_HANDLE) FileClose(checkpoint);
}
