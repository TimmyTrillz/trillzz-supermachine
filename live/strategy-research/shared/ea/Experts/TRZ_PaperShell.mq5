//+------------------------------------------------------------------+
//| TRZ_PaperShell.mq5 - multi-strategy EA shell, PAPER ONLY.         |
//| Places no orders: every fill is simulated by CTRZPaperBroker and  |
//| logged to MQL5\Files\TRZ_PAPER\. Safe to attach on a demo chart;  |
//| it refuses to run if Algo Trading is enabled (owner rule).        |
//+------------------------------------------------------------------+
#property strict
#property version "0.19"
#include <TRZ/RiskEngine.mqh>
#include <TRZ/Strategy.mqh>
#include <TRZ/PaperBroker.mqh>

input double InpRiskPerTrade   = 25.0;   // $ risk per trade
input int    InpMaxOpen        = 2;
input double InpMaxOpenRisk    = 75.0;
input double InpDailyBuffer    = 40.0;
input double InpFloorBuffer    = 50.0;
input double InpKillBuffer     = 20.0;
input int    InpKeepAliveDays  = 50;
input double InpStartBalance   = 5000.0; // paper account start
input bool   InpEnableWiringTest = false;// enable the SMA wiring-test module (not a strategy)
input string InpKeepAliveSymbol = "EURUSD";
input int    InpMaxQuoteAgeSec  = 300;
input int    InpMaxSignalLateMin = 60;
input int    InpMaxPendingHours  = 6;    // D 0.13: a signal refused only by a time window (rollover/weekend/Friday) waits up to this long
input double InpMinRisk          = 10.0;
input double InpMaxCcyRisk       = 75.0;   // D 0.14: |net $ stop-risk per currency| across positions (correlated exposure)
input double InpMaxNotional      = 50000;  // D 0.14: gross notional cap, USD
input double InpMaxSpreadPips    = 3.0;    // D 0.14: fail closed above this live spread
input double InpCommissionSide   = 7.0;    // $ per lot per side; set <0 if unknown -> every entry fails closed  // D 0.13: below this room above floor+buffer the account is FROZEN (alert, no strategy entries)   // after a disconnect/restart, drop signals older than this past their bar close (D 0.12)   // no new entry on a symbol whose last quote is older than this (D 0.12)

CTRZRiskEngine  Eng;
CTRZPaperBroker *Brk;
CTRZStrategy   *Mods[];
datetime        LastBar[];   // per module*symbol
string          ModSym[];    // "m|sym"
string          Acted[];     // signal ids already decided (taken or refused); persisted append-only (D, 0.11)
bool IsActed(string id){ for(int i=ArraySize(Acted)-1;i>=0;i--) if(Acted[i]==id) return true; return false; }
bool ActedWriteFailed=false;   // D 0.16: acted.csv could not be written -> halt (a restart could act twice)
bool MarkActed(string id)
  {
   int n=ArraySize(Acted); ArrayResize(Acted,n+1); Acted[n]=id;
   for(int tries=0;tries<3;tries++)
     {
      int h=FileOpen("TRZ_PAPER\\acted.csv",FILE_READ|FILE_WRITE|FILE_TXT|FILE_ANSI|FILE_SHARE_READ);
      if(h!=INVALID_HANDLE)
        {
         FileSeek(h,0,SEEK_END); uint w=FileWriteString(h,id+"\r\n"); FileFlush(h); FileClose(h);   // written BEFORE the fill: a crash can only miss a trade, never double it
         if(w>0) return true;
        }
      Sleep(50);
     }
   ActedWriteFailed=true; Eng.halted="acted.csv write failed";
   Alert("TRZ HALTED: could not record signal id "+id+" in acted.csv (error "+IntegerToString(GetLastError())+"). Entries stopped.");
   return false;
  }
void LoadActed()
  {
   ArrayResize(Acted,0);
   if(!FileIsExist("TRZ_PAPER\\acted.csv")) return;
   int h=INVALID_HANDLE; for(int t=0;t<3 && h==INVALID_HANDLE;t++){ h=FileOpen("TRZ_PAPER\\acted.csv",FILE_READ|FILE_TXT|FILE_ANSI|FILE_SHARE_READ); if(h==INVALID_HANDLE) Sleep(50); }
   if(h==INVALID_HANDLE){ ActedWriteFailed=true; Eng.halted="acted.csv write failed"; Alert("TRZ HALTED: acted.csv exists but cannot be opened (error "+IntegerToString(GetLastError())+"). Entries stopped."); return; }   // D 0.17
   while(!FileIsEnding(h)){ string id=FileReadString(h); if(id!=""){ int n=ArraySize(Acted); ArrayResize(Acted,n+1); Acted[n]=id; } }
   FileClose(h);
  }
// ---- D 0.13: pending queue for signals refused only by a time window (D1 bars close at server midnight = rollover block)
TRZSignal PendSig[]; string PendId[]; datetime PendExp[];
void SavePending()   // D 0.15: queue survives a restart (A13 audit: in-memory queue was lost)
  {
   int h=FileOpen("TRZ_PAPER\\pending.tmp",FILE_WRITE|FILE_CSV|FILE_ANSI,','); if(h==INVALID_HANDLE){ Print("TRZ: pending save failed ",GetLastError()); return; }
   for(int i=0;i<ArraySize(PendId);i++) FileWrite(h,PendId[i],PendSig[i].symbol,PendSig[i].side,PendSig[i].entry,PendSig[i].stop,PendSig[i].target,PendSig[i].max_hold_bars,PendSig[i].risk,PendSig[i].module,(long)PendExp[i]);
   FileClose(h);
   if(!FileMove("TRZ_PAPER\\pending.tmp",0,"TRZ_PAPER\\pending.csv",FILE_REWRITE)) Print("TRZ: pending save failed ",GetLastError());
  }
void LoadPending()   // expired or already-acted entries are dropped by the normal queue loop in Step()
  {
   ArrayResize(PendSig,0); ArrayResize(PendId,0); ArrayResize(PendExp,0);
   if(!FileIsExist("TRZ_PAPER\\pending.csv")) return;
   int h=FileOpen("TRZ_PAPER\\pending.csv",FILE_READ|FILE_CSV|FILE_ANSI,','); if(h==INVALID_HANDLE) return;
   while(!FileIsEnding(h))
     {
      string id=FileReadString(h); if(id=="" || StringFind(id,"|")<0){ if(FileIsEnding(h)) break; continue; }
      TRZSignal g; g.symbol=FileReadString(h); g.side=(int)FileReadNumber(h); g.entry=FileReadNumber(h); g.stop=FileReadNumber(h); g.target=FileReadNumber(h);
      g.max_hold_bars=(int)FileReadNumber(h); g.risk=FileReadNumber(h); g.module=FileReadString(h); datetime ex=(datetime)(long)FileReadNumber(h);
      if(g.symbol=="" || (g.side!=1 && g.side!=-1) || g.stop<=0 || ex<=0) continue;
      int n=ArraySize(PendId); ArrayResize(PendSig,n+1); ArrayResize(PendId,n+1); ArrayResize(PendExp,n+1); PendSig[n]=g; PendId[n]=id; PendExp[n]=ex;
     }
   FileClose(h);
  }
void AddPending(const TRZSignal &s, string id){ int n=ArraySize(PendId); ArrayResize(PendSig,n+1); ArrayResize(PendId,n+1); ArrayResize(PendExp,n+1); PendSig[n]=s; PendId[n]=id; PendExp[n]=TimeTradeServer()+InpMaxPendingHours*3600; SavePending(); }
void DropPending(int i){ int n=ArraySize(PendId); for(int k=i;k<n-1;k++){ PendSig[k]=PendSig[k+1]; PendId[k]=PendId[k+1]; PendExp[k]=PendExp[k+1]; } ArrayResize(PendSig,n-1); ArrayResize(PendId,n-1); ArrayResize(PendExp,n-1); SavePending(); }
bool IsTimeWindow(string why){ return why=="rollover window" || why=="weekend" || why=="week-open block" || why=="Friday cutoff"; }
// ---- D 0.13: save only when state changed
string LastSig="";
string StateSig(){ string s=StringFormat("%.2f|%.2f|%d|%d|%d|%d|%d|%s|%s|%d",Eng.balance,Eng.day_start_balance,(long)Eng.day,Eng.closed,Eng.trading_days,(long)Eng.last_trade,Brk.next_id,Eng.halted,Eng.frozen,ArraySize(Eng.pos)); return s; }
void SaveIfChanged(){ string s=StateSig(); if(s!=LastSig){ SaveState(); LastSig=s; } }
string LastFrozen="";
void FrozenAlert(){ if((Eng.frozen!="")!=(LastFrozen!="")){   // D 0.19: alert on frozen/unfrozen change only, not on every balance change
  if(Eng.frozen!=""){ string m="TRZ FROZEN: "+Eng.frozen+". Strategy entries stopped; keep-alive only. Owner decision needed (stop the challenge or accept)."; Alert(m); Brk.Log("FROZEN","","",0,0,0,0,Eng.frozen);} else Brk.Log("UNFROZEN","","",0,0,0,0,"room restored"); LastFrozen=Eng.frozen; } }
// D 0.13: executable entry price for sizing (fills happen at ask/bid +- slippage, not at the bar close)
double ExecPrice(string sym,int side){ double pt=SymbolInfoDouble(sym,SYMBOL_POINT); return (side>0?SymbolInfoDouble(sym,SYMBOL_ASK):SymbolInfoDouble(sym,SYMBOL_BID))+side*Eng.L.slip_points*pt; }
int ModTF(string name){ for(int m=0;m<ArraySize(Mods);m++) if(Mods[m].Name()==name) return (int)Mods[m].Timeframe(); return -1; }
bool TryEnter(TRZSignal &s, string sid, bool from_queue)
  {
   string why; double lots=0;
   if(!QuoteFresh(s.symbol)){ Brk.Log("SKIP",s.symbol,s.module,s.side,0,s.entry,0,"stale quote"); return false; }
   double px=ExecPrice(s.symbol,s.side);
   if(s.side*(px-s.stop)<=0){ MarkActed(sid); Brk.Log("SKIP",s.symbol,s.module,s.side,0,px,0,"price already beyond stop"); return true; }
   if(SymbolOpen(s.symbol)) why="symbol already open";
   else lots=Eng.CanEnter(s.symbol,px,s.stop,s.risk,why,s.side);
   if(lots<=0 && IsTimeWindow(why) && !from_queue){ AddPending(s,sid); Brk.Log("PEND",s.symbol,s.module,s.side,0,px,0,why); return false; }
   if(lots<=0 && IsTimeWindow(why)) return false;          // still blocked: stay queued
   if(!MarkActed(sid)) return true;                        // decided; D 0.16: unrecorded id -> never fill
   if(lots>0){ Brk.Open(s.symbol,s.side,lots,s.stop,s.target,s.max_hold_bars,s.module); SaveState(); }
   else Brk.Log("SKIP",s.symbol,s.module,s.side,0,px,0,why);
   FrozenAlert();
   return true;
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
   Eng.L.min_risk=InpMinRisk; Eng.L.max_ccy_risk=InpMaxCcyRisk; Eng.L.max_notional=InpMaxNotional; Eng.L.max_spread_pips=InpMaxSpreadPips; Eng.L.commission_side=InpCommissionSide;
   Eng.balance=InpStartBalance; Eng.day_start_balance=InpStartBalance;
   Brk=new CTRZPaperBroker(GetPointer(Eng));
   LoadState(); LoadActed(); LoadPending();
   // register modules here (each is a separate include once validated)
   ArrayResize(Mods,1); Mods[0]=new CTRZWiringTest(InpEnableWiringTest);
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
   for(int i=ArraySize(Eng.pos)-1;i>=0;i--)
     {
      int tf=ModTF(Eng.pos[i].module); if(tf<0 || Eng.pos[i].max_hold_bars<=0) continue;
      int held=iBarShift(Eng.pos[i].symbol,(ENUM_TIMEFRAMES)tf,Eng.pos[i].opened,false);   // closed bars since the entry bar
      if(held>=0) Eng.pos[i].bars_held=held;
      if(held>=Eng.pos[i].max_hold_bars && Eng.CanClose(i)) Brk.Close(i,"time exit");
     }
   bool ka_open=false;   // derived from positions (restart-safe), not a separate flag
   for(int i=ArraySize(Eng.pos)-1;i>=0;i--) if(Eng.pos[i].module=="keepalive")
     { if(TimeTradeServer()-Eng.pos[i].opened>=120) Brk.Close(i,"keepalive done"); else ka_open=true; }
   if((a&2)!=0 && !ka_open && online && QuoteFresh(InpKeepAliveSymbol)){ KeepAlive(); }
   if(!online){ SaveIfChanged(); return; }
   if(StateBad || ActedWriteFailed){ SaveIfChanged(); return; }   // D 0.17: closes still saved (SaveState refuses only if StateBad)   // D 0.16: halted on persistence failure: leave signals, queue and files untouched
   for(int i=ArraySize(PendId)-1;i>=0;i--)
     {
      if(IsActed(PendId[i])){ DropPending(i); continue; }
      if(ActedWriteFailed) break;
      if(TimeTradeServer()>PendExp[i]){ if(!MarkActed(PendId[i])) break; Brk.Log("SKIP",PendSig[i].symbol,PendSig[i].module,PendSig[i].side,0,0,0,"pending expired"); DropPending(i); continue; }
      if(TryEnter(PendSig[i],PendId[i],true)) DropPending(i);
     }
   FrozenAlert();
   // new closed bars -> module signals -> risk engine -> paper fills
   for(int n=0;n<ArraySize(ModSym);n++)
     {
      string parts[]; StringSplit(ModSym[n],'|',parts); int m=(int)StringToInteger(parts[0]); string sym=parts[1];
      if(!Mods[m].Enabled()) continue;
      datetime t=iTime(sym,Mods[m].Timeframe(),1); if(t==0 || t==LastBar[n]) continue; LastBar[n]=t;
      TRZSignal sig[]; Mods[m].OnBar(sym,sig);
      for(int k=0;k<ArraySize(sig);k++)
        {
         string sid=sig[k].module+"|"+sig[k].symbol+"|"+TimeToString(t,TIME_DATE|TIME_MINUTES);
         if(ActedWriteFailed) break;
         if(IsActed(sid)){ continue; }
         long late=(long)(TimeTradeServer()-(t+PeriodSeconds(Mods[m].Timeframe())));
         if(!MQLInfoInteger(MQL_TESTER) && late>InpMaxSignalLateMin*60){ if(!MarkActed(sid)) break; Brk.Log("SKIP",sig[k].symbol,sig[k].module,sig[k].side,0,sig[k].entry,0,StringFormat("signal %d min late",late/60)); continue; }                                   // restart re-reads the last closed bar: never act twice
         bool queued=false; for(int q=0;q<ArraySize(PendId);q++) if(PendId[q]==sid) queued=true;
         if(!queued) TryEnter(sig[k],sid,false);
        }
     }
   SaveIfChanged();
  }
void KeepAlive()
  {
   string why; string s=InpKeepAliveSymbol; double ask=SymbolInfoDouble(s,SYMBOL_ASK), pt=SymbolInfoDouble(s,SYMBOL_POINT);
   double lots=SymbolInfoDouble(s,SYMBOL_VOLUME_MIN); double stop=ask-500*pt;
   if(Eng.TimeBlocked(TimeGMT(),why)) return;
   if(Eng.FailClosed(s,why)){ Brk.Log("SKIP",s,"keepalive",1,lots,ask,0,why); return; }   // D 0.14
   Brk.Open(s,1,lots,stop,0,0,"keepalive");
  }
// ---- persistence (restart-safe) ----
bool StateBad=false;   // D 0.15: set when no valid state could be loaded; entries halted, files left untouched for the owner
void SaveState()
  {
   if(StateBad) return;   // D 0.15: never overwrite an unreadable state with defaults
   int h=FileOpen("TRZ_PAPER\\state.tmp",FILE_WRITE|FILE_CSV|FILE_ANSI,','); if(h==INVALID_HANDLE) return;   // atomic: write tmp, then move
   FileWrite(h,Eng.balance,Eng.day_start_balance,(long)Eng.day,Eng.closed,Eng.quick,Eng.trading_days,(long)Eng.last_trade,(long)Eng.last_tday,Eng.halted,Brk.next_id);
   for(int i=0;i<ArraySize(Eng.pos);i++){ TRZPos p=Eng.pos[i]; FileWrite(h,p.id,p.symbol,p.side,p.lots,p.entry,p.stop,p.target,(long)p.opened,p.module,p.max_hold_bars,p.bars_held); }
   FileClose(h);
   if(FileIsExist("TRZ_PAPER\\state.csv")) FileCopy("TRZ_PAPER\\state.csv",0,"TRZ_PAPER\\state.bak",FILE_REWRITE);
   if(!FileMove("TRZ_PAPER\\state.tmp",0,"TRZ_PAPER\\state.csv",FILE_REWRITE)) Print("TRZ: state save failed ",GetLastError());
  }
bool StateLocked=false;
bool ReadStateFile(string f)
  {
   if(!FileIsExist(f)) return false;
   int h=INVALID_HANDLE; for(int t=0;t<3 && h==INVALID_HANDLE;t++){ h=FileOpen(f,FILE_READ|FILE_CSV|FILE_ANSI|FILE_SHARE_READ,','); if(h==INVALID_HANDLE) Sleep(50); }
   if(h==INVALID_HANDLE){ StateLocked=true; return false; }   // D 0.17: exists but locked: never fall back to the older .bak
   double bal=FileReadNumber(h), ds=FileReadNumber(h); long dy=(long)FileReadNumber(h);
   int cl=(int)FileReadNumber(h), qk=(int)FileReadNumber(h), td=(int)FileReadNumber(h);
   long lt=(long)FileReadNumber(h), ltd=(long)FileReadNumber(h); string hl=FileReadString(h); long nid=(long)FileReadNumber(h);
   bool ok=(bal>Eng.L.floor_*0.5 && bal<1e6 && ds>Eng.L.floor_*0.5 && ds<1e6 && dy>=0 && cl>=0 && td>=0 && nid>=1);
   TRZPos tmp[]; ArrayResize(tmp,0);
   while(ok && !FileIsEnding(h))
     {
      TRZPos p; p.id=(long)FileReadNumber(h); if(FileIsEnding(h) && p.id==0) break;
      p.symbol=FileReadString(h); p.side=(int)FileReadNumber(h); p.lots=FileReadNumber(h); p.entry=FileReadNumber(h); p.stop=FileReadNumber(h);
      p.target=FileReadNumber(h); p.opened=(datetime)(long)FileReadNumber(h); p.module=FileReadString(h); p.max_hold_bars=(int)FileReadNumber(h); p.bars_held=(int)FileReadNumber(h);
      if(p.id<=0 || p.symbol=="" || (p.side!=1 && p.side!=-1) || p.lots<=0 || p.entry<=0 || p.stop<=0 || p.opened<=0){ ok=false; break; }
      int n=ArraySize(tmp); ArrayResize(tmp,n+1); tmp[n]=p;
     }
   FileClose(h);
   if(!ok) return false;
   Eng.balance=bal; Eng.day_start_balance=ds; Eng.day=(datetime)dy; Eng.closed=cl; Eng.quick=qk; Eng.trading_days=td;
   Eng.last_trade=(datetime)lt; Eng.last_tday=(datetime)ltd; Eng.halted=hl; Brk.next_id=nid;
   ArrayResize(Eng.pos,ArraySize(tmp)); for(int k=0;k<ArraySize(tmp);k++) Eng.pos[k]=tmp[k];
   return true;
  }
void LoadState()
  {
   StateBad=false;
   bool hasState=FileIsExist("TRZ_PAPER\\state.csv"), hasBak=FileIsExist("TRZ_PAPER\\state.bak");
   bool hasActed=false;
   if(FileIsExist("TRZ_PAPER\\acted.csv")){ int h=FileOpen("TRZ_PAPER\\acted.csv",FILE_READ|FILE_TXT|FILE_ANSI); if(h!=INVALID_HANDLE){ while(!FileIsEnding(h)) if(FileReadString(h)!=""){ hasActed=true; break; } FileClose(h); } }
   if(!hasState && !hasBak && !hasActed) return;                 // genuine first start
   StateLocked=false;
   if(ReadStateFile("TRZ_PAPER\\state.csv")){ if(Eng.halted=="acted.csv write failed") ActedWriteFailed=true; return; }   // D 0.17: halt kind survives restart
   if(StateLocked){ StateBad=true; Eng.halted="state locked"; Alert("TRZ HALTED: state.csv exists but cannot be opened. Entries stopped; restart when the file is free."); return; }
   if(ReadStateFile("TRZ_PAPER\\state.bak")){ FileMove("TRZ_PAPER\\state.csv",0,"TRZ_PAPER\\state.bad_"+IntegerToString((long)TimeLocal()),FILE_REWRITE); Print("TRZ: state.csv unreadable, recovered from state.bak"); Alert("TRZ: state.csv unreadable, recovered from state.bak (check the last trade before it)."); return; }
   StateBad=true; Eng.halted="state unreadable";
   Alert("TRZ HALTED: no valid state.csv/state.bak but this EA has history (acted.csv). Entries stopped; files left untouched. Owner must restore state.");
  }
