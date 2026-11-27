//+------------------------------------------------------------------+
//| TRILLZZ_FWD_CVM.mq5  - DEMO FORWARD TEST EA for the sealed CVM     |
//| strategy (OPUS_100; pre-registration 99d60a5a + RA1) under the     |
//| ACCOUNT_C v5 risk engine (sealed 439ef8e9).                         |
//|                                                                     |
//| WHAT IT DOES (only on a DEMO account; refuses anything else):       |
//|  * Once a month, on the first weekday of a new month at or after    |
//|    02:00 server time, it reads the COMPLETED month-end D1 closes of |
//|    AUDUSD NZDUSD GBPUSD USDJPY USDCHF USDCAD EURUSD (and 12 and 60  |
//|    months back) plus the owner-maintained input file (interest      |
//|    rates and lag-adjusted CPI), and picks the 3 currencies with the |
//|    strongest combined carry + value + momentum score.               |
//|  * It closes its own positions that are no longer selected or have  |
//|    flipped, and opens new ones at 0.01 lot with a STOP LOSS sent    |
//|    with the order (largest stop whose loss+cost = the 40 per-trade  |
//|    cap, in the account currency). No take-profit (sealed rule).     |
//|  * Every entry must pass the v5 risk engine (danger total, budget,  |
//|    brakes, notional, positions, settlement window, target lock).    |
//|  * Account-wide protection: total stop (-6% floating) closes all    |
//|    and halts for good; daily stop (-2%) closes all and pauses until |
//|    the next day; target lock cancels pending orders.                |
//|  * Logs every monthly decision, fill and close to                   |
//|    MQL5\Files\TRILLZZ_OPUS\forward\CVM\ (never the account number). |
//| The owner enables Algo Trading; this EA never toggles it.           |
//+------------------------------------------------------------------+
#property copyright "TRILLZZ research"
#property version   "1.01"
// FB1 (2026-11-27, disclosed amendment): the Strategy Tester only gives the EA files that are declared here; without it the
// tester run had no inputs (12 x INPUTS_MISSING_FLAT). No change to live/demo behaviour or to any trading rule.
#property tester_file "TRILLZZ_OPUS\\forward\\CVM\\cvm_inputs.csv"
#include <Trade\Trade.mqh>
#include "TRILLZZ_RiskV5.mqh"
#include "TRILLZZ_CVM_Signal.mqh"

input double   InpInitialBalance = 5000.0;        // initial balance (account currency)
input double   InpPhaseTarget    = 400.0;         // phase target (account currency)
input datetime InpPhaseStart     = D'2026.12.01 00:00';
input datetime InpCycleStart     = D'2026.12.01 00:00';
input bool     InpFunded         = false;         // v5: realised losses count only when true
input string   InpInputsFile     = "TRILLZZ_OPUS\\forward\\CVM\\cvm_inputs.csv";
input int      InpInputsDeadlineDay = 10;         // if inputs for the month are still missing on this day: go flat for the month

#define CVM_MAGIC 61001
const double SPREAD_CONS[CVM_NC]={1.2,1.6,1.4,1.0,1.5,1.5,1.0};   // conservative round-trip spread, pips (AUD NZD GBP JPY CHF CAD EUR pairs)
const double SLIP_RT=0.6, COMM_USD=0.14;
const string LOGDIR="TRILLZZ_OPUS\\forward\\CVM\\";
const string GV_LASTK="TRILLZZ_FWD_CVM_LASTK", GV_HALT="TRILLZZ_FWD_CVM_HALTED";

CTrade    g_trade;
RV4Policy g_p;
double    g_day_start_equity=0; string g_day=""; bool g_paused=false, g_halted=false;
// inputs file: month index -> rates/cpi (USD first, then CVM_CUR order)
int       g_in_k[]; double g_in_rate[][8]; double g_in_cpi[][8];

int  MonthIndex(const datetime t) { MqlDateTime m; TimeToStruct(t,m); return m.year*12+m.mon-1; }
datetime MonthStart(const int k) { return StringToTime(StringFormat("%04d.%02d.01 00:00",k/12,k%12+1)); }

void LogRow(const string file,const string header,const string row)
  {
   int h=FileOpen(LOGDIR+file,FILE_READ|FILE_WRITE|FILE_TXT|FILE_ANSI|FILE_SHARE_READ);
   if(h==INVALID_HANDLE) { Print("TRILLZZ_FWD_CVM: cannot open log ",file," err ",GetLastError()); return; }
   if(FileSize(h)==0) FileWriteString(h,header+"\r\n");
   FileSeek(h,0,SEEK_END); FileWriteString(h,row+"\r\n"); FileClose(h);
  }

double ParseOrMiss(const string s) { string t=s; StringTrimLeft(t); StringTrimRight(t); return (t=="" ? CVM_MISS : StringToDouble(t)); }

bool LoadInputs()
  {
   int h=FileOpen(InpInputsFile,FILE_READ|FILE_TXT|FILE_ANSI|FILE_SHARE_READ);
   if(h==INVALID_HANDLE) { Print("TRILLZZ_FWD_CVM: inputs file missing: ",InpInputsFile); return false; }
   ArrayResize(g_in_k,0); ArrayResize(g_in_rate,0); ArrayResize(g_in_cpi,0);
   bool first=true;
   while(!FileIsEnding(h))
     {
      string line=FileReadString(h); if(first) { first=false; continue; } if(StringLen(line)<7) continue;
      string f[]; int n=StringSplit(line,',',f); if(n<17) continue;
      int k=(int)StringToInteger(StringSubstr(f[0],0,4))*12+(int)StringToInteger(StringSubstr(f[0],5,2))-1;
      int r=ArraySize(g_in_k); ArrayResize(g_in_k,r+1); ArrayResize(g_in_rate,r+1); ArrayResize(g_in_cpi,r+1);
      g_in_k[r]=k;
      for(int j=0;j<8;j++) { g_in_rate[r][j]=ParseOrMiss(f[1+j]); g_in_cpi[r][j]=ParseOrMiss(f[9+j]); }
     }
   FileClose(h); return ArraySize(g_in_k)>0;
  }
int InputsRow(const int k) { for(int i=ArraySize(g_in_k)-1;i>=0;i--) if(g_in_k[i]==k) return i; return -1; }

// last COMPLETED D1 close of month k; USD per 1 foreign unit
double MonthEndS(const int ci,const int k)
  {
   MqlRates r[]; datetime a=MonthStart(k), b=MonthStart(k+1)-1;
   int n=CopyRates(CVM_PAIR[ci],PERIOD_D1,a,b,r);
   if(n<=0) return CVM_MISS;
   double c=r[n-1].close; if(c<=0) return CVM_MISS;
   return (StringSubstr(CVM_PAIR[ci],0,3)=="USD") ? 1.0/c : c;
  }

int OnInit()
  {
   if(AccountInfoInteger(ACCOUNT_TRADE_MODE)!=ACCOUNT_TRADE_MODE_DEMO) { Print("TRILLZZ_FWD_CVM: NOT a demo account. Refusing to start."); return INIT_FAILED; }
   for(int i=0;i<CVM_NC;i++) if(!SymbolSelect(CVM_PAIR[i],true)) { Print("TRILLZZ_FWD_CVM: symbol missing ",CVM_PAIR[i]); return INIT_FAILED; }
   RV4MakePolicy(g_p,InpInitialBalance);
   g_trade.SetExpertMagicNumber(CVM_MAGIC); g_trade.SetDeviationInPoints(30);
   g_halted=GlobalVariableCheck(GV_HALT) && GlobalVariableGet(GV_HALT)>0.5;
   g_day=TimeToString(TimeCurrent(),TIME_DATE); g_day_start_equity=AccountInfoDouble(ACCOUNT_EQUITY);
   bool ok=LoadInputs();
   LogRow("events.csv","server_time,event,detail",StringFormat("%s,INIT,v5 danger=%.2f per_trade=%.2f daily=%.2f total=%.2f currency=%s funded=%d inputs_loaded=%d halted=%d",
          TimeToString(TimeCurrent(),TIME_DATE|TIME_SECONDS),g_p.danger_total,g_p.per_trade_max,g_p.daily,g_p.overall,AccountInfoString(ACCOUNT_CURRENCY),(int)InpFunded,(int)ok,(int)g_halted));
   EventSetTimer(30);
   return INIT_SUCCEEDED;
  }
void OnDeinit(const int reason) { EventKillTimer(); }

double CommissionAcct()   // C14 converted from USD to the account currency via EURUSD (USD-quoted)
  { double pv,np; if(!RV4SymbolMoney("EURUSD",pv,np)) return COMM_USD; return COMM_USD*pv/0.10; }

int PairIndex(const string sym) { for(int i=0;i<CVM_NC;i++) if(CVM_PAIR[i]==sym) return i; return -1; }

void CloseAllAndCancel(const string why)
  {
   for(int i=PositionsTotal()-1;i>=0;i--) { ulong tk=PositionGetTicket(i); if(tk>0) g_trade.PositionClose(tk); }
   for(int j=OrdersTotal()-1;j>=0;j--) { ulong tk=OrderGetTicket(j); if(tk>0) g_trade.OrderDelete(tk); }
   LogRow("events.csv","server_time,event,detail",TimeToString(TimeCurrent(),TIME_DATE|TIME_SECONDS)+",CLOSE_ALL,"+why);
  }

void ClosePosition(const ulong tk,const string why)
  {
   if(!PositionSelectByTicket(tk)) return;
   string sym=PositionGetString(POSITION_SYMBOL); double vol=PositionGetDouble(POSITION_VOLUME);
   double bid=SymbolInfoDouble(sym,SYMBOL_BID), ask=SymbolInfoDouble(sym,SYMBOL_ASK);
   bool ok=g_trade.PositionClose(tk);
   LogRow("fills.csv","server_time,action,symbol,ticket,lots,requested,filled,bid,ask,sl,reason,retcode",
          StringFormat("%s,CLOSE,%s,%I64u,%.2f,%.5f,%.5f,%.5f,%.5f,0,%s,%u",TimeToString(TimeCurrent(),TIME_DATE|TIME_SECONDS),sym,tk,vol,
                       (PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY?bid:ask),g_trade.ResultPrice(),bid,ask,why,g_trade.ResultRetcode()));
  }

void Rebalance(const int k)
  {
   string ts=TimeToString(TimeCurrent(),TIME_DATE|TIME_SECONDS);
   LoadInputs();
   int ri=InputsRow(k), r60=InputsRow(k-60);
   MqlDateTime now; TimeToStruct(TimeCurrent(),now);
   if(ri<0)
     {
      if(now.day>=InpInputsDeadlineDay)
        {   // sealed fallback: inputs never arrived -> go flat for the month
         for(int i=PositionsTotal()-1;i>=0;i--) { ulong tk=PositionGetTicket(i); if(tk>0 && PositionGetInteger(POSITION_MAGIC)==CVM_MAGIC) ClosePosition(tk,"INPUTS_MISSING_DEADLINE"); }
         GlobalVariableSet(GV_LASTK,k);
         LogRow("events.csv","server_time,event,detail",ts+",INPUTS_MISSING_FLAT,"+IntegerToString(k));
        }
      return;
     }
   CVMInputs x;
   for(int i=0;i<CVM_NC;i++)
     {
      x.S[i]=MonthEndS(i,k); x.S12[i]=MonthEndS(i,k-12); x.S60[i]=MonthEndS(i,k-60);
      x.rate[i]=g_in_rate[ri][1+i]; x.cpi[i]=g_in_cpi[ri][1+i]; x.cpi60[i]=(r60>=0 ? g_in_cpi[r60][1+i] : CVM_MISS);
     }
   x.usd_rate=g_in_rate[ri][0]; x.usd_cpi=g_in_cpi[ri][0]; x.usd_cpi60=(r60>=0 ? g_in_cpi[r60][0] : CVM_MISS);
   int sc[3], sd[3]; double score[CVM_NC]; bool el[CVM_NC];
   for(int j=0;j<3;j++) { sc[j]=-1; sd[j]=0; }
   int m=CVMSelect(x,3,sc,sd,score,el);
   string row=ts+","+IntegerToString(k);
   for(int i=0;i<CVM_NC;i++) row+=StringFormat(",%.8f,%.8f,%.8f,%.6f,%.6f,%.6f,%.6f",x.S[i],x.S12[i],x.S60[i],x.rate[i],x.cpi[i],x.cpi60[i],score[i]);
   row+=StringFormat(",%.6f,%.6f,%.6f",x.usd_rate,x.usd_cpi,x.usd_cpi60);
   for(int j=0;j<3;j++) row+=StringFormat(",%d,%d",sc[j],sd[j]);
   string hdr="server_time,month_index";
   for(int i=0;i<CVM_NC;i++) hdr+=","+CVM_CUR[i]+"_S,"+CVM_CUR[i]+"_S12,"+CVM_CUR[i]+"_S60,"+CVM_CUR[i]+"_rate,"+CVM_CUR[i]+"_cpi,"+CVM_CUR[i]+"_cpi60,"+CVM_CUR[i]+"_score";
   hdr+=",USD_rate,USD_cpi,USD_cpi60,sel1_cur,sel1_dir,sel2_cur,sel2_dir,sel3_cur,sel3_dir";
   LogRow("decisions.csv",hdr,row);
   // close own positions no longer selected or flipped
   for(int i=PositionsTotal()-1;i>=0;i--)
     {
      ulong tk=PositionGetTicket(i); if(tk==0 || PositionGetInteger(POSITION_MAGIC)!=CVM_MAGIC) continue;
      int pi=PairIndex(PositionGetString(POSITION_SYMBOL)); if(pi<0) continue;
      bool usdbase=(StringSubstr(CVM_PAIR[pi],0,3)=="USD");
      int pdir=(PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY ? 1 : -1); int cdir=(usdbase ? -pdir : pdir);
      bool keep=false; for(int j=0;j<m;j++) if(sc[j]==pi && sd[j]==cdir) keep=true;
      if(!keep) ClosePosition(tk,"REBALANCE");
     }
   // open new positions in rank order
   double comm=CommissionAcct();
   for(int j=0;j<m;j++)
     {
      int ci=sc[j]; string sym=CVM_PAIR[ci]; bool held=false;
      for(int i=PositionsTotal()-1;i>=0;i--) { ulong tk=PositionGetTicket(i); if(tk>0 && PositionGetInteger(POSITION_MAGIC)==CVM_MAGIC && PositionGetString(POSITION_SYMBOL)==sym) held=true; }
      if(held) continue;
      double pv,np; if(!RV4SymbolMoney(sym,pv,np)) continue;
      double pip=(SymbolInfoInteger(sym,SYMBOL_DIGITS)==3 || SymbolInfoInteger(sym,SYMBOL_DIGITS)==5) ? 10*SymbolInfoDouble(sym,SYMBOL_POINT) : SymbolInfoDouble(sym,SYMBOL_POINT);
      double cost_pips=SPREAD_CONS[ci]+SLIP_RT+comm/pv;
      double stop_pips=g_p.per_trade_max/pv-cost_pips;
      RV4State s; RV4GatherState(s,InpCycleStart,InpPhaseStart,InpPhaseTarget,g_day_start_equity,(comm+SLIP_RT*pv));
      double lots=0; int rc=RV5CheckEntry(g_p,s,stop_pips,cost_pips,pv,np,true,InpFunded,true,true,now.hour,lots);
      if(g_halted) rc=RV4_OVERALL_SHUTDOWN; else if(g_paused) rc=RV4_DAILY_PAUSE;
      LogRow("entry_checks.csv","server_time,month_index,symbol,equity,day_pnl,n_open_plus_pending,open_stop_risk,pending_stop_risk,floating_loss,realised_loss_cycle,open_pending_notional,realised_phase_profit,phase_target,trading_days_done,stop_pips,cost_pips,pipval_per001,notional_per001,funded,server_hour,reason,lots,halted,paused",
             StringFormat("%s,%d,%s,%.4f,%.4f,%d,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%d,%.6f,%.6f,%.8f,%.6f,%d,%d,%s,%.2f,%d,%d",ts,k,sym,s.equity,s.day_pnl,s.n_open_plus_pending,
                          s.open_stop_risk,s.pending_stop_risk,s.floating_loss,s.realised_loss_cycle,s.open_pending_notional,s.realised_phase_profit,s.phase_target,
                          s.trading_days_done,stop_pips,cost_pips,pv,np,(int)InpFunded,now.hour,RV4ReasonName(rc),lots,(int)g_halted,(int)g_paused));
      bool usdbase=(StringSubstr(sym,0,3)=="USD"); int pdir=(usdbase ? -sd[j] : sd[j]);
      string fh="server_time,action,symbol,ticket,lots,requested,filled,bid,ask,sl,reason,retcode";
      double bid=SymbolInfoDouble(sym,SYMBOL_BID), ask=SymbolInfoDouble(sym,SYMBOL_ASK);
      if(rc!=RV4_OK)
        { LogRow("fills.csv",fh,StringFormat("%s,REFUSED,%s,0,0,0,0,%.5f,%.5f,0,%s stop_pips=%.1f pv=%.5f,0",ts,sym,bid,ask,RV4ReasonName(rc),stop_pips,pv)); continue; }
      lots=0.01;                                            // sealed: 0.01 lot per position
      int dg=(int)SymbolInfoInteger(sym,SYMBOL_DIGITS);
      double req=(pdir>0 ? ask : bid), sl=NormalizeDouble(req-pdir*stop_pips*pip,dg);
      string cmt=StringFormat("TRZ_CVM|k=%d",k);
      bool ok=(pdir>0 ? g_trade.Buy(lots,sym,0,sl,0,cmt) : g_trade.Sell(lots,sym,0,sl,0,cmt));
      LogRow("fills.csv",fh,StringFormat("%s,OPEN_%s,%s,%I64u,%.2f,%.5f,%.5f,%.5f,%.5f,%.5f,stop_pips=%.1f cost_pips=%.2f pv=%.5f,%u",ts,(pdir>0?"BUY":"SELL"),sym,
             g_trade.ResultOrder(),lots,req,g_trade.ResultPrice(),bid,ask,sl,stop_pips,cost_pips,pv,g_trade.ResultRetcode()));
      if(!ok) LogRow("events.csv","server_time,event,detail",ts+",ORDER_FAILED,"+sym+" retcode "+IntegerToString((int)g_trade.ResultRetcode()));
     }
   GlobalVariableSet(GV_LASTK,k);
  }

void OnTimer()
  {
   string today=TimeToString(TimeCurrent(),TIME_DATE);
   if(today!=g_day) { g_day=today; g_day_start_equity=AccountInfoDouble(ACCOUNT_EQUITY); g_paused=false; }
   RV4State s; RV4GatherState(s,InpCycleStart,InpPhaseStart,InpPhaseTarget,g_day_start_equity,CommissionAcct());
   string ts=TimeToString(TimeCurrent(),TIME_DATE|TIME_SECONDS);
   if(!g_halted && g_p.initial_balance-s.equity>=g_p.overall) { g_halted=true; GlobalVariableSet(GV_HALT,1.0); CloseAllAndCancel("OVERALL_SHUTDOWN"); }
   else if(!g_halted && !g_paused && s.day_pnl<=-g_p.daily) { g_paused=true; CloseAllAndCancel("DAILY_PAUSE"); }
   if(RV4TargetLock(g_p,s)) { for(int j=OrdersTotal()-1;j>=0;j--) { ulong tk=OrderGetTicket(j); if(tk>0) g_trade.OrderDelete(tk); } }
   if(g_halted) return;
   MqlDateTime t; TimeToStruct(TimeCurrent(),t);
   int k=MonthIndex(TimeCurrent())-1;
   int lastk=(GlobalVariableCheck(GV_LASTK) ? (int)GlobalVariableGet(GV_LASTK) : -1);
   if(k>lastk && t.day_of_week>=1 && t.day_of_week<=5 && t.hour>=2 && TimeCurrent()-SymbolInfoInteger("EURUSD",SYMBOL_TIME)<600)
      Rebalance(k);
  }

void OnTradeTransaction(const MqlTradeTransaction &tr,const MqlTradeRequest &rq,const MqlTradeResult &rs)
  {
   if(tr.type!=TRADE_TRANSACTION_DEAL_ADD) return;
   if(!HistoryDealSelect(tr.deal)) return;
   if(HistoryDealGetInteger(tr.deal,DEAL_MAGIC)!=CVM_MAGIC) return;
   LogRow("deals.csv","server_time,deal,symbol,entry,type,volume,price,profit,swap,commission,reason",
          StringFormat("%s,%I64u,%s,%d,%d,%.2f,%.5f,%.2f,%.2f,%.2f,%d",TimeToString((datetime)HistoryDealGetInteger(tr.deal,DEAL_TIME),TIME_DATE|TIME_SECONDS),tr.deal,
                       HistoryDealGetString(tr.deal,DEAL_SYMBOL),(int)HistoryDealGetInteger(tr.deal,DEAL_ENTRY),(int)HistoryDealGetInteger(tr.deal,DEAL_TYPE),
                       HistoryDealGetDouble(tr.deal,DEAL_VOLUME),HistoryDealGetDouble(tr.deal,DEAL_PRICE),HistoryDealGetDouble(tr.deal,DEAL_PROFIT),
                       HistoryDealGetDouble(tr.deal,DEAL_SWAP),HistoryDealGetDouble(tr.deal,DEAL_COMMISSION),(int)HistoryDealGetInteger(tr.deal,DEAL_REASON)));
  }

void OnTick() { }
