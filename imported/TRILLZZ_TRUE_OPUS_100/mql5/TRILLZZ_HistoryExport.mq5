//+------------------------------------------------------------------+
//| TRILLZZ_HistoryExport.mq5  v2  (Script, READ-ONLY)                 |
//| Guarded full export of M15 bars (bid OHLC + bar spread field) for  |
//| the four research symbols, 2010..2024, in YEARLY CHUNKS.           |
//| HARD CUTOFF 2024-12-31 23:59:59 server time: later bars are never  |
//| requested and never written. Resumable: an existing chunk file is |
//| skipped. Places NO orders. Run only after the pilot passes.        |
//| Output: MQL5\Files\TRILLZZ_OPUS\hist\<SYM>_M15_<YEAR>.csv           |
//+------------------------------------------------------------------+
#property copyright "TRILLZZ research (read-only tooling)"
#property version   "2.00"

input string InpSymbols = "AUDUSD,NZDUSD,EURUSD,GBPUSD";
input string InpSuffix  = "";

const datetime HARD_CUTOFF = D'2024.12.31 23:59:59';   // not an input: cannot be changed from the dialog

void OnStart()
  {
   if(AccountInfoInteger(ACCOUNT_TRADE_MODE)!=ACCOUNT_TRADE_MODE_DEMO) { Print("TRILLZZ_HistoryExport: NOT a demo account. Nothing exported."); return; }
   string server=AccountInfoString(ACCOUNT_SERVER);
   string list[]; int n=StringSplit(InpSymbols,',',list);
   int lh=FileOpen("TRILLZZ_OPUS\\hist\\export_log.csv",FILE_READ|FILE_WRITE|FILE_TXT|FILE_ANSI);
   if(lh!=INVALID_HANDLE) { FileSeek(lh,0,SEEK_END); if(FileTell(lh)==0) FileWriteString(lh,"symbol,year,status,bars_written,bars_dropped_post_cutoff,first_time,last_time,server\r\n"); }
   for(int i=0;i<n;i++)
     {
      string base=list[i]; StringTrimLeft(base); StringTrimRight(base);
      string sym=base+InpSuffix;
      if(!SymbolSelect(sym,true)) { Print("symbol not available: ",sym); continue; }
      int dg=(int)SymbolInfoInteger(sym,SYMBOL_DIGITS);
      for(int y=2010;y<=2024;y++)
        {
         string fn=StringFormat("TRILLZZ_OPUS\\hist\\%s_M15_%04d.csv",base,y);
         if(FileIsExist(fn)) { Print(fn," exists - skipped (resume)"); continue; }
         datetime a=StringToTime(IntegerToString(y)+".01.01 00:00");
         datetime b=(y>=2024)?HARD_CUTOFF:StringToTime(IntegerToString(y+1)+".01.01 00:00")-1;
         MqlRates r[]; int got=-1;
         for(int k=0;k<60;k++) { got=CopyRates(sym,PERIOD_M15,a,b,r); if(got>0) break; Sleep(1000); }
         if(got<=0)
           {
            if(lh!=INVALID_HANDLE) FileWriteString(lh,StringFormat("%s,%d,NO_DATA,0,0,,,%s\r\n",base,y,server));
            continue;
           }
         int h=FileOpen(fn+".part",FILE_WRITE|FILE_TXT|FILE_ANSI);
         if(h==INVALID_HANDLE) { Print("cannot open ",fn); continue; }
         FileWriteString(h,"server_time,open,high,low,close,tick_volume,spread_points,real_volume\r\n");
         int w=0, dropped=0;
         for(int k=0;k<got;k++)
           {
            if(r[k].time>HARD_CUTOFF) { dropped++; continue; }          // defensive: never write post-cutoff bars
            FileWriteString(h,TimeToString(r[k].time,TIME_DATE|TIME_MINUTES)+","+DoubleToString(r[k].open,dg)+","+DoubleToString(r[k].high,dg)+","+
                            DoubleToString(r[k].low,dg)+","+DoubleToString(r[k].close,dg)+","+IntegerToString(r[k].tick_volume)+","+
                            IntegerToString(r[k].spread)+","+IntegerToString(r[k].real_volume)+"\r\n");
            w++;
           }
         FileClose(h);
         FileMove(fn+".part",0,fn,0);                                   // chunk becomes visible only when complete
         if(lh!=INVALID_HANDLE) FileWriteString(lh,StringFormat("%s,%d,OK,%d,%d,%s,%s,%s\r\n",base,y,w,dropped,TimeToString(r[0].time,TIME_DATE|TIME_MINUTES),
                                                               TimeToString(r[got-1].time>HARD_CUTOFF?HARD_CUTOFF:r[got-1].time,TIME_DATE|TIME_MINUTES),server));
         Print(base," ",y,": ",w," bars");
        }
     }
   if(lh!=INVALID_HANDLE) FileClose(lh);
   Print("TRILLZZ_HistoryExport v2 finished (cutoff 2024-12-31).");
  }
