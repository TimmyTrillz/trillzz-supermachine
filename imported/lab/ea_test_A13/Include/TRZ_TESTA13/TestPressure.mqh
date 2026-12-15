//+------------------------------------------------------------------+
//| TEST ONLY - NOT A STRATEGY. Throwaway load generator: one signal  |
//| per closed H1 bar on 3 pairs, side alternating by bar hour so it  |
//| is identical after a restart. 20-pip stop, 3-bar hold, no target. |
//+------------------------------------------------------------------+
#property strict
#ifndef TRZ_TESTPRESSURE_MQH
#define TRZ_TESTPRESSURE_MQH
#include <TRZ_TESTA13/Strategy.mqh>
class CTRZTestPressure : public CTRZStrategy
  {
public:
   bool on;
   CTRZTestPressure(bool enable=false){ on=enable; }
   virtual string Name(void) { return "TEST_pressure"; }
   virtual ENUM_TIMEFRAMES Timeframe(void) { return PERIOD_H1; }
   virtual bool   Enabled(void) { return on; }
   virtual int    Symbols(string &syms[]) { ArrayResize(syms,3); syms[0]="EURUSD"; syms[1]="GBPUSD"; syms[2]="USDJPY"; return 3; }
   virtual void   OnBar(string sym, TRZSignal &out[])
     {
      datetime t=iTime(sym,PERIOD_H1,1); if(t==0) return;
      int side=(((long)t/3600)%2==0)?1:-1;
      double px=side>0?SymbolInfoDouble(sym,SYMBOL_ASK):SymbolInfoDouble(sym,SYMBOL_BID); if(px<=0) return;
      int dg=(int)SymbolInfoInteger(sym,SYMBOL_DIGITS); double pip=SymbolInfoDouble(sym,SYMBOL_POINT)*((dg==3||dg==5)?10:1);
      int n=ArraySize(out); ArrayResize(out,n+1);
      out[n].symbol=sym; out[n].side=side; out[n].entry=px; out[n].stop=px-side*20*pip; out[n].target=0; out[n].max_hold_bars=3; out[n].risk=0; out[n].module=Name();
     }
  };
#endif
