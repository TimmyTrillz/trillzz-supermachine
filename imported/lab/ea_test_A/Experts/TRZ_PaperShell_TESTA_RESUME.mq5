//+------------------------------------------------------------------+
//| TRZ_PaperShell.mq5 - multi-strategy EA shell, PAPER ONLY.         |
//| Places no orders: every fill is simulated by CTRZPaperBroker and  |
//| logged to MQL5\Files\TRZ_PAPER\. Safe to attach on a demo chart;  |
//| it refuses to run if Algo Trading is enabled (owner rule).        |
//+------------------------------------------------------------------+
#property strict
#property version "0.12"
#property tester_file "TRZ_PAPER\\state.csv"   // TEST ONLY: the tester wipes its sandbox, so the saved state is handed over this way
#property tester_file "TRZ_PAPER\\acted.csv"
#include <TRZ_TESTA/RiskEngine.mqh>
#include <TRZ_TESTA/Strategy.mqh>
#include <TRZ_TESTA/PaperBroker.mqh>
#include <TRZ_TESTA/TestPressure.mqh>   // TEST ONLY

input double InpRiskPerTrade   = 25.0;   // $ risk per trade
input int    InpMaxOpen        = 2;
input double InpMaxOpenRisk    = 75.0;
input double InpDailyBuffer    = 40.0;
input double InpFloorBuffer    = 50.0;
input double InpKillBuffer     = 20.0;
input int    InpKeepAliveDays  = 50;
input double InpStartBalance   = 5000.0; // paper account start
input bool   InpEnableWiringTest = false;// enable the SMA wiring-test module (not a strategy)
input bool   InpEnableTestPressure = false; // TEST ONLY: H1 load generator, not a strategy
input string InpKeepAliveSymbol = "EURUSD";
input int    InpMaxQuoteAgeSec  = 300;
input int    InpMaxSignalLateMin = 60;   // after a disconnect/restart, drop signals older than this past their bar close (D 0.12)   // no new entry on a symbol whose last quote is older than this (D 0.12)

CTRZRiskEngine  Eng;
CTRZPaperBroker *Brk;
CTRZStrategy   *Mods[];
datetime        LastBar[];   // per module*symbol
string          ModSym[];    // "m|sym"
string          Acted[];     // signal ids already decided (taken or refused); persisted append-only (D, 0.11)
bool IsActed(string id){ for(int i=ArraySize(Acted)-1;i>=0;i--) if(Acted[i]==id) return true; return false; }
void MarkActed(string id)
  {
   int n=ArraySize(Acted); ArrayResize(Acted,n+1); Acted[n]=id;
   int h=FileOpen("TRZ_PAPER\\acted.csv",FILE_READ|FILE_WRITE|FILE_TXT|FILE_ANSI); if(h==INVALID_HANDLE) return;
   FileSeek(h,0,SEEK_END); FileWriteString(h,id+"\r\n"); FileClose(h);   // written BEFORE the fill: a crash can only miss a trade, never double it
  }
void LoadActed()
  {
   if(!FileIsExist("TRZ_PAPER\\acted.csv")) return;
   int h=FileOpen("TRZ_PAPER\\acted.csv",FILE_READ|FILE_TXT|FILE_ANSI); if(h==INVALID_HANDLE) return;
   while(!FileIsEnding(h)){ string id=FileReadString(h); if(id!=""){ int n=ArraySize(Acted); ArrayResize(Acted,n+1); Acted[n]=id; } }
   FileClose(h);
  }
bool WasOnline=true;
bool Online()
  {
   bool on=(bool)TerminalInfoInteger(TERMINAL_CONNECTED) || (bool)MQLInfoInteger(MQL_TESTER);
   if(on!=WasOnline){ Brk.Log(on?"RECONNECT":"DISCONNECT","","",0,0,0,0,on?"entries re-enabled":"entries blocked until reconnect"); WasOnline=on; }
   return on;
  }
bool QuoteFresh(string sym)
  {
   if(MQLInfoInteger(MQL_TESTER)) return true;
   datetime q=(datetime)SymbolInfoInteger(sym,SYMBOL_TIME);
   return q>0 && SymbolInfoDouble(sym,SYMBOL_BID)>0 && (TimeTradeServer()-q)<=InpMaxQuoteAgeSec;
  }
bool SymbolOpen(string sym){ for(int i=0;i<ArraySize(Eng.pos);i++) if(Eng.pos[i].symbol==sym) return true; return false; }

int OnInit()
  {
   if(!MQLInfoInteger(MQL_TESTER) && (TerminalInfoInteger(TERMINAL_TRADE_ALLOWED) || MQLInfoInteger(MQL_TRADE_ALLOWED)))
     { Print("TRZ_PaperShell: Algo Trading is ON. This shell is paper-only and the owner rule is to keep Algo Trading off. Refusing to start."); return INIT_FAILED; }
   Eng.L.risk_per_trade=InpRiskPerTrade; Eng.L.max_open=InpMaxOpen; Eng.L.max_open_risk=InpMaxOpenRisk;
   Eng.L.daily_buffer=InpDailyBuffer; Eng.L.floor_buffer=InpFloorBuffer; Eng.L.kill_buffer=InpKillBuffer; Eng.L.keepalive_days=InpKeepAliveDays;
   Eng.balance=InpStartBalance; Eng.day_start_balance=InpStartBalance;
   Brk=new CTRZPaperBroker(GetPointer(Eng));
   LoadState(); LoadActed();
   // register modules here (each is a separate include once validated)
   ArrayResize(Mods,2); Mods[0]=new CTRZWiringTest(InpEnableWiringTest); Mods[1]=new CTRZTestPressure(InpEnableTestPressure);
   for(int m=0;m<ArraySize(Mods);m++)
     { string s[]; int k=Mods[m].Symbols(s); for(int j=0;j<k;j++){ int n=ArraySize(ModSym); ArrayResize(ModSym,n+1); ArrayResize(LastBar,n+1); ModSym[n]=IntegerToString(m)+"|"+s[j]; LastBar[n]=0; SymbolSelect(s[j],true);} }
   EventSetTimer(30);
   Brk.Log("INIT","","",0,0,0,0,StringFormat("balance=%.2f modules=%d",Eng.balance,ArraySize(Mods)));
   return INIT_SUCCEEDED;
  }
void OnDeinit(const int r){ SaveState(); EventKillTimer(); for(int m=0;m<ArraySize(Mods);m++) delete Mods[m]; delete Brk; }
void OnTick(){ Step(); }
void OnTimer(){ Step(); }

void Step()
  {
   if(!MQLInfoInteger(MQL_TESTER) && (TerminalInfoInteger(TERMINAL_TRADE_ALLOWED) || MQLInfoInteger(MQL_TRADE_ALLOWED))) { Print("Algo Trading turned ON: paper shell stopping."); ExpertRemove(); return; }
   bool online=Online();
   Brk.Update();                       // skips symbols without a quote
   int a=Eng.Check();
   if((a&1)!=0){ Brk.FlattenAll("kill switch"); }
   if((a&4)!=0){ Brk.Log("WARN","","",0,0,0,0,"quick-strike ratio >= 25%"); }
   bool ka_open=false;   // derived from positions (restart-safe), not a separate flag
   for(int i=ArraySize(Eng.pos)-1;i>=0;i--) if(Eng.pos[i].module=="keepalive")
     { if(TimeTradeServer()-Eng.pos[i].opened>=120) Brk.Close(i,"keepalive done"); else ka_open=true; }
   if((a&2)!=0 && !ka_open && online && QuoteFresh(InpKeepAliveSymbol)){ KeepAlive(); }
   if(!online){ SaveState(); return; }   // disconnected: manage nothing new; state kept
   // new closed bars -> module signals -> risk engine -> paper fills
   for(int n=0;n<ArraySize(ModSym);n++)
     {
      string parts[]; StringSplit(ModSym[n],'|',parts); int m=(int)StringToInteger(parts[0]); string sym=parts[1];
      if(!Mods[m].Enabled()) continue;
      datetime t=iTime(sym,Mods[m].Timeframe(),1); if(t==0 || t==LastBar[n]) continue; LastBar[n]=t;
      for(int i=0;i<ArraySize(Eng.pos);i++) if(Eng.pos[i].symbol==sym && Eng.pos[i].module==Mods[m].Name()) Eng.pos[i].bars_held++;
      for(int i=ArraySize(Eng.pos)-1;i>=0;i--) if(Eng.pos[i].module==Mods[m].Name() && Eng.pos[i].max_hold_bars>0 && Eng.pos[i].bars_held>=Eng.pos[i].max_hold_bars && Eng.CanClose(i)) Brk.Close(i,"time exit");
      TRZSignal sig[]; Mods[m].OnBar(sym,sig);
      for(int k=0;k<ArraySize(sig);k++)
        {
         string sid=sig[k].module+"|"+sig[k].symbol+"|"+TimeToString(t,TIME_DATE|TIME_MINUTES);
         if(IsActed(sid)){ continue; }
         long late=(long)(TimeTradeServer()-(t+PeriodSeconds(Mods[m].Timeframe())));
         if(!MQLInfoInteger(MQL_TESTER) && late>InpMaxSignalLateMin*60){ MarkActed(sid); Brk.Log("SKIP",sig[k].symbol,sig[k].module,sig[k].side,0,sig[k].entry,0,StringFormat("signal %d min late",late/60)); continue; }                                   // restart re-reads the last closed bar: never act twice
         string why; double lots=0;
         if(!QuoteFresh(sig[k].symbol)) { Brk.Log("SKIP",sig[k].symbol,sig[k].module,sig[k].side,0,sig[k].entry,0,"stale quote"); continue; }  // not marked acted; missed unless the module re-signals
         if(SymbolOpen(sig[k].symbol)) why="symbol already open";
         else lots=Eng.CanEnter(sig[k].symbol,sig[k].entry,sig[k].stop,sig[k].risk,why);
         MarkActed(sid);                                                 // refused signals are not retried later at a worse price
         if(lots>0){ Brk.Open(sig[k].symbol,sig[k].side,lots,sig[k].stop,sig[k].target,sig[k].max_hold_bars,sig[k].module); SaveState(); }
         else Brk.Log("SKIP",sig[k].symbol,sig[k].module,sig[k].side,0,sig[k].entry,0,why);
        }
     }
   SaveState();
  }
void KeepAlive()
  {
   string why; string s=InpKeepAliveSymbol; double ask=SymbolInfoDouble(s,SYMBOL_ASK), pt=SymbolInfoDouble(s,SYMBOL_POINT);
   double lots=SymbolInfoDouble(s,SYMBOL_VOLUME_MIN); double stop=ask-500*pt;
   if(Eng.TimeBlocked(TimeGMT(),why)) return;
   Brk.Open(s,1,lots,stop,0,0,"keepalive");
  }
// ---- persistence (restart-safe) ----
// TEST COPY ONLY (tester speed): skip the disk write when the content would be identical to the last successful save.
string TestLastKey="";
string StateKey()
  {
   string k=StringFormat("%.10g,%.10g,%I64d,%d,%d,%d,%I64d,%I64d,%s,%I64d",Eng.balance,Eng.day_start_balance,(long)Eng.day,Eng.closed,Eng.quick,Eng.trading_days,(long)Eng.last_trade,(long)Eng.last_tday,Eng.halted,Brk.next_id);
   for(int i=0;i<ArraySize(Eng.pos);i++) k+=StringFormat(";%I64d,%.10g,%.10g,%d",Eng.pos[i].id,Eng.pos[i].lots,Eng.pos[i].stop,Eng.pos[i].bars_held);
   return k;
  }
void SaveState()
  {
   string key=StateKey(); if(MQLInfoInteger(MQL_TESTER) && key==TestLastKey) return;   // TEST COPY ONLY
   int h=FileOpen("TRZ_PAPER\\state.tmp",FILE_WRITE|FILE_CSV|FILE_ANSI,','); if(h==INVALID_HANDLE) return;   // atomic: write tmp, then move
   FileWrite(h,Eng.balance,Eng.day_start_balance,(long)Eng.day,Eng.closed,Eng.quick,Eng.trading_days,(long)Eng.last_trade,(long)Eng.last_tday,Eng.halted,Brk.next_id);
   for(int i=0;i<ArraySize(Eng.pos);i++){ TRZPos p=Eng.pos[i]; FileWrite(h,p.id,p.symbol,p.side,p.lots,p.entry,p.stop,p.target,(long)p.opened,p.module,p.max_hold_bars,p.bars_held); }
   FileClose(h);
   if(FileIsExist("TRZ_PAPER\\state.csv")) FileCopy("TRZ_PAPER\\state.csv",0,"TRZ_PAPER\\state.bak",FILE_REWRITE);
   if(!FileMove("TRZ_PAPER\\state.tmp",0,"TRZ_PAPER\\state.csv",FILE_REWRITE)) Print("TRZ: state save failed ",GetLastError());
   else TestLastKey=key;   // TEST COPY ONLY
  }
void LoadState()
  {
   if(!FileIsExist("TRZ_PAPER\\state.csv")) return;
   int h=FileOpen("TRZ_PAPER\\state.csv",FILE_READ|FILE_CSV|FILE_ANSI,','); if(h==INVALID_HANDLE) return;
   Eng.balance=FileReadNumber(h); Eng.day_start_balance=FileReadNumber(h); Eng.day=(datetime)(long)FileReadNumber(h);
   Eng.closed=(int)FileReadNumber(h); Eng.quick=(int)FileReadNumber(h); Eng.trading_days=(int)FileReadNumber(h);
   Eng.last_trade=(datetime)(long)FileReadNumber(h); Eng.last_tday=(datetime)(long)FileReadNumber(h); Eng.halted=FileReadString(h); Brk.next_id=(long)FileReadNumber(h);
   while(!FileIsEnding(h))
     {
      TRZPos p; p.id=(long)FileReadNumber(h); if(FileIsEnding(h) && p.id==0) break;
      p.symbol=FileReadString(h); p.side=(int)FileReadNumber(h); p.lots=FileReadNumber(h); p.entry=FileReadNumber(h); p.stop=FileReadNumber(h);
      p.target=FileReadNumber(h); p.opened=(datetime)(long)FileReadNumber(h); p.module=FileReadString(h); p.max_hold_bars=(int)FileReadNumber(h); p.bars_held=(int)FileReadNumber(h);
      int n=ArraySize(Eng.pos); ArrayResize(Eng.pos,n+1); Eng.pos[n]=p;
     }
   FileClose(h);
  }
