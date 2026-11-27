//+------------------------------------------------------------------+
//| TRILLZZ_FWD_FRAME.mq5 - shared multi-strategy FAST bot framework  |
//| (OPUS 1, 2026-11-27). FOREX. DEMO ONLY. Own account only.         |
//| - ONE ACCOUNT_C v6 risk engine (TRILLZZ_RiskV6.mqh) for ALL       |
//|   strategy modules: one danger total, cap 6 positions.            |
//| - FundedNext-safe guards: daily 2% pause, total 6% halt, weekly   |
//|   trade cap, no entries 00:00-02:00, Friday flat, high-impact     |
//|   news skip (MT5 economic calendar), max hold per trade.          |
//| - Every decision logged with the full risk state so the Python    |
//|   replay (outputs/code/frame_replay.py) can re-derive it.         |
//| - Strategy modules plug in via CModule. NO real strategy module   |
//|   is included yet: only CMechTest (mechanics test, NOT a          |
//|   strategy, off by default) until a strategy passes its gate.     |
//+------------------------------------------------------------------+
#property copyright "TRILLZZ research"
#property version   "1.00"
#include <Trade\Trade.mqh>
#include "TRILLZZ_RiskV6.mqh"

input double InpInitialBal     = 0.0;    // 0 = balance at first attach (stored)
input bool   InpFunded         = false;  // realised losses count toward danger only when funded (v6)
input double InpPhaseTargetPct = 8.0;    // phase target % of initial (8 then 4)
input int    InpMaxTradesWeek  = 10;     // FundedNext-safe weekly cap on new entries (all modules)
input int    InpFridayFlatHour = 21;     // server hour on Friday: close all, no entries after
input int    InpNewsSkipMin    = 30;     // no entries +-N minutes around HIGH-impact events of either currency (0 = off)
input double InpCostAllow001   = 0.20;   // commission + slippage allowance per 0.01 lot, account money
input bool   InpMechTest       = false;  // mechanics-test module (NOT a strategy) - tester only

#define FR_MAGIC 61010
string DIR="TRILLZZ_OPUS\\forward\\FRAME\\";
string GV_INIT="TRILLZZ_FR_INIT", GV_START="TRILLZZ_FR_START", GV_HALT="TRILLZZ_FR_HALT";

//---------------- module interface ----------------
class CModule
  {
public:
   virtual string          Name()   { return "base"; }
   virtual string          Sym()    { return "EURUSD"; }
   virtual ENUM_TIMEFRAMES Tf()     { return PERIOD_H1; }
   // called once per new closed bar of Tf(); return true to request an entry
   virtual bool Signal(int &dir,double &stop_pips,double &tp_R,int &max_hold_h,string &why) { return false; }
  };

// Mechanics test ONLY (not a strategy): on Monday 10:00 server, buy EURUSD, 20-pip stop, 1R target, 24 h max hold.
class CMechTest : public CModule
  {
public:
   string Name() { return "MECHTEST"; }
   bool Signal(int &dir,double &stop_pips,double &tp_R,int &max_hold_h,string &why)
     {
      MqlDateTime t; TimeToStruct(iTime(Sym(),Tf(),0),t);
      if(t.day_of_week!=1 || t.hour!=10) return false;
      dir=1; stop_pips=20; tp_R=1.0; max_hold_h=24; why="mechanics_test_monday_10"; return true;
     }
  };

CModule *g_mod[]; datetime g_lastbar[];
CTrade g_trade; RV4Policy g_p;
double g_init=0, g_day_start=0; string g_day=""; bool g_paused=false, g_halted=false; datetime g_start=0;

void LogF(const string file,const string header,const string line)
  {
   string path=DIR+file; bool isnew=!FileIsExist(path);
   int h=FileOpen(path,FILE_READ|FILE_WRITE|FILE_TXT|FILE_ANSI|FILE_SHARE_READ);
   if(h==INVALID_HANDLE) return;
   FileSeek(h,0,SEEK_END); if(isnew) FileWriteString(h,header+"\r\n");
   FileWriteString(h,TimeToString(TimeCurrent(),TIME_DATE|TIME_SECONDS)+","+line+"\r\n"); FileClose(h);
  }
void Ev(const string e,const string d) { LogF("events.csv","server_time,event,detail",e+","+d); Print("FRAME ",e," ",d); }

bool IsOurs(const long magic) { return magic>=FR_MAGIC && magic<FR_MAGIC+100; }

void AddModule(CModule *m) { int n=ArraySize(g_mod); ArrayResize(g_mod,n+1); ArrayResize(g_lastbar,n+1); g_mod[n]=m; g_lastbar[n]=0; }

int OnInit()
  {
   if(AccountInfoInteger(ACCOUNT_TRADE_MODE)!=ACCOUNT_TRADE_MODE_DEMO) { Print("FRAME: not a demo account - refusing."); return INIT_FAILED; }
   if(GlobalVariableCheck(GV_INIT)) g_init=GlobalVariableGet(GV_INIT);
   else { g_init=(InpInitialBal>0?InpInitialBal:AccountInfoDouble(ACCOUNT_BALANCE)); GlobalVariableSet(GV_INIT,g_init); }
   if(GlobalVariableCheck(GV_START)) g_start=(datetime)GlobalVariableGet(GV_START); else { g_start=TimeCurrent(); GlobalVariableSet(GV_START,(double)g_start); }
   g_halted=GlobalVariableCheck(GV_HALT);
   RV6MakePolicy(g_p,g_init);
   g_trade.SetDeviationInPoints(20);
   if(InpMechTest) AddModule(new CMechTest);
   g_day=TimeToString(TimeCurrent(),TIME_DATE); g_day_start=AccountInfoDouble(ACCOUNT_EQUITY);
   Ev("INIT",StringFormat("v6 init=%.2f %s danger=%.2f per_trade=%.2f daily=%.2f total=%.2f cap=%d modules=%d funded=%d halted=%d week_cap=%d news=%d",
      g_init,AccountInfoString(ACCOUNT_CURRENCY),g_p.danger_total,g_p.per_trade_max,g_p.daily,g_p.overall,g_p.max_open_plus_pending,ArraySize(g_mod),(int)InpFunded,(int)g_halted,InpMaxTradesWeek,InpNewsSkipMin));
   EventSetTimer(10);
   return INIT_SUCCEEDED;
  }
void OnDeinit(const int r) { EventKillTimer(); for(int i=0;i<ArraySize(g_mod);i++) delete g_mod[i]; }

void CloseOurs(const string why)
  {
   for(int i=PositionsTotal()-1;i>=0;i--)
     {
      ulong tk=PositionGetTicket(i); if(tk==0 || !IsOurs(PositionGetInteger(POSITION_MAGIC))) continue;
      g_trade.PositionClose(tk);
      LogF("fills.csv","server_time,action,module,symbol,ticket,lots,price,sl,tp,note,retcode",StringFormat("CLOSE,,%s,%I64u,,,,,%s,%u",PositionGetString(POSITION_SYMBOL),tk,why,g_trade.ResultRetcode()));
     }
  }

int EntriesThisWeek()
  {
   MqlDateTime t; TimeToStruct(TimeCurrent(),t);
   datetime monday=TimeCurrent()-((t.day_of_week+6)%7)*86400-t.hour*3600-t.min*60-t.sec;
   int n=0; if(!HistorySelect(monday,TimeCurrent()+60)) return 0;
   for(int d=HistoryDealsTotal()-1;d>=0;d--)
     {
      ulong dk=HistoryDealGetTicket(d); if(dk==0) continue;
      if(IsOurs(HistoryDealGetInteger(dk,DEAL_MAGIC)) && HistoryDealGetInteger(dk,DEAL_ENTRY)==DEAL_ENTRY_IN) n++;
     }
   return n;
  }

bool NewsNear(const string sym,string &what)
  {
   if(InpNewsSkipMin<=0) return false;
   string c[2]; c[0]=SymbolInfoString(sym,SYMBOL_CURRENCY_BASE); c[1]=SymbolInfoString(sym,SYMBOL_CURRENCY_PROFIT);
   datetime a=TimeCurrent()-InpNewsSkipMin*60, b=TimeCurrent()+InpNewsSkipMin*60;
   for(int k=0;k<2;k++)
     {
      MqlCalendarValue v[]; if(CalendarValueHistory(v,a,b,NULL,c[k])<=0) continue;
      for(int i=0;i<ArraySize(v);i++)
        { MqlCalendarEvent e; if(CalendarEventById(v[i].event_id,e) && e.importance==CALENDAR_IMPORTANCE_HIGH) { what=c[k]+":"+e.name; return true; } }
     }
   return false;
  }

void TryEntry(const int idx)
  {
   CModule *m=g_mod[idx]; string sym=m.Sym();
   int dir=0; double stop=0, tpR=0; int hold=0; string why="";
   if(!m.Signal(dir,stop,tpR,hold,why)) return;
   MqlDateTime t; TimeToStruct(TimeCurrent(),t);
   RV4State s; RV4GatherState(s,g_start,g_start,InpPhaseTargetPct/100.0*g_init,g_day_start,InpCostAllow001);
   double pv,nt; RV4SymbolMoney(sym,pv,nt);
   double bid=SymbolInfoDouble(sym,SYMBOL_BID), ask=SymbolInfoDouble(sym,SYMBOL_ASK);
   int dg=(int)SymbolInfoInteger(sym,SYMBOL_DIGITS); double pip=(dg==3||dg==5)?10*SymbolInfoDouble(sym,SYMBOL_POINT):SymbolInfoDouble(sym,SYMBOL_POINT);
   double cost_pips=(ask-bid)/pip + InpCostAllow001/MathMax(pv,1e-9);
   double lots=0; string extra="";
   int r=RV6CheckEntry(g_p,s,stop,cost_pips,pv,nt,false,InpFunded,stop>0,hold>0,t.hour,lots);
   string gate="";
   if(r==RV4_OK)
     {
      if(g_halted) gate="HALTED"; else if(g_paused) gate="DAILY_PAUSED";
      else if(t.day_of_week==5 && t.hour>=InpFridayFlatHour) gate="FRIDAY_FLAT";
      else if(t.day_of_week==0 || t.day_of_week==6) gate="WEEKEND";
      else if(EntriesThisWeek()>=InpMaxTradesWeek) gate="WEEKLY_CAP";
      else if(NewsNear(sym,extra)) gate="NEWS:"+extra;
     }
   LogF("decisions.csv","server_time,module,symbol,dir,stop_pips,tp_R,max_hold_h,why,equity,day_pnl,n_open_plus_pending,open_stop_risk,pending_stop_risk,floating_loss,realised_loss_cycle,open_pending_notional,realised_phase_profit,phase_target,trading_days_done,cost_pips,pipval_per001,notional_per001,funded,server_hour,engine_reason,lots,extra_gate",
        StringFormat("%s,%s,%d,%.1f,%.2f,%d,%s,%.4f,%.4f,%d,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%d,%.6f,%.8f,%.6f,%d,%d,%s,%.2f,%s",
                     m.Name(),sym,dir,stop,tpR,hold,why,s.equity,s.day_pnl,s.n_open_plus_pending,s.open_stop_risk,s.pending_stop_risk,s.floating_loss,s.realised_loss_cycle,
                     s.open_pending_notional,s.realised_phase_profit,s.phase_target,s.trading_days_done,cost_pips,pv,nt,(int)InpFunded,t.hour,RV4ReasonName(r),lots,gate));
   if(r!=RV4_OK || gate!="") return;
   double px=(dir>0?ask:bid), sl=NormalizeDouble(px-dir*stop*pip,dg), tp=(tpR>0?NormalizeDouble(px+dir*tpR*stop*pip,dg):0.0);
   g_trade.SetExpertMagicNumber(FR_MAGIC+idx);
   string cm=StringFormat("F%d|H%d",idx,hold);
   bool ok=(dir>0?g_trade.Buy(lots,sym,0,sl,tp,cm):g_trade.Sell(lots,sym,0,sl,tp,cm));
   LogF("fills.csv","server_time,action,module,symbol,ticket,lots,price,sl,tp,note,retcode",
        StringFormat("%s,%s,%s,%I64u,%.2f,%.5f,%.5f,%.5f,%s,%u",(dir>0?"OPEN_BUY":"OPEN_SELL"),m.Name(),sym,g_trade.ResultOrder(),lots,g_trade.ResultPrice(),sl,tp,cm,g_trade.ResultRetcode()));
  }

void Manage()
  {
   string today=TimeToString(TimeCurrent(),TIME_DATE);
   if(today!=g_day) { g_day=today; g_day_start=AccountInfoDouble(ACCOUNT_EQUITY); if(g_paused) Ev("DAILY_RESUME",""); g_paused=false; }
   double eq=AccountInfoDouble(ACCOUNT_EQUITY);
   if(!g_halted && g_init-eq>=g_p.overall) { g_halted=true; GlobalVariableSet(GV_HALT,1.0); CloseOurs("TOTAL_6PCT_HALT"); Ev("HALT",StringFormat("equity=%.2f",eq)); return; }
   if(!g_paused && eq-g_day_start<=-g_p.daily) { g_paused=true; CloseOurs("DAILY_2PCT_PAUSE"); Ev("DAILY_PAUSE",StringFormat("equity=%.2f",eq)); }
   MqlDateTime t; TimeToStruct(TimeCurrent(),t);
   if(t.day_of_week==5 && t.hour>=InpFridayFlatHour) CloseOurs("FRIDAY_FLAT");
   for(int i=PositionsTotal()-1;i>=0;i--)                     // max hold
     {
      ulong tk=PositionGetTicket(i); if(tk==0 || !IsOurs(PositionGetInteger(POSITION_MAGIC))) continue;
      string cm=PositionGetString(POSITION_COMMENT); int p=StringFind(cm,"|H"); if(p<0) continue;
      int hold=(int)StringToInteger(StringSubstr(cm,p+2));
      if(hold>0 && TimeCurrent()-(datetime)PositionGetInteger(POSITION_TIME)>=hold*3600)
        { g_trade.PositionClose(tk); LogF("fills.csv","server_time,action,module,symbol,ticket,lots,price,sl,tp,note,retcode",StringFormat("CLOSE,,%s,%I64u,,,,,MAX_HOLD,%u",PositionGetString(POSITION_SYMBOL),tk,g_trade.ResultRetcode())); }
     }
  }

void OnTimer() { Manage(); }

void OnTick()
  {
   Manage();
   for(int i=0;i<ArraySize(g_mod);i++)
     {
      datetime bt=iTime(g_mod[i].Sym(),g_mod[i].Tf(),0);
      if(bt==0 || bt==g_lastbar[i]) continue;
      g_lastbar[i]=bt; TryEntry(i);
     }
  }

void OnTradeTransaction(const MqlTradeTransaction &tr,const MqlTradeRequest &rq,const MqlTradeResult &rs)
  {
   if(tr.type!=TRADE_TRANSACTION_DEAL_ADD || !HistoryDealSelect(tr.deal) || !IsOurs(HistoryDealGetInteger(tr.deal,DEAL_MAGIC))) return;
   LogF("deals.csv","server_time,deal,magic,symbol,entry,type,volume,price,profit,swap,commission,reason",
        StringFormat("%I64u,%d,%s,%d,%d,%.2f,%.5f,%.2f,%.2f,%.2f,%d",tr.deal,(int)HistoryDealGetInteger(tr.deal,DEAL_MAGIC),HistoryDealGetString(tr.deal,DEAL_SYMBOL),
                     (int)HistoryDealGetInteger(tr.deal,DEAL_ENTRY),(int)HistoryDealGetInteger(tr.deal,DEAL_TYPE),HistoryDealGetDouble(tr.deal,DEAL_VOLUME),
                     HistoryDealGetDouble(tr.deal,DEAL_PRICE),HistoryDealGetDouble(tr.deal,DEAL_PROFIT),HistoryDealGetDouble(tr.deal,DEAL_SWAP),
                     HistoryDealGetDouble(tr.deal,DEAL_COMMISSION),(int)HistoryDealGetInteger(tr.deal,DEAL_REASON)));
  }
