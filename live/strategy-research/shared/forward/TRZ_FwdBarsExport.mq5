//+------------------------------------------------------------------+
//| TRZ_FwdBarsExport.mq5 (Search A, 2026-12-12) READ ONLY            |
//| Exports M15 bars (same columns as the historical exports) and     |
//| HIGH-importance economic calendar events for the forward tracker.|
//| Bars before 2026.12.14 are indicator warm-up only (AMENDMENT_6):  |
//| the runner never scores them. No trading functions.               |
//+------------------------------------------------------------------+
#property script_show_inputs
#property version "1.0"
input string   Symbols   = "EURUSD,GBPUSD,AUDUSD,NZDUSD,USDJPY,USDCAD,USDCHF,EURGBP,EURJPY,GBPJPY,AUDJPY,EURAUD,EURCHF,CADJPY,AUDNZD,GBPAUD,GBPCAD,GBPNZD,US500";
input datetime WarmupFrom = D'2025.06.01 00:00';   // C22 needs ~320 US500 trading days of history
void OnStart()
  {
   datetime to=TimeCurrent(); string list[]; int n=StringSplit(Symbols,',',list); FolderCreate("TRZ_FWD");
   for(int k=0;k<n;k++)
     {
      string s=list[k]; StringTrimLeft(s); StringTrimRight(s); if(!SymbolSelect(s,true)){Print("no symbol ",s);continue;}
      MqlRates r[]; int got=CopyRates(s,PERIOD_M15,WarmupFrom,to,r);
      if(got<=0){PrintFormat("%s no bars err %d",s,GetLastError());continue;}
      int h=FileOpen("TRZ_FWD\\"+s+"_M15_FWD.csv",FILE_WRITE|FILE_CSV|FILE_ANSI,',');
      FileWrite(h,"server_time","open","high","low","close","tick_volume","spread_points","real_volume");
      int dg=(int)SymbolInfoInteger(s,SYMBOL_DIGITS);
      for(int i=0;i<got;i++) FileWrite(h,TimeToString(r[i].time,TIME_DATE|TIME_MINUTES),DoubleToString(r[i].open,dg),DoubleToString(r[i].high,dg),
                                      DoubleToString(r[i].low,dg),DoubleToString(r[i].close,dg),IntegerToString(r[i].tick_volume),IntegerToString(r[i].spread),IntegerToString(r[i].real_volume));
      FileClose(h); PrintFormat("%s %d bars",s,got);
     }
   string cur[]={"USD","EUR","GBP","JPY","AUD","NZD","CAD","CHF"};
   int h=FileOpen("TRZ_FWD\\CALENDAR_HIGH.csv",FILE_WRITE|FILE_CSV|FILE_ANSI,',');
   FileWrite(h,"server_time","currency","event_id","event_name","actual","previous","forecast");
   for(int c=0;c<ArraySize(cur);c++)
     {
      MqlCalendarValue v[]; if(CalendarValueHistory(v,WarmupFrom,to,NULL,cur[c])<=0) continue;
      for(int i=0;i<ArraySize(v);i++)
        {
         MqlCalendarEvent e; if(!CalendarEventById(v[i].event_id,e)) continue;
         if(e.importance!=CALENDAR_IMPORTANCE_HIGH) continue;
         FileWrite(h,TimeToString(v[i].time,TIME_DATE|TIME_MINUTES),cur[c],IntegerToString((long)e.id),e.name,
                   v[i].HasActualValue()?DoubleToString(v[i].GetActualValue(),4):"",v[i].HasPreviousValue()?DoubleToString(v[i].GetPreviousValue(),4):"",
                   v[i].HasForecastValue()?DoubleToString(v[i].GetForecastValue(),4):"");
        }
     }
   FileClose(h); Print("calendar done");
  }
