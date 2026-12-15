//+------------------------------------------------------------------+
//| TRILLZZ_HistoryExport_USSTOCKS.mq5 (Script, READ-ONLY)             |
//| M15 bars 2015-01-01..2024-12-31 for US single-stock CFDs, one CSV  |
//| per symbol, same columns/formatting as TRILLZZ_HistoryExport_30.   |
//| HARD CUTOFF 2024-12-31 23:59:59 server time: later bars are never  |
//| requested and never written. Places NO orders.                     |
//| Output: MQL5\Files\TRILLZZ_OPUS\usstocks\                           |
//+------------------------------------------------------------------+
#property copyright "TRILLZZ research (read-only tooling)"
#property version   "1.00"

input int InpMaxSymbols = 120;
input int InpPool       = 200;   // candidates (earliest server history) whose M15 start is checked

const datetime HARD_START  = D'2015.01.01 00:00:00';
const datetime HARD_CUTOFF = D'2024.12.31 23:59:59';
const string   DONE_BEFORE = ",AAPL,MSFT,NVDA,AMZN,GOOG,GOOGL,META,TSLA,AMD,NFLX,INTC,NKE,KO,BABA,";
const string   DIR         = "TRILLZZ_OPUS\\usstocks\\";

struct Cand { string sym; datetime first; };

string Clean(string s) { StringReplace(s,"\"","'"); StringReplace(s,"\r"," "); StringReplace(s,"\n"," "); return "\""+s+"\""; }
bool   Has(const string s,const string t) { return StringFind(s,t)>=0; }

// "" = qualifies, otherwise the reason it was rejected
string Reject(const string sym)
  {
   string path=SymbolInfoString(sym,SYMBOL_PATH), exch=SymbolInfoString(sym,SYMBOL_EXCHANGE);
   string d=" "+SymbolInfoString(sym,SYMBOL_DESCRIPTION)+" ";
   // folder only: the symbol name itself must not trigger a category word
   string folder=path; int p=-1, q=StringFind(path,"\\");
   while(q>=0) { p=q; q=StringFind(path,"\\",q+1); }
   if(p>=0) folder=StringSubstr(path,0,p);
   StringToLower(folder); StringToLower(exch); StringToLower(d);
   string w=folder+" "+exch;
   if(!(Has(w,"nasdaq") || Has(w,"nyse") || Has(w,"xnas") || Has(w,"xnys") || Has(w,"new york stock"))) return "not NASDAQ/NYSE";
   if(SymbolInfoString(sym,SYMBOL_CURRENCY_PROFIT)!="USD") return "not USD";
   if(StringFind(DONE_BEFORE,","+sym+",")>=0) return "already exported";
   if(SymbolInfoInteger(sym,SYMBOL_INDUSTRY)==INDUSTRY_EXCHANGE_TRADED_FUND) return "ETF (industry)";
   if(Has(folder,"etf") || Has(folder,"etn") || Has(folder,"fund") || Has(folder,"indic") || Has(folder,"index") ||
      Has(folder,"option") || Has(folder,"future") || Has(folder,"bond")) return "non-stock folder";
   string bad[]={" etf"," etn"," fund"," index ","ishares","spdr","proshares","direxion","vanguard","invesco qqq","warrant","preferred"," pfd"," rights "," units "," notes "};
   for(int i=0;i<ArraySize(bad);i++) if(Has(d,bad[i])) return "description:"+bad[i];
   return "";
  }

// Bars of [a,b]; accepted only when the series is synchronized and the count repeated. -1 = failed.
int Fetch(const string sym,datetime a,datetime b,MqlRates &r[],int tries)
  {
   int prev=-2;
   for(int k=0;k<tries && !IsStopped();k++)
     {
      int got=CopyRates(sym,PERIOD_M15,a,b,r);
      bool sync=(bool)SeriesInfoInteger(sym,PERIOD_M15,SERIES_SYNCHRONIZED);
      if(got>=0 && sync && got==prev) return got;
      prev=got;
      Sleep(got>0?200:1000);
     }
   return -1;
  }

void SortC(Cand &c[])   // earliest first, ties by name
  {
   int n=ArraySize(c);
   for(int i=1;i<n;i++)
     {
      Cand x=c[i]; int j=i-1;
      while(j>=0 && (c[j].first>x.first || (c[j].first==x.first && StringCompare(c[j].sym,x.sym)>0))) { c[j+1]=c[j]; j--; }
      c[j+1]=x;
     }
  }

void OnStart()
  {
   if(AccountInfoInteger(ACCOUNT_TRADE_MODE)!=ACCOUNT_TRADE_MODE_DEMO) { Print("USSTOCKS: NOT a demo account. Nothing exported."); return; }
   for(int k=0;k<120 && !TerminalInfoInteger(TERMINAL_CONNECTED) && !IsStopped();k++) Sleep(1000);
   if(!TerminalInfoInteger(TERMINAL_CONNECTED)) { Print("USSTOCKS: not connected. Nothing exported."); return; }

   int total=SymbolsTotal(false);
   string names[]; ArrayResize(names,total);
   for(int i=0;i<total;i++) names[i]=SymbolName(i,false);
   Print("USSTOCKS: server symbols ",total);

   // 1. inventory + server first date
   int inv=FileOpen(DIR+"INVENTORY.csv",FILE_WRITE|FILE_TXT|FILE_ANSI,0,CP_UTF8);
   if(inv==INVALID_HANDLE) { Print("USSTOCKS: cannot open inventory"); return; }
   FileWriteString(inv,"symbol,description,path,exchange,currency_profit,reject_reason,server_first_date\r\n");
   Cand c[]; int nc=0;
   for(int i=0;i<total && !IsStopped();i++)
     {
      string s=names[i], why=Reject(s); datetime fd=0;
      if(why=="")
        {
         bool was=(bool)SymbolInfoInteger(s,SYMBOL_SELECT);
         if(SymbolSelect(s,true))
           {
            for(int k=0;k<20;k++) { fd=(datetime)SeriesInfoInteger(s,PERIOD_M15,SERIES_SERVER_FIRSTDATE); if(fd>0) break; Sleep(100); }
            if(!was) SymbolSelect(s,false);
           }
         if(fd>0 && fd<=HARD_CUTOFF) { ArrayResize(c,nc+1,1000); c[nc].sym=s; c[nc].first=fd; nc++; }
         else why=(fd==0?"no server history":"history starts after cutoff");
        }
      FileWriteString(inv,Clean(s)+","+Clean(SymbolInfoString(s,SYMBOL_DESCRIPTION))+","+Clean(SymbolInfoString(s,SYMBOL_PATH))+","+
                      Clean(SymbolInfoString(s,SYMBOL_EXCHANGE))+","+SymbolInfoString(s,SYMBOL_CURRENCY_PROFIT)+","+Clean(why)+","+
                      (fd>0?TimeToString(fd,TIME_DATE):"")+"\r\n");
     }
   FileClose(inv);
   SortC(c);
   int pool=(nc>InpMaxSymbols)?MathMin(nc,InpPool):nc;
   Print("USSTOCKS: qualifying ",nc,", pool ",pool);

   // 2. export the pool; each year fetched separately
   int lh=FileOpen(DIR+"export_log.csv",FILE_WRITE|FILE_TXT|FILE_ANSI);
   if(lh==INVALID_HANDLE) { Print("USSTOCKS: cannot open log"); return; }
   FileWriteString(lh,"symbol,status,bars,first_time,last_time,failed_years\r\n");
   Cand ok[]; int nk=0; int bars[]; datetime last[];
   for(int i=0;i<pool && !IsStopped();i++)
     {
      string s=c[i].sym; bool was=(bool)SymbolInfoInteger(s,SYMBOL_SELECT);
      if(!SymbolSelect(s,true)) { FileWriteString(lh,s+",NOT_SELECTABLE,0,,,\r\n"); continue; }
      int dg=(int)SymbolInfoInteger(s,SYMBOL_DIGITS);
      string fn=DIR+"pool\\"+s+"_M15_2015_2024.csv";
      int h=FileOpen(fn,FILE_WRITE|FILE_TXT|FILE_ANSI);
      if(h==INVALID_HANDLE) { FileWriteString(lh,s+",CANNOT_OPEN,0,,,\r\n"); continue; }
      FileWriteString(h,"server_time,open,high,low,close,tick_volume,spread_points,real_volume\r\n");
      int w=0; datetime f=0,l=0; string failed="";
      for(int y=2015;y<=2024 && !IsStopped();y++)
        {
         datetime a=StringToTime(IntegerToString(y)+".01.01 00:00");
         datetime b=(y>=2024)?HARD_CUTOFF:StringToTime(IntegerToString(y+1)+".01.01 00:00")-1;
         if(c[i].first>b) continue;
         MqlRates r[]; int got=Fetch(s,a,b,r,60);
         if(got<0) { failed+=IntegerToString(y)+" "; continue; }
         for(int k=0;k<got;k++)
           {
            if(r[k].time<HARD_START || r[k].time>HARD_CUTOFF) continue;
            FileWriteString(h,TimeToString(r[k].time,TIME_DATE|TIME_MINUTES)+","+DoubleToString(r[k].open,dg)+","+DoubleToString(r[k].high,dg)+","+
                            DoubleToString(r[k].low,dg)+","+DoubleToString(r[k].close,dg)+","+IntegerToString(r[k].tick_volume)+","+
                            IntegerToString(r[k].spread)+","+IntegerToString(r[k].real_volume)+"\r\n");
            if(f==0) f=r[k].time;
            l=r[k].time; w++;
           }
        }
      FileClose(h);
      if(!was) SymbolSelect(s,false);
      FileWriteString(lh,s+","+(failed!=""?"PARTIAL":(w>0?"OK":"NO_DATA"))+","+IntegerToString(w)+","+(w>0?TimeToString(f):"")+","+(w>0?TimeToString(l):"")+","+failed+"\r\n");
      FileFlush(lh);
      if(w>0)
        {
         ArrayResize(ok,nk+1,500); ok[nk].sym=s; ok[nk].first=f; nk++;
         int m=ArraySize(bars); ArrayResize(bars,m+1,500); ArrayResize(last,m+1,500); bars[m]=w; last[m]=l;
        }
      Print("USSTOCKS ",i+1,"/",pool," ",s,": ",w," bars ",failed);
     }
   FileClose(lh);

   // 3. manifest of all pool symbols with data, ranked by first M15 bar (day), then server first date (pool order)
   int idx[]; ArrayResize(idx,nk); for(int i=0;i<nk;i++) idx[i]=i;
   for(int i=1;i<nk;i++)
     {
      int x=idx[i], j=i-1;
      while(j>=0 && ok[idx[j]].first/86400>ok[x].first/86400) { idx[j+1]=idx[j]; j--; }
      idx[j+1]=x;
     }
   int mh=FileOpen(DIR+"MANIFEST_POOL.csv",FILE_WRITE|FILE_TXT|FILE_ANSI,0,CP_UTF8);
   if(mh==INVALID_HANDLE) { Print("USSTOCKS: cannot open manifest"); return; }
   FileWriteString(mh,"rank,kept,symbol,description,path,exchange,first_bar_time,last_bar_time,bar_count,contract_size,digits,trade_mode\r\n");
   for(int i=0;i<nk;i++)
     {
      int x=idx[i]; string s=ok[x].sym;
      FileWriteString(mh,IntegerToString(i+1)+","+(i<InpMaxSymbols?"1":"0")+","+Clean(s)+","+Clean(SymbolInfoString(s,SYMBOL_DESCRIPTION))+","+
                      Clean(SymbolInfoString(s,SYMBOL_PATH))+","+Clean(SymbolInfoString(s,SYMBOL_EXCHANGE))+","+TimeToString(ok[x].first)+","+
                      TimeToString(last[x])+","+IntegerToString(bars[x])+","+DoubleToString(SymbolInfoDouble(s,SYMBOL_TRADE_CONTRACT_SIZE),2)+","+
                      IntegerToString(SymbolInfoInteger(s,SYMBOL_DIGITS))+","+EnumToString((ENUM_SYMBOL_TRADE_MODE)SymbolInfoInteger(s,SYMBOL_TRADE_MODE))+"\r\n");
     }
   FileClose(mh);
   Print("USSTOCKS: ",IsStopped()?"INTERRUPTED":"FINISHED"," with data ",nk," (cutoff 2024-12-31).");
  }
