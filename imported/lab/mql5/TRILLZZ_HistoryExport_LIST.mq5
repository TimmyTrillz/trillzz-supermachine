//+------------------------------------------------------------------+
//| TRILLZZ_HistoryExport_LIST.mq5 (Script, READ-ONLY)                 |
//| Reads TRILLZZ_OPUS\\usstocks\\LIST.txt, one "P,SYMBOL" (probe the    |
//| server first date) or "E,SYMBOL" (export M15 2015..2024) per line. |
//| Same CSV format and HARD CUTOFF as TRILLZZ_HistoryExport_USSTOCKS. |
//| Waits out connection drops. Places NO orders.                      |
//+------------------------------------------------------------------+
#property copyright "TRILLZZ research (read-only tooling)"
#property version   "1.00"

const datetime HARD_START  = D'2015.01.01 00:00:00';
const datetime HARD_CUTOFF = D'2024.12.31 23:59:59';
const string   DIR         = "TRILLZZ_OPUS\\usstocks\\";

string Clean(string s) { StringReplace(s,"\"","'"); StringReplace(s,"\r"," "); StringReplace(s,"\n"," "); return "\""+s+"\""; }

void WaitOnline() { while(!TerminalInfoInteger(TERMINAL_CONNECTED) && !IsStopped()) Sleep(1000); }

// accepted only when online, synchronized and the count repeated 3 times; -1 = failed
int Fetch(const string sym,datetime a,datetime b,MqlRates &r[])
  {
   int prev=-2, same=0;
   for(int k=0;k<90 && !IsStopped();k++)
     {
      WaitOnline();
      int got=CopyRates(sym,PERIOD_M15,a,b,r);
      bool good=got>=0 && (bool)SeriesInfoInteger(sym,PERIOD_M15,SERIES_SYNCHRONIZED) && TerminalInfoInteger(TERMINAL_CONNECTED);
      if(good && got==prev) same++; else same=0;
      if(same>=2) return got;
      prev=good?got:-2;
      Sleep(got>0?200:1000);
     }
   return -1;
  }

datetime FirstDate(const string s)
  {
   for(int k=0;k<50 && !IsStopped();k++)
     {
      WaitOnline();
      datetime fd=(datetime)SeriesInfoInteger(s,PERIOD_M15,SERIES_SERVER_FIRSTDATE);
      if(fd>0) return fd;
      Sleep(200);
     }
   return 0;
  }

void OnStart()
  {
   if(AccountInfoInteger(ACCOUNT_TRADE_MODE)!=ACCOUNT_TRADE_MODE_DEMO) { Print("LIST: NOT a demo account. Nothing exported."); return; }
   WaitOnline();
   int f=FileOpen(DIR+"LIST.txt",FILE_READ|FILE_TXT|FILE_ANSI);
   if(f==INVALID_HANDLE) { Print("LIST: no LIST.txt"); return; }
   string line[]; int n=0;
   while(!FileIsEnding(f)) { string x=FileReadString(f); StringTrimRight(x); if(StringLen(x)>2) { ArrayResize(line,n+1,1000); line[n++]=x; } }
   FileClose(f);
   int o=FileOpen(DIR+"LIST_RESULT.csv",FILE_WRITE|FILE_TXT|FILE_ANSI|FILE_SHARE_READ,0,CP_UTF8);
   if(o==INVALID_HANDLE) { Print("LIST: cannot open result"); return; }
   FileWriteString(o,"mode,symbol,status,server_first_date,first_bar_time,last_bar_time,bar_count,failed_years,description,path,exchange,currency_profit,contract_size,digits,trade_mode\r\n");
   for(int i=0;i<n && !IsStopped();i++)
     {
      string mode=StringSubstr(line[i],0,1), s=StringSubstr(line[i],2);
      bool was=(bool)SymbolInfoInteger(s,SYMBOL_SELECT);
      if(!SymbolSelect(s,true)) { FileWriteString(o,mode+","+Clean(s)+",NOT_AVAILABLE,,,,0,,,,,,,,\r\n"); continue; }
      int dg=(int)SymbolInfoInteger(s,SYMBOL_DIGITS), w=0; datetime first=0,last=0,fd=FirstDate(s); string failed="", status=(fd>0?"PROBED":"NO_SERVER_HISTORY");
      if(mode=="E")
        {
         int h=FileOpen(DIR+"pool\\"+s+"_M15_2015_2024.csv",FILE_WRITE|FILE_TXT|FILE_ANSI);
         if(h==INVALID_HANDLE) { Print("LIST: cannot open ",s); continue; }
         FileWriteString(h,"server_time,open,high,low,close,tick_volume,spread_points,real_volume\r\n");
         for(int y=2015;y<=2024 && !IsStopped();y++)
           {
            datetime a=StringToTime(IntegerToString(y)+".01.01 00:00");
            datetime b=(y>=2024)?HARD_CUTOFF:StringToTime(IntegerToString(y+1)+".01.01 00:00")-1;
            if(fd>b) continue;
            MqlRates r[]; int got=Fetch(s,a,b,r);
            if(got<0) { failed+=IntegerToString(y)+" "; continue; }
            for(int k=0;k<got;k++)
              {
               if(r[k].time<HARD_START || r[k].time>HARD_CUTOFF) continue;
               FileWriteString(h,TimeToString(r[k].time,TIME_DATE|TIME_MINUTES)+","+DoubleToString(r[k].open,dg)+","+DoubleToString(r[k].high,dg)+","+
                               DoubleToString(r[k].low,dg)+","+DoubleToString(r[k].close,dg)+","+IntegerToString(r[k].tick_volume)+","+
                               IntegerToString(r[k].spread)+","+IntegerToString(r[k].real_volume)+"\r\n");
               if(first==0) first=r[k].time;
               last=r[k].time; w++;
              }
           }
         FileClose(h);
         status=(failed!=""?"PARTIAL":(w>0?"OK":"NO_DATA"));
         Print("LIST ",i+1,"/",n," ",s,": ",w," bars ",failed);
        }
      if(!was) SymbolSelect(s,false);
      FileWriteString(o,mode+","+Clean(s)+","+status+","+(fd>0?TimeToString(fd,TIME_DATE):"")+","+(w>0?TimeToString(first):"")+","+(w>0?TimeToString(last):"")+","+
                      IntegerToString(w)+","+failed+","+Clean(SymbolInfoString(s,SYMBOL_DESCRIPTION))+","+Clean(SymbolInfoString(s,SYMBOL_PATH))+","+
                      Clean(SymbolInfoString(s,SYMBOL_EXCHANGE))+","+SymbolInfoString(s,SYMBOL_CURRENCY_PROFIT)+","+DoubleToString(SymbolInfoDouble(s,SYMBOL_TRADE_CONTRACT_SIZE),2)+","+
                      IntegerToString(dg)+","+EnumToString((ENUM_SYMBOL_TRADE_MODE)SymbolInfoInteger(s,SYMBOL_TRADE_MODE))+"\r\n");
      FileFlush(o);
     }
   FileClose(o);
   Print("LIST: ",IsStopped()?"INTERRUPTED":"FINISHED"," ",n," lines (cutoff 2024-12-31).");
  }
