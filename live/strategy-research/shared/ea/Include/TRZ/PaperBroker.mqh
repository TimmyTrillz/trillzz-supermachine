//+------------------------------------------------------------------+
//| TRZ PaperBroker.mqh - simulated fills only. Contains NO OrderSend |
//| or any CTrade call by design (CLAUDE.md / AGENTS.md: no orders).  |
//+------------------------------------------------------------------+
#property strict
#ifndef TRZ_PAPERBROKER_MQH
#define TRZ_PAPERBROKER_MQH
#include <TRZ/RiskEngine.mqh>

class CTRZPaperBroker
  {
public:
   CTRZRiskEngine *eng; double commission_per_lot_side; double slip_points; long next_id; string logfile;
   CTRZPaperBroker(CTRZRiskEngine *e){ eng=e; commission_per_lot_side=e.L.commission_side; slip_points=e.L.slip_points; next_id=1; logfile="TRZ_PAPER\\paper_log.csv"; }
   void Log(string ev, string sym, string module, int side, double lots, double price, double pnl, string note)
     {
      int h=FileOpen(logfile,FILE_READ|FILE_WRITE|FILE_CSV|FILE_ANSI|FILE_SHARE_READ,',');
      if(h==INVALID_HANDLE) return;
      if(FileSize(h)==0) FileWrite(h,"server_time","utc","event","symbol","module","side","lots","price","pnl","balance","equity","day_start","note");
      FileSeek(h,0,SEEK_END);
      FileWrite(h,TimeToString(TimeTradeServer(),TIME_DATE|TIME_SECONDS),TimeToString(TimeGMT(),TIME_DATE|TIME_SECONDS),ev,sym,module,side,
                DoubleToString(lots,2),DoubleToString(price,6),DoubleToString(pnl,2),DoubleToString(eng.balance,2),DoubleToString(eng.Equity(),2),
                DoubleToString(eng.day_start_balance,2),note);
      FileClose(h);
     }
   bool Open(string sym, int side, double lots, double stop, double target, int max_hold_bars, string module)
     {
      double pt=SymbolInfoDouble(sym,SYMBOL_POINT);
      double px=(side>0?SymbolInfoDouble(sym,SYMBOL_ASK):SymbolInfoDouble(sym,SYMBOL_BID))+side*slip_points*pt;
      TRZPos p; p.id=next_id++; p.symbol=sym; p.side=side; p.lots=lots; p.entry=px; p.stop=stop; p.target=target;
      p.opened=TimeTradeServer(); p.module=module; p.max_hold_bars=max_hold_bars; p.bars_held=0;
      eng.OnOpen(p); Log("OPEN",sym,module,side,lots,px,0,StringFormat("stop=%.6f target=%.6f",stop,target)); return true;
     }
   void Close(int i, string why)
     {
      if(i<0 || i>=ArraySize(eng.pos)) return;
      TRZPos p=eng.pos[i]; double pt=SymbolInfoDouble(p.symbol,SYMBOL_POINT);
      double px=(p.side>0?SymbolInfoDouble(p.symbol,SYMBOL_BID):SymbolInfoDouble(p.symbol,SYMBOL_ASK))-p.side*slip_points*pt;
      double cost=2*commission_per_lot_side*p.lots; double pnl=eng.OnClose(i,px,cost);
      Log("CLOSE",p.symbol,p.module,p.side,p.lots,px,pnl,why);
     }
   // stops/targets on every tick; returns number closed
   int Update(void)
     {
      int n=0;
      for(int i=ArraySize(eng.pos)-1;i>=0;i--)
        {
         TRZPos p=eng.pos[i]; double bid=SymbolInfoDouble(p.symbol,SYMBOL_BID), ask=SymbolInfoDouble(p.symbol,SYMBOL_ASK);
         if(bid<=0 || ask<=0) continue;                                   // no quote (disconnect/restart): never mark at 0 (D 0.12)
         double mark=p.side>0?bid:ask; bool hit_stop=(p.side>0? mark<=p.stop : mark>=p.stop);
         bool hit_tgt=(p.target>0 && (p.side>0? mark>=p.target : mark<=p.target));
         if(hit_stop || (hit_tgt && eng.CanClose(i))){   // D 0.19: a stop is broker-side and always fires; min hold applies to discretionary exits only
            Close(i,hit_stop?"stop":"target"); n++; }
        }
      return n;
     }
   void FlattenAll(string why) { for(int i=ArraySize(eng.pos)-1;i>=0;i--) Close(i,why); }
  };
#endif
