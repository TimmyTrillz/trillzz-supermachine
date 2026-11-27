//+------------------------------------------------------------------+
//| TRILLZZ_OPUS100_RiskEA.mq5  (Expert Advisor SKELETON, DEMO ONLY)   |
//| Enforces ACCOUNT_C v4 (sealed 152698d5) on the whole account.      |
//| - NO STRATEGY LOGIC: it never opens a trade. RequestEntry() only   |
//|   computes and logs the lot size a strategy WOULD be allowed.      |
//| - Refuses to start on any non-demo account.                        |
//| - Protective actions it CAN take on the demo (all logged):         |
//|   * total stop (-6% of initial, floating): close all positions,    |
//|     delete all pending orders, halt for good;                      |
//|   * daily stop (-2% of initial, floating): close all, delete       |
//|     pending, pause until the next broker day;                      |
//|   * target lock (realised target + 2 trading days): delete pending; |
//|   * max-hold: close a position whose comment says MH=<hours> once   |
//|     that many hours have passed.                                   |
//| - Does not read login, name, password or any credential.           |
//+------------------------------------------------------------------+
#property copyright "TRILLZZ research"
#property version   "1.00"
#include <Trade\Trade.mqh>
#include "TRILLZZ_RiskV4.mqh"

input double   InpInitialBalance = 5000.0;   // initial balance of the phase/account (account currency)
input double   InpPhaseTarget    = 400.0;    // phase target in account currency (+8% phase 1, +4% phase 2)
input datetime InpPhaseStart     = D'2026.11.27 00:00';  // phase start (server time)
input datetime InpCycleStart     = D'2026.11.27 00:00';  // payout-cycle start (realised losses counted from here)
input double   InpCostAllowPer001= 0.20;     // commission + slippage allowance per 0.01 lot (account currency)
input int      InpHeartbeatMin   = 60;       // state log interval, minutes

CTrade   g_trade;
RV4Policy g_p;
double   g_day_start_equity=0;
string   g_day="";
bool     g_halted=false, g_paused=false;
datetime g_last_beat=0;
const string GV_HALT="TRILLZZ_OPUS100_RISKV4_HALTED";

bool IsDemo() { return AccountInfoInteger(ACCOUNT_TRADE_MODE)==ACCOUNT_TRADE_MODE_DEMO; }

int OnInit()
  {
   if(!IsDemo()) { Print("TRILLZZ_OPUS100_RiskEA: NOT a demo account. Refusing to start."); return INIT_FAILED; }
   RV4MakePolicy(g_p,InpInitialBalance);
   g_halted=GlobalVariableCheck(GV_HALT) && GlobalVariableGet(GV_HALT)>0.5;
   g_day=TimeToString(TimeCurrent(),TIME_DATE); g_day_start_equity=AccountInfoDouble(ACCOUNT_EQUITY);
   RV4State s; RV4GatherState(s,InpCycleStart,InpPhaseStart,InpPhaseTarget,g_day_start_equity,InpCostAllowPer001);
   RV4Log("INIT","*",s,RV4_OK,0,StringFormat("ACCOUNT_C_v4 danger=%.2f per_trade=%.2f daily=%.2f total=%.2f currency=%s halted=%d",
          g_p.danger_total,g_p.per_trade_max,g_p.daily,g_p.overall,AccountInfoString(ACCOUNT_CURRENCY),(int)g_halted));
   EventSetTimer(10);
   return INIT_SUCCEEDED;
  }

void OnDeinit(const int reason) { EventKillTimer(); }

void CloseAllAndCancel(const string why,RV4State &s)
  {
   for(int i=PositionsTotal()-1;i>=0;i--) { ulong tk=PositionGetTicket(i); if(tk>0) g_trade.PositionClose(tk); }
   CancelPending(why,s);
   RV4Log("CLOSE_ALL","*",s,RV4_OK,0,why);
  }

void CancelPending(const string why,RV4State &s)
  {
   int n=0;
   for(int j=OrdersTotal()-1;j>=0;j--) { ulong tk=OrderGetTicket(j); if(tk>0 && g_trade.OrderDelete(tk)) n++; }
   if(n>0) RV4Log("CANCEL_PENDING","*",s,RV4_OK,0,StringFormat("%s: %d deleted",why,n));
  }

void EnforceMaxHold(RV4State &s)
  {
   for(int i=PositionsTotal()-1;i>=0;i--)
     {
      ulong tk=PositionGetTicket(i); if(tk==0) continue;
      string c=PositionGetString(POSITION_COMMENT); int k=StringFind(c,"MH=");
      if(k<0) continue;
      long hours=StringToInteger(StringSubstr(c,k+3));
      datetime opened=(datetime)PositionGetInteger(POSITION_TIME);
      if(hours>0 && TimeCurrent()-opened>=hours*3600)
        { g_trade.PositionClose(tk); RV4Log("MAX_HOLD_EXIT",PositionGetString(POSITION_SYMBOL),s,RV4_OK,0,StringFormat("ticket %I64u after %I64d h",tk,hours)); }
     }
  }

void OnTimer()
  {
   string today=TimeToString(TimeCurrent(),TIME_DATE);
   if(today!=g_day) { g_day=today; g_day_start_equity=AccountInfoDouble(ACCOUNT_EQUITY); g_paused=false; }
   RV4State s; RV4GatherState(s,InpCycleStart,InpPhaseStart,InpPhaseTarget,g_day_start_equity,InpCostAllowPer001);
   if(!g_halted && g_p.initial_balance-s.equity>=g_p.overall)
     { g_halted=true; GlobalVariableSet(GV_HALT,1.0); CloseAllAndCancel("OVERALL_SHUTDOWN",s); }
   else if(!g_halted && !g_paused && s.day_pnl<=-g_p.daily)
     { g_paused=true; CloseAllAndCancel("DAILY_PAUSE",s); }
   if(RV4TargetLock(g_p,s)) CancelPending("TARGET_LOCK",s);
   EnforceMaxHold(s);
   if(TimeCurrent()-g_last_beat>=InpHeartbeatMin*60) { g_last_beat=TimeCurrent(); RV4Log("STATE","*",s,RV4_OK,0,StringFormat("brakes=%d halted=%d paused=%d",RV4Brakes(g_p,s),(int)g_halted,(int)g_paused)); }
  }

// A future strategy calls this. In this skeleton it ONLY computes and logs the allowed lot size; it never sends an order.
double RequestEntry(const string sym,const double stop_pips,const double cost_pips,const bool slow,const bool has_max_hold)
  {
   RV4State s; RV4GatherState(s,InpCycleStart,InpPhaseStart,InpPhaseTarget,g_day_start_equity,InpCostAllowPer001);
   double pv,np,lots=0; int r;
   MqlDateTime mt; TimeToStruct(TimeCurrent(),mt);
   if(g_halted) r=RV4_OVERALL_SHUTDOWN;
   else if(g_paused) r=RV4_DAILY_PAUSE;
   else if(!RV4SymbolMoney(sym,pv,np)) r=RV4_NOTIONAL_CAP;
   else r=RV4CheckEntry(g_p,s,stop_pips,cost_pips,pv,np,slow,true,has_max_hold,mt.hour,lots);
   RV4Log("ENTRY_CHECK",sym,s,r,lots,"skeleton: no order sent (no strategy logic)");
   return (r==RV4_OK ? lots : 0.0);
  }

void OnTick() { }
