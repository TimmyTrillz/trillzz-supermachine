//+------------------------------------------------------------------+
//| TRZ_TickSpreadExport.mq5  (Search A, 2026-12-12)                  |
//| READ ONLY: exports bid/ask ticks for FX symbols to measure        |
//| spreads and short-horizon slippage by session.                     |
//| No trading functions. Refuses any start before 2026.12.14 server  |
//| time: 2025-01-01..2026-12-13 is the sealed research holdout.      |
//+------------------------------------------------------------------+
#property script_show_inputs
#property version "1.0"
input string   Symbols   = "EURUSD,GBPUSD,AUDUSD,NZDUSD,USDJPY,USDCAD,USDCHF,EURGBP,EURJPY,GBPJPY,AUDJPY,EURAUD,EURCHF,CADJPY,AUDNZD,GBPAUD,GBPCAD,GBPNZD";
input datetime StartTime = D'2026.12.14 00:00';
input datetime EndTime   = D'2026.12.21 00:00';
void OnStart()
  {
   datetime floor_t=D'2026.12.14 00:00';
   if(StartTime<floor_t){ Print("REFUSED: start before 2026.12.14 (sealed holdout)"); return; }
   string list[]; int n=StringSplit(Symbols,',',list);
   FolderCreate("TRZ_TICKS");
   for(int k=0;k<n;k++)
     {
      string s=list[k]; StringTrimLeft(s); StringTrimRight(s);
      if(!SymbolSelect(s,true)){ Print("no symbol ",s); continue; }
      MqlTick t[]; long a=(long)StartTime*1000, b=(long)EndTime*1000;
      int got=CopyTicksRange(s,t,COPY_TICKS_INFO,a,b);
      if(got<=0){ Print(s," no ticks err ",GetLastError()); continue; }
      string fn=StringFormat("TRZ_TICKS\\%s_%s_%s.csv",s,TimeToString(StartTime,TIME_DATE),TimeToString(EndTime,TIME_DATE));
      StringReplace(fn,".","");StringReplace(fn,"csv",".csv");
      int h=FileOpen(fn,FILE_WRITE|FILE_CSV|FILE_ANSI,',');
      if(h==INVALID_HANDLE){ Print("open fail ",fn); continue; }
      FileWrite(h,"time_msc_server","bid","ask");
      int dg=(int)SymbolInfoInteger(s,SYMBOL_DIGITS);
      for(int i=0;i<got;i++) if(t[i].time_msc>=(long)floor_t*1000)
         FileWrite(h,IntegerToString(t[i].time_msc),DoubleToString(t[i].bid,dg),DoubleToString(t[i].ask,dg));
      FileClose(h); PrintFormat("%s %d ticks -> %s",s,got,fn);
     }
  }
