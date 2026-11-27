//+------------------------------------------------------------------+
//| TRILLZZ_HistoryPilot.mq5  (Script, READ-ONLY, SMALL SAMPLE)        |
//| Exports a small representative sample for validation:              |
//|  - M15 bars (bid OHLC + bar spread field) for 4 fixed months,      |
//|    chosen to overlap the authorised HistData samples;              |
//|  - one week of raw ticks (bid/ask) for EURUSD and AUDUSD.          |
//| All requests bounded and <= 2024-12-31. Places NO orders.          |
//| Output: MQL5\Files\TRILLZZ_OPUS\pilot\                              |
//+------------------------------------------------------------------+
#property copyright "TRILLZZ research (read-only tooling)"
#property version   "1.00"

input string InpSymbols = "AUDUSD,NZDUSD,EURUSD,GBPUSD";
input string InpSuffix  = "";

const datetime HARD_CUTOFF = D'2024.12.31 23:59:59';

void ExportMonth(const string base,const string sym,const int y,const int m)
  {
   datetime a=StringToTime(StringFormat("%04d.%02d.01 00:00",y,m));
   datetime b=StringToTime(StringFormat("%04d.%02d.01 00:00",(m==12?y+1:y),(m==12?1:m+1)))-1;
   if(b>HARD_CUTOFF) b=HARD_CUTOFF;
   MqlRates r[]; int got=-1;
   for(int k=0;k<40;k++) { got=CopyRates(sym,PERIOD_M15,a,b,r); if(got>0) break; Sleep(750); }
   string fn=StringFormat("TRILLZZ_OPUS\\pilot\\rates_%s_M15_%04d%02d.csv",base,y,m);
   int h=FileOpen(fn,FILE_WRITE|FILE_TXT|FILE_ANSI);
   if(h==INVALID_HANDLE) { Print("cannot open ",fn); return; }
   FileWriteString(h,"server_time,open,high,low,close,tick_volume,spread_points,real_volume\r\n");
   int w=0;
   for(int k=0;k<got;k++)
     {
      if(r[k].time>HARD_CUTOFF) continue;
      FileWriteString(h,TimeToString(r[k].time,TIME_DATE|TIME_MINUTES)+","+DoubleToString(r[k].open,(int)SymbolInfoInteger(sym,SYMBOL_DIGITS))+","+DoubleToString(r[k].high,(int)SymbolInfoInteger(sym,SYMBOL_DIGITS))+","+DoubleToString(r[k].low,(int)SymbolInfoInteger(sym,SYMBOL_DIGITS))+","+
                      DoubleToString(r[k].close,(int)SymbolInfoInteger(sym,SYMBOL_DIGITS))+","+IntegerToString(r[k].tick_volume)+","+IntegerToString(r[k].spread)+","+IntegerToString(r[k].real_volume)+"\r\n");
      w++;
     }
   FileClose(h);
   Print("pilot rates ",base," ",y,"-",m,": ",w," bars (CopyRates returned ",got,")");
  }

void ExportTicks(const string base,const string sym,const datetime a,const datetime b)
  {
   MqlTick tk[]; int got=-1;
   for(int k=0;k<60;k++) { got=CopyTicksRange(sym,tk,COPY_TICKS_ALL,(ulong)a*1000,(ulong)b*1000); if(got>=0) break; Sleep(1000); }
   string fn=StringFormat("TRILLZZ_OPUS\\pilot\\ticks_%s_%s.csv",base,TimeToString(a,TIME_DATE));
   StringReplace(fn,".","");  StringReplace(fn,"csv","")  ;  fn=fn+".csv";
   int h=FileOpen(fn,FILE_WRITE|FILE_TXT|FILE_ANSI);
   if(h==INVALID_HANDLE) { Print("cannot open ",fn); return; }
   FileWriteString(h,"time_msc_server,bid,ask,flags\r\n");
   int w=0;
   for(int k=0;k<got;k++)
     {
      if(tk[k].time>HARD_CUTOFF) continue;
      FileWriteString(h,StringFormat("%I64d,%.5f,%.5f,%u\r\n",tk[k].time_msc,tk[k].bid,tk[k].ask,tk[k].flags));
      w++;
     }
   FileClose(h);
   Print("pilot ticks ",base,": ",w," (CopyTicksRange returned ",got,")");
  }

void OnStart()
  {
   if(AccountInfoInteger(ACCOUNT_TRADE_MODE)!=ACCOUNT_TRADE_MODE_DEMO) { Print("TRILLZZ_HistoryPilot: NOT a demo account. Nothing exported."); return; }
   int months[4][2]={{2015,6},{2019,3},{2023,2},{2024,5}};
   string list[]; int n=StringSplit(InpSymbols,',',list);
   for(int i=0;i<n;i++)
     {
      string base=list[i]; StringTrimLeft(base); StringTrimRight(base);
      string sym=base+InpSuffix;
      if(!SymbolSelect(sym,true)) { Print("symbol not available: ",sym); continue; }
      for(int k=0;k<4;k++) ExportMonth(base,sym,months[k][0],months[k][1]);
      if(base=="EURUSD" || base=="AUDUSD" || base=="USDJPY" || base=="EURGBP") ExportTicks(base,sym,D'2024.05.13 00:00',D'2024.05.18 00:00');
     }
   Print("TRILLZZ_HistoryPilot finished: MQL5\\Files\\TRILLZZ_OPUS\\pilot\\");
  }
