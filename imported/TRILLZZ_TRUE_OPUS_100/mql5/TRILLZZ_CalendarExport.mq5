//+------------------------------------------------------------------+
//| TRILLZZ_CalendarExport.mq5  v1  (Script, READ-ONLY)                |
//| Exports HIGH-importance economic-calendar releases (actual,        |
//| forecast, previous) for USD EUR GBP JPY AUD NZD CAD CHF,           |
//| 2015-01-01 .. 2024-12-31 server time, in yearly chunks.            |
//| HARD CUTOFF 2024-12-31 23:59:59: later rows never requested/written|
//| Places NO orders, touches no chart, GlobalVariable or EA file.     |
//| Output: MQL5\Files\TRILLZZ_OPUS\calendar\calendar_2015_2024.csv    |
//|         MQL5\Files\TRILLZZ_OPUS\calendar\calendar_log.csv          |
//+------------------------------------------------------------------+
#property copyright "TRILLZZ research (read-only tooling)"
#property version   "1.00"

const datetime HARD_CUTOFF = D'2024.12.31 23:59:59';   // not an input: cannot be changed from the dialog
const string   CURRENCIES  = "USD,EUR,GBP,JPY,AUD,NZD,CAD,CHF";

string Num(const long v)
  {
   if(v==LONG_MIN) return("");                           // value not set
   return(DoubleToString((double)v/1000000.0,6));
  }

string Clean(string s)
  {
   StringReplace(s,","," ");
   StringReplace(s,"\"","'");
   return(s);
  }

void OnStart()
  {
   if(AccountInfoInteger(ACCOUNT_TRADE_MODE)!=ACCOUNT_TRADE_MODE_DEMO) { Print("TRILLZZ_CalendarExport: NOT a demo account. Nothing exported."); return; }
   string fn="TRILLZZ_OPUS\\calendar\\calendar_2015_2024.csv";
   if(FileIsExist(fn)) { Print(fn," already exists - nothing done (delete it first to re-export)"); return; }
   int h=FileOpen(fn+".part",FILE_WRITE|FILE_TXT|FILE_ANSI);
   if(h==INVALID_HANDLE) { Print("cannot open ",fn); return; }
   int lg=FileOpen("TRILLZZ_OPUS\\calendar\\calendar_log.csv",FILE_WRITE|FILE_TXT|FILE_ANSI);
   FileWriteString(h,"server_time,currency,country,event_id,event_name,importance,type,actual,forecast,previous,revised_previous,impact\r\n");
   if(lg!=INVALID_HANDLE) FileWriteString(lg,"currency,year,values_returned,high_numeric_written,high_with_forecast,dropped_post_cutoff\r\n");
   string cur[]; int nc=StringSplit(CURRENCIES,',',cur);
   int total=0;
   for(int c=0;c<nc;c++)
     {
      for(int y=2015;y<=2024;y++)
        {
         datetime a=StringToTime(IntegerToString(y)+".01.01 00:00");
         datetime b=(y>=2024)?HARD_CUTOFF:StringToTime(IntegerToString(y+1)+".01.01 00:00")-1;
         MqlCalendarValue v[];
         int got=CalendarValueHistory(v,a,b,NULL,cur[c]);
         int w=0, wf=0, dropped=0;
         for(int k=0;k<got;k++)
           {
            if(v[k].time>HARD_CUTOFF) { dropped++; continue; }    // defensive: never write post-cutoff rows
            MqlCalendarEvent e;
            if(!CalendarEventById(v[k].event_id,e)) continue;
            if(e.importance!=CALENDAR_IMPORTANCE_HIGH) continue;
            if(e.type==CALENDAR_TYPE_HOLIDAY) continue;
            MqlCalendarCountry co; string cc="";
            if(CalendarCountryById(e.country_id,co)) cc=co.code;
            FileWriteString(h,TimeToString(v[k].time,TIME_DATE|TIME_MINUTES)+","+cur[c]+","+cc+","+IntegerToString(v[k].event_id)+","+
                            Clean(e.name)+",HIGH,"+EnumToString(e.type)+","+Num(v[k].actual_value)+","+Num(v[k].forecast_value)+","+
                            Num(v[k].prev_value)+","+Num(v[k].revised_prev_value)+","+EnumToString(v[k].impact_type)+"\r\n");
            w++;
            if(v[k].forecast_value!=LONG_MIN) wf++;
           }
         total+=w;
         if(lg!=INVALID_HANDLE) FileWriteString(lg,StringFormat("%s,%d,%d,%d,%d,%d\r\n",cur[c],y,got,w,wf,dropped));
         Print(cur[c]," ",y,": ",got," values, ",w," high-importance written");
        }
     }
   FileClose(h);
   if(lg!=INVALID_HANDLE) FileClose(lg);
   FileMove(fn+".part",0,fn,0);                                      // file becomes visible only when complete
   Print("TRILLZZ_CalendarExport done: ",total," rows -> ",fn);
  }
