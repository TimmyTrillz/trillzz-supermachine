//+------------------------------------------------------------------+
//| TRZ Strategy.mqh - plug-in strategy module interface              |
//+------------------------------------------------------------------+
#property strict
#ifndef TRZ_STRATEGY_MQH
#define TRZ_STRATEGY_MQH
struct TRZSignal
  {
   string symbol; int side; double entry; double stop; double target; int max_hold_bars; double risk; string module;
  };
class CTRZStrategy
  {
public:
   virtual string Name(void) { return "base"; }
   virtual ENUM_TIMEFRAMES Timeframe(void) { return PERIOD_D1; }
   virtual int    Symbols(string &syms[]) { ArrayResize(syms,0); return 0; }
   // called once per new closed bar of Timeframe() on each symbol; append signals to out[]
   virtual void   OnBar(string sym, TRZSignal &out[]) {}
   virtual bool   Enabled(void) { return false; }
  };
// Example wiring module (NOT a strategy): 20/50 SMA cross on EURUSD D1, disabled by default.
class CTRZWiringTest : public CTRZStrategy
  {
public:
   bool on;
   CTRZWiringTest(bool enable=false){ on=enable; }
   virtual string Name(void) { return "wiring_test"; }
   virtual bool   Enabled(void) { return on; }
   virtual int    Symbols(string &syms[]) { ArrayResize(syms,1); syms[0]="EURUSD"; return 1; }
   virtual void   OnBar(string sym, TRZSignal &out[])
     {
      double c[]; ArraySetAsSeries(c,true); if(CopyClose(sym,PERIOD_D1,1,60,c)<60) return;
      double f0=0,s0=0,f1=0,s1=0; for(int i=0;i<20;i++){ f0+=c[i]; f1+=c[i+1]; } for(int i=0;i<50;i++){ s0+=c[i]; s1+=c[i+1]; }
      f0/=20; f1/=20; s0/=50; s1/=50; int side=0;
      if(f0>s0 && f1<=s1) side=1; if(f0<s0 && f1>=s1) side=-1; if(side==0) return;
      double atr[]; int h=iATR(sym,PERIOD_D1,14); ArraySetAsSeries(atr,true); if(CopyBuffer(h,0,1,1,atr)<1) return;
      double px=side>0?SymbolInfoDouble(sym,SYMBOL_ASK):SymbolInfoDouble(sym,SYMBOL_BID);
      int n=ArraySize(out); ArrayResize(out,n+1);
      out[n].symbol=sym; out[n].side=side; out[n].entry=px; out[n].stop=px-side*2*atr[0]; out[n].target=0; out[n].max_hold_bars=10; out[n].risk=0; out[n].module=Name();
     }
  };
#endif
