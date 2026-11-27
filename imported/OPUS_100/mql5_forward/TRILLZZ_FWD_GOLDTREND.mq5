//+------------------------------------------------------------------+
//| TRILLZZ_FWD_GOLDTREND.mq5  - BOT #2 (OWNER-OVERRIDE DEMO TEST)    |
//| Gold 12-month trend (edge #2, gold leg), monthly rebalance.       |
//| Signal: sign of ln(C[m-1]/C[m-13]) on completed MN1 closes.       |
//| Stop: 2 sigma of the last 36 monthly log returns (>=24 needed).   |
//| Risk: ACCOUNT_C v6 shares of the INITIAL balance: 0.8% per trade, |
//| danger 2.8%, daily 2% (close + pause day), total 6% (close+halt), |
//| notional <= 100% of balance, entries blocked 00:00-02:00 server.  |
//| No take-profit: exit at the monthly flip or at the stop.          |
//| DEMO ONLY. Own account only (account-wide stops). Magic 61002.    |
//| No martingale, grid or averaging down. Not validated.             |
//+------------------------------------------------------------------+
#property copyright "TRILLZZ research"
#property version   "1.00"
#include <Trade\Trade.mqh>

input string InpSymbol      = "XAUUSD";
input double InpInitialBal  = 0.0;     // 0 = use the balance at first attach (stored in a GlobalVariable)

#define GT_MAGIC 61002
string GV_INIT="TRILLZZ_GT_INIT", GV_LASTK="TRILLZZ_GT_LASTK", GV_HALT="TRILLZZ_GT_HALT";
string DIR="TRILLZZ_OPUS\\forward\\GOLDTREND\\";
CTrade g_trade;
double g_init=0, g_day_start=0; string g_day=""; bool g_paused=false, g_halted=false;

void Log(const string file,const string header,const string line)
  {
   string path=DIR+file; bool isnew=!FileIsExist(path);
   int h=FileOpen(path,FILE_READ|FILE_WRITE|FILE_TXT|FILE_ANSI|FILE_SHARE_READ);
   if(h==INVALID_HANDLE) return;
   FileSeek(h,0,SEEK_END); if(isnew) FileWriteString(h,header+"\r\n");
   FileWriteString(h,TimeToString(TimeCurrent(),TIME_DATE|TIME_SECONDS)+","+line+"\r\n"); FileClose(h);
  }
void Ev(const string ev,const string d) { Log("events.csv","server_time,event,detail",ev+","+d); Print("GOLDTREND ",ev," ",d); }

int MonthKey(datetime t) { MqlDateTime s; TimeToStruct(t,s); return s.year*12+s.mon-1; }

int OnInit()
  {
   if(AccountInfoInteger(ACCOUNT_TRADE_MODE)!=ACCOUNT_TRADE_MODE_DEMO) { Print("GOLDTREND: not a demo account - refusing."); return INIT_FAILED; }
   if(!SymbolSelect(InpSymbol,true)) { Print("GOLDTREND: symbol not available"); return INIT_FAILED; }
   if(GlobalVariableCheck(GV_INIT)) g_init=GlobalVariableGet(GV_INIT);
   else { g_init=(InpInitialBal>0?InpInitialBal:AccountInfoDouble(ACCOUNT_BALANCE)); GlobalVariableSet(GV_INIT,g_init); }
   g_halted=GlobalVariableCheck(GV_HALT);
   g_trade.SetExpertMagicNumber(GT_MAGIC); g_trade.SetDeviationInPoints(50);
   g_day=TimeToString(TimeCurrent(),TIME_DATE); g_day_start=AccountInfoDouble(ACCOUNT_EQUITY);
   Ev("INIT",StringFormat("v6 init=%.2f %s per_trade=%.2f danger=%.2f daily=%.2f total=%.2f halted=%d",g_init,AccountInfoString(ACCOUNT_CURRENCY),0.008*g_init,0.028*g_init,0.02*g_init,0.06*g_init,(int)g_halted));
   EventSetTimer(30);
   return INIT_SUCCEEDED;
  }
void OnDeinit(const int r) { EventKillTimer(); }

void CloseAll(const string why)
  {
   for(int i=PositionsTotal()-1;i>=0;i--) { ulong tk=PositionGetTicket(i); if(tk>0) { bool ok=g_trade.PositionClose(tk); Log("fills.csv","server_time,action,symbol,ticket,lots,price,sl,reason,retcode",StringFormat("CLOSE,%s,%I64u,,,,%s,%u",PositionGetString(POSITION_SYMBOL),tk,why,g_trade.ResultRetcode())); } }
   for(int i=OrdersTotal()-1;i>=0;i--) { ulong tk=OrderGetTicket(i); if(tk>0) g_trade.OrderDelete(tk); }
   Ev("CLOSE_ALL",why);
  }

int HeldDir(ulong &tk)
  {
   tk=0;
   for(int i=PositionsTotal()-1;i>=0;i--)
     {
      ulong t=PositionGetTicket(i); if(t==0) continue;
      if(PositionGetInteger(POSITION_MAGIC)!=GT_MAGIC || PositionGetString(POSITION_SYMBOL)!=InpSymbol) continue;
      tk=t; return (PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY?1:-1);
     }
   return 0;
  }

void Rebalance(const int k)
  {
   MqlRates r[]; ArraySetAsSeries(r,true);
   int n=0; for(int t=0;t<20 && n<26;t++) { n=CopyRates(InpSymbol,PERIOD_MN1,1,40,r); if(n<26) Sleep(250); }   // index 0 = last COMPLETED month
   if(n<26) { Ev("SKIP","not enough monthly history n="+IntegerToString(n)); GlobalVariableSet(GV_LASTK,k); return; }
   double sig=MathLog(r[0].close/r[12].close);
   int m=MathMin(36,n-1); double s=0,s2=0;
   for(int i=0;i<m;i++) { double x=MathLog(r[i].close/r[i+1].close); s+=x; s2+=x*x; }
   double mu=s/m, sd=MathSqrt(MathMax(0.0,(s2-m*mu*mu)/(m-1)));
   int want=(sig>0?1:(sig<0?-1:0));
   ulong tk; int held=HeldDir(tk);
   double bid=SymbolInfoDouble(InpSymbol,SYMBOL_BID), ask=SymbolInfoDouble(InpSymbol,SYMBOL_ASK);
   Log("decisions.csv","server_time,month_key,last_month,close_last,close_12ago,signal,sigma36,months_used,want,held,bid,ask",
       StringFormat("%d,%s,%.2f,%.2f,%.6f,%.6f,%d,%d,%d,%.2f,%.2f",k,TimeToString(r[0].time,TIME_DATE),r[0].close,r[12].close,sig,sd,m,want,held,bid,ask));
   if(held!=0 && held==want) { Ev("KEEP",StringFormat("dir=%d",held)); GlobalVariableSet(GV_LASTK,k); return; }
   if(held!=0) { bool ok=g_trade.PositionClose(tk); Log("fills.csv","server_time,action,symbol,ticket,lots,price,sl,reason,retcode",StringFormat("CLOSE,%s,%I64u,,,,FLIP,%u",InpSymbol,tk,g_trade.ResultRetcode())); }
   if(want==0 || g_halted || g_paused) { GlobalVariableSet(GV_LASTK,k); return; }
   // ---- sizing under v6 (per trade 0.8% of initial; danger 2.8%; notional <= balance) ----
   double px=(want>0?ask:bid), stopd=2.0*sd*px;
   double tv=SymbolInfoDouble(InpSymbol,SYMBOL_TRADE_TICK_VALUE), ts=SymbolInfoDouble(InpSymbol,SYMBOL_TRADE_TICK_SIZE);
   double vmin=SymbolInfoDouble(InpSymbol,SYMBOL_VOLUME_MIN), vstep=SymbolInfoDouble(InpSymbol,SYMBOL_VOLUME_STEP), csz=SymbolInfoDouble(InpSymbol,SYMBOL_TRADE_CONTRACT_SIZE);
   double money_per_lot_per_price=tv/ts;                                       // account money per 1.00 lot per 1.0 price move
   double notional_per_lot=px*money_per_lot_per_price;                          // account money notional of 1.00 lot
   double cost_per_lot=(ask-bid+2*0.10)*money_per_lot_per_price + 2*0.000016*notional_per_lot; // spread + 0.10/side slippage + 0.0016%/side commission
   double risk_per_lot=stopd*money_per_lot_per_price+cost_per_lot;
   double slot=0.008*g_init;                                                    // one position only, so danger 2.8% never binds
   double lots=MathFloor(slot/risk_per_lot/vstep+1e-9)*vstep;
   if(notional_per_lot>0) lots=MathMin(lots,MathFloor(AccountInfoDouble(ACCOUNT_BALANCE)/notional_per_lot/vstep+1e-9)*vstep);
   MqlDateTime st; TimeToStruct(TimeCurrent(),st);
   string chk=StringFormat("slot=%.2f stop_price=%.2f risk_per_lot=%.2f lots=%.2f vmin=%.2f",slot,stopd,risk_per_lot,lots,vmin);
   if(st.hour<2) { Ev("REFUSE","ENTRY_WINDOW_BLOCKED "+chk); return; }                // retry after 02:00 (LASTK not set)
   if(lots<vmin-1e-9) { Ev("REFUSE","MIN_LOT_TOO_BIG "+chk); GlobalVariableSet(GV_LASTK,k); return; }
   double sl=NormalizeDouble(want>0?px-stopd:px+stopd,(int)SymbolInfoInteger(InpSymbol,SYMBOL_DIGITS));
   bool ok=(want>0?g_trade.Buy(lots,InpSymbol,0,sl,0,"GT"):g_trade.Sell(lots,InpSymbol,0,sl,0,"GT"));
   Log("fills.csv","server_time,action,symbol,ticket,lots,price,sl,reason,retcode",
       StringFormat("%s,%s,%I64u,%.2f,%.2f,%.2f,%s,%u",(want>0?"OPEN_BUY":"OPEN_SELL"),InpSymbol,g_trade.ResultOrder(),lots,g_trade.ResultPrice(),sl,chk,g_trade.ResultRetcode()));
   GlobalVariableSet(GV_LASTK,k);
  }

void OnTimer()
  {
   string today=TimeToString(TimeCurrent(),TIME_DATE);
   if(today!=g_day) { g_day=today; g_day_start=AccountInfoDouble(ACCOUNT_EQUITY); g_paused=false; }
   double eq=AccountInfoDouble(ACCOUNT_EQUITY);
   if(!g_halted && g_init-eq>=0.06*g_init) { g_halted=true; GlobalVariableSet(GV_HALT,1.0); CloseAll("TOTAL_6PCT_HALT"); return; }
   if(!g_halted && !g_paused && eq-g_day_start<=-0.02*g_init) { g_paused=true; CloseAll("DAILY_2PCT_PAUSE"); return; }
   if(g_halted) return;
   MqlDateTime st; TimeToStruct(TimeCurrent(),st);
   if(st.day_of_week==0 || st.day_of_week==6) return;
   int k=MonthKey(TimeCurrent());
   double last=(GlobalVariableCheck(GV_LASTK)?GlobalVariableGet(GV_LASTK):-1);
   if((int)last!=k && st.hour>=2) Rebalance(k);    // first attach rebalances at once (owner wants a live position today), then monthly
  }

void OnTradeTransaction(const MqlTradeTransaction &tr,const MqlTradeRequest &rq,const MqlTradeResult &rs)
  {
   if(tr.type!=TRADE_TRANSACTION_DEAL_ADD || !HistoryDealSelect(tr.deal)) return;
   if(HistoryDealGetInteger(tr.deal,DEAL_MAGIC)!=GT_MAGIC) return;
   Log("deals.csv","server_time,deal,symbol,entry,type,volume,price,profit,swap,commission,reason",
       StringFormat("%I64u,%s,%d,%d,%.2f,%.2f,%.2f,%.2f,%.2f,%d",tr.deal,HistoryDealGetString(tr.deal,DEAL_SYMBOL),(int)HistoryDealGetInteger(tr.deal,DEAL_ENTRY),(int)HistoryDealGetInteger(tr.deal,DEAL_TYPE),
                    HistoryDealGetDouble(tr.deal,DEAL_VOLUME),HistoryDealGetDouble(tr.deal,DEAL_PRICE),HistoryDealGetDouble(tr.deal,DEAL_PROFIT),HistoryDealGetDouble(tr.deal,DEAL_SWAP),HistoryDealGetDouble(tr.deal,DEAL_COMMISSION),(int)HistoryDealGetInteger(tr.deal,DEAL_REASON)));
  }
