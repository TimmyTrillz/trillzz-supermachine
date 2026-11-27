//+------------------------------------------------------------------+
//| TRILLZZ_HistoryAvailability.mq5  (Script, READ-ONLY, MEASURE ONLY) |
//| Measures what history the DEMO server actually provides for the    |
//| four research symbols, 2010-01-01 .. 2024-12-31 (hard cutoff).     |
//| Writes counts/first/last dates only (no prices) to                 |
//| MQL5\Files\TRILLZZ_OPUS\history_availability.csv                   |
//| Places NO orders. Every request is bounded by HARD_CUTOFF.         |
//+------------------------------------------------------------------+
#property copyright "TRILLZZ research (read-only tooling)"
#property version   "1.00"

input string InpSymbols = "AUDUSD,NZDUSD,EURUSD,GBPUSD";
input string InpSuffix  = "";

const datetime START_DATE  = D'2010.01.01 00:00:00';
const datetime HARD_CUTOFF = D'2024.12.31 23:59:59';

string TfName(const ENUM_TIMEFRAMES tf) { string s=EnumToString(tf); StringReplace(s,"PERIOD_",""); return s; }

int WaitBars(const string sym,const ENUM_TIMEFRAMES tf,const datetime a,const datetime b,bool &synced)
  {
   int n=-1; synced=false;
   for(int k=0;k<10;k++)
     {
      n=Bars(sym,tf,a,b);
      synced=(bool)SeriesInfoInteger(sym,tf,SERIES_SYNCHRONIZED);
      if(n>0 && synced) break;
      Sleep(500);
     }
   return n;
  }

datetime YearEnd(const int y)
  {
   if(y>=2024) return HARD_CUTOFF;
   return StringToTime(IntegerToString(y+1)+".01.01 00:00")-1;
  }

void OnStart()
  {
   if(AccountInfoInteger(ACCOUNT_TRADE_MODE)!=ACCOUNT_TRADE_MODE_DEMO) { Print("TRILLZZ_HistoryAvailability: NOT a demo account. Nothing done."); return; }
   string server=AccountInfoString(ACCOUNT_SERVER);
   double off=MathRound(((double)(TimeTradeServer()-TimeGMT()))/1800.0)/2.0;
   int h=FileOpen("TRILLZZ_OPUS\\history_availability.csv",FILE_WRITE|FILE_TXT|FILE_ANSI);
   if(h==INVALID_HANDLE) { Print("cannot open output"); return; }
   FileWriteString(h,"# server="+server+"; terminal_build="+IntegerToString(TerminalInfoInteger(TERMINAL_BUILD))+"; server_gmt_offset_now_h="+DoubleToString(off,1)+"; cutoff=2024-12-31 23:59:59 server time; measured_utc="+TimeToString(TimeGMT(),TIME_DATE|TIME_SECONDS)+"\r\n");
   FileWriteString(h,"symbol,kind,timeframe,year,count,first_time,last_time,synchronized,server_firstdate,terminal_firstdate,quotes_with_bid_and_ask,median_spread_points\r\n");
   ENUM_TIMEFRAMES tfs[4]={PERIOD_M1,PERIOD_M15,PERIOD_H1,PERIOD_D1};
   string list[]; int n=StringSplit(InpSymbols,',',list);
   for(int i=0;i<n;i++)
     {
      string base=list[i]; StringTrimLeft(base); StringTrimRight(base);
      string sym=base+InpSuffix;
      if(!SymbolSelect(sym,true)) { FileWriteString(h,base+",ERROR,,,,,,,,,,symbol not available\r\n"); continue; }
      for(int t=0;t<4;t++)
        {
         ENUM_TIMEFRAMES tf=tfs[t];
         Print("TRILLZZ_HistoryAvailability: ",base," ",TfName(tf)," ...");
         datetime sfirst=(datetime)SeriesInfoInteger(sym,tf,SERIES_SERVER_FIRSTDATE);
         datetime tfirst=(datetime)SeriesInfoInteger(sym,tf,SERIES_TERMINAL_FIRSTDATE);
         for(int y=2010;y<=2024;y++)
           {
            datetime a=StringToTime(IntegerToString(y)+".01.01 00:00"), b=YearEnd(y);
            bool synced=false;
            int cnt=WaitBars(sym,tf,a,b,synced);
            string f="", l="";
            if(cnt>0)
              {
               datetime tm[];
               int got=CopyTime(sym,tf,a,b,tm);
               if(got>0)
                 {
                  f=TimeToString(tm[0],TIME_DATE|TIME_MINUTES);
                  datetime last=tm[got-1];
                  if(last>HARD_CUTOFF) last=HARD_CUTOFF;          // never reported beyond the cutoff
                  l=TimeToString(last,TIME_DATE|TIME_MINUTES);
                  cnt=got;
                 }
              }
            FileWriteString(h,StringFormat("%s,BARS,%s,%d,%d,%s,%s,%s,%s,%s,,\r\n",base,TfName(tf),y,cnt,f,l,synced?"yes":"no",
                            TimeToString(sfirst,TIME_DATE),TimeToString(tfirst,TIME_DATE)));
           }
        }
      // tick-quote sample: one hour (12:00-13:00 server) on the second Tuesday of March of each year
      for(int y=2010;y<=2024;y++)
        {
         datetime d=StringToTime(IntegerToString(y)+".03.08 12:00");
         MqlDateTime md; TimeToStruct(d,md);
         while(md.day_of_week!=2) { d+=86400; TimeToStruct(d,md); }
         ulong from=(ulong)d*1000, to=(ulong)(d+3600)*1000;
         MqlTick tk[]; int got=-1;
         for(int k=0;k<5;k++) { got=CopyTicksRange(sym,tk,COPY_TICKS_ALL,from,to); if(got>=0) break; Sleep(1000); }
         int both=0; double sp[]; ArrayResize(sp,MathMax(got,0));
         for(int k=0;k<got;k++) if(tk[k].bid>0 && tk[k].ask>0) { sp[both]=(tk[k].ask-tk[k].bid)/SymbolInfoDouble(sym,SYMBOL_POINT); both++; }
         double med=0.0;
         if(both>0) { ArrayResize(sp,both); ArraySort(sp); med=sp[both/2]; }
         FileFlush(h);
         FileWriteString(h,StringFormat("%s,TICKS_1H_SAMPLE,,%d,%d,%s,,,,,%d,%.1f\r\n",base,y,got,TimeToString(d,TIME_DATE|TIME_MINUTES),both,med));
        }
     }
   FileClose(h);
   Print("TRILLZZ_HistoryAvailability finished: MQL5\\Files\\TRILLZZ_OPUS\\history_availability.csv");
  }
