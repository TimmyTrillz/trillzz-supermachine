//+------------------------------------------------------------------+
//| TRILLZZ_OPUS100_SpecAll.mq5  (Script, READ-ONLY)                  |
//| Lists every server symbol whose path is FX, metals or indices and |
//| writes its static specification (contract size, volumes, swaps,   |
//| triple-swap day, currencies) to MQL5\Files\TRILLZZ_OPUS\.         |
//| - Uses only SymbolsTotal/SymbolName/SymbolInfo*/AccountInfo*.     |
//| - Places NO orders; no trade functions are referenced.            |
//| - Does NOT read login, name, password or any credential.          |
//| - Aborts unless the account is a DEMO account.                    |
//| - Writes NO prices, quotes, tick values or margins (they encode   |
//|   2025-26 market levels, which the project must not see).         |
//| - Does not add symbols to Market Watch (SymbolSelect not called). |
//+------------------------------------------------------------------+
#property copyright "TRILLZZ research (read-only tooling)"
#property version   "1.00"

int    g_h=INVALID_HANDLE;
string g_cap="";

string Q(string s) { StringReplace(s,"\"","\"\""); return "\""+s+"\""; }
string D(const double v,const int digits=8) { return DoubleToString(v,digits); }
void Row(const string sym,const string path,const string field,const string value)
  { FileWriteString(g_h,Q(sym)+","+Q(path)+","+field+","+Q(value)+","+g_cap+"\r\n"); }

string IsoUtc(datetime t)
  { MqlDateTime m; TimeToStruct(t,m); return StringFormat("%04d-%02d-%02dT%02d:%02d:%02dZ",m.year,m.mon,m.day,m.hour,m.min,m.sec); }
string DayName(const long d)
  { string n[7]={"Sunday","Monday","Tuesday","Wednesday","Thursday","Friday","Saturday"}; if(d<0||d>6) return ""; return n[(int)d]; }
string SwapUnit(const long mode)
  {
   if(mode==SYMBOL_SWAP_MODE_DISABLED) return "disabled";
   if(mode==SYMBOL_SWAP_MODE_POINTS) return "points";
   if(mode==SYMBOL_SWAP_MODE_CURRENCY_SYMBOL) return "base_ccy_per_lot";
   if(mode==SYMBOL_SWAP_MODE_CURRENCY_MARGIN) return "margin_ccy_per_lot";
   if(mode==SYMBOL_SWAP_MODE_CURRENCY_DEPOSIT) return "deposit_ccy_per_lot";
   if(mode==SYMBOL_SWAP_MODE_CURRENCY_PROFIT) return "profit_ccy_per_lot";
   if(mode==SYMBOL_SWAP_MODE_INTEREST_CURRENT || mode==SYMBOL_SWAP_MODE_INTEREST_OPEN) return "percent_per_year";
   if(mode==SYMBOL_SWAP_MODE_REOPEN_CURRENT || mode==SYMBOL_SWAP_MODE_REOPEN_BID) return "reopen";
   return "other";
  }
bool Wanted(string path)
  {
   string p=path; StringToLower(p);
   return (StringFind(p,"forex")>=0 || StringFind(p,"metal")>=0 || StringFind(p,"indic")>=0 || StringFind(p,"index")>=0);
  }

void OnStart()
  {
   if(AccountInfoInteger(ACCOUNT_TRADE_MODE)!=ACCOUNT_TRADE_MODE_DEMO)
     { Print("TRILLZZ_OPUS100_SpecAll: NOT a demo account. Nothing exported."); return; }
   datetime gmt=TimeGMT(); g_cap=IsoUtc(gmt);
   string fname="TRILLZZ_OPUS\\TRILLZZ_OPUS100_spec_all_"+StringFormat("%I64d",(long)gmt)+".csv";
   g_h=FileOpen(fname,FILE_WRITE|FILE_TXT|FILE_ANSI);
   if(g_h==INVALID_HANDLE) { Print("TRILLZZ_OPUS100_SpecAll: cannot open output, error ",GetLastError()); return; }
   FileWriteString(g_h,"symbol,path,field,value,captured_utc\r\n");
   Row("*","*","server_name",AccountInfoString(ACCOUNT_SERVER));
   Row("*","*","account_currency",AccountInfoString(ACCOUNT_CURRENCY));
   Row("*","*","account_trade_mode","DEMO");
   Row("*","*","leverage",IntegerToString(AccountInfoInteger(ACCOUNT_LEVERAGE)));
   int total=SymbolsTotal(false), kept=0;
   for(int i=0;i<total;i++)
     {
      string s=SymbolName(i,false);
      string path=SymbolInfoString(s,SYMBOL_PATH);
      Row(s,path,"listed","1");
      if(!Wanted(path)) continue;
      kept++;
      long swm=SymbolInfoInteger(s,SYMBOL_SWAP_MODE);
      Row(s,path,"description",SymbolInfoString(s,SYMBOL_DESCRIPTION));
      Row(s,path,"base_currency",SymbolInfoString(s,SYMBOL_CURRENCY_BASE));
      Row(s,path,"profit_currency",SymbolInfoString(s,SYMBOL_CURRENCY_PROFIT));
      Row(s,path,"margin_currency",SymbolInfoString(s,SYMBOL_CURRENCY_MARGIN));
      Row(s,path,"calc_mode",EnumToString((ENUM_SYMBOL_CALC_MODE)SymbolInfoInteger(s,SYMBOL_TRADE_CALC_MODE)));
      Row(s,path,"trade_mode",EnumToString((ENUM_SYMBOL_TRADE_MODE)SymbolInfoInteger(s,SYMBOL_TRADE_MODE)));
      Row(s,path,"contract_size",D(SymbolInfoDouble(s,SYMBOL_TRADE_CONTRACT_SIZE),4));
      Row(s,path,"min_volume",D(SymbolInfoDouble(s,SYMBOL_VOLUME_MIN),4));
      Row(s,path,"volume_step",D(SymbolInfoDouble(s,SYMBOL_VOLUME_STEP),4));
      Row(s,path,"digits",IntegerToString(SymbolInfoInteger(s,SYMBOL_DIGITS)));
      Row(s,path,"point",D(SymbolInfoDouble(s,SYMBOL_POINT),8));
      Row(s,path,"spread_float",SymbolInfoInteger(s,SYMBOL_SPREAD_FLOAT)?"floating":"fixed");
      Row(s,path,"swap_mode",EnumToString((ENUM_SYMBOL_SWAP_MODE)swm));
      Row(s,path,"swap_unit",SwapUnit(swm));
      Row(s,path,"swap_long",D(SymbolInfoDouble(s,SYMBOL_SWAP_LONG),4));
      Row(s,path,"swap_short",D(SymbolInfoDouble(s,SYMBOL_SWAP_SHORT),4));
      Row(s,path,"swap_triple_day",DayName(SymbolInfoInteger(s,SYMBOL_SWAP_ROLLOVER3DAYS)));
     }
   FileClose(g_h);
   Print("TRILLZZ_OPUS100_SpecAll finished: ",kept," of ",total," symbols exported to ",fname);
  }
