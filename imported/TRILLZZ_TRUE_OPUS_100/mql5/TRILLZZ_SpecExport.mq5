//+------------------------------------------------------------------+
//| TRILLZZ_SpecExport.mq5  (Script, READ-ONLY)                       |
//| Exports the symbol specification of AUDUSD, NZDUSD, EURUSD, GBPUSD |
//| from the owner's MT5 DEMO account to MQL5\Files as a CSV in the    |
//| TRILLZZ long format, category C_OWNER_DEMO.                        |
//| - Uses only documented SymbolInfo*/AccountInfo* functions.         |
//| - Places NO orders.                                                |
//| - Does NOT read login, name, password or any credential.           |
//| - Aborts unless the account is a DEMO account.                     |
//| - Commission is not a symbol property in MQL5 -> written UNKNOWN.  |
//| - v1.02: no account-currency tick value or margin (they encode     |
//|   today's conversion rates; protected period).                     |
//+------------------------------------------------------------------+
#property copyright "TRILLZZ research (read-only tooling)"
#property version   "1.02"

input string InpSymbols = "AUDUSD,NZDUSD,EURUSD,GBPUSD"; // research symbols (do not change)
input string InpSuffix  = "";                            // broker symbol suffix, e.g. ".m" (leave empty if none)

int    g_h=INVALID_HANDLE;
string g_src="";
string g_cap="";

string Q(string s)
  {
   StringReplace(s,"\"","\"\"");
   return "\""+s+"\"";
  }

void Row(const string sym,const string field,const string value,const string unit,const string note)
  {
   FileWriteString(g_h,"C_OWNER_DEMO,"+sym+","+field+","+Q(value)+","+Q(unit)+","+Q(g_src)+","+g_cap+","+Q(note)+"\r\n");
  }

string D(const double v,const int digits=8) { return DoubleToString(v,digits); }

string IsoUtc(datetime t)
  {
   MqlDateTime m; TimeToStruct(t,m);
   return StringFormat("%04d-%02d-%02dT%02d:%02d:%02dZ",m.year,m.mon,m.day,m.hour,m.min,m.sec);
  }

string DayName(const long d)  // ENUM_DAY_OF_WEEK: 0=Sunday..6=Saturday
  {
   string n[7]={"Sunday","Monday","Tuesday","Wednesday","Thursday","Friday","Saturday"};
   if(d<0 || d>6) return "";
   return n[(int)d];
  }

string SwapUnit(const long mode)
  {
   if(mode==SYMBOL_SWAP_MODE_DISABLED) return "disabled";
   if(mode==SYMBOL_SWAP_MODE_POINTS) return "points";
   if(mode==SYMBOL_SWAP_MODE_CURRENCY_DEPOSIT) return (AccountInfoString(ACCOUNT_CURRENCY)=="USD") ? "usd_per_lot" : "other";
   if(mode==SYMBOL_SWAP_MODE_INTEREST_CURRENT || mode==SYMBOL_SWAP_MODE_INTEREST_OPEN) return "percent";
   return "other";
  }

string SafeName(string s)
  {
   string out="";
   for(int i=0;i<StringLen(s);i++)
     {
      ushort c=StringGetCharacter(s,i);
      if((c>='A' && c<='Z') || (c>='a' && c<='z') || (c>='0' && c<='9') || c=='-') out+=ShortToString(c); else out+="_";
     }
   return out;
  }

void OnStart()
  {
   long tm=AccountInfoInteger(ACCOUNT_TRADE_MODE);
   if(tm!=ACCOUNT_TRADE_MODE_DEMO)
     {
      Print("TRILLZZ_SpecExport: this is NOT a demo account. Nothing exported (research tooling is demo-only).");
      return;
     }
   string server=AccountInfoString(ACCOUNT_SERVER);
   string company=AccountInfoString(ACCOUNT_COMPANY);
   datetime gmt=TimeGMT();
   double offset=MathRound(((double)(TimeTradeServer()-gmt))/1800.0)/2.0;   // hours, rounded to 0.5
   g_cap=IsoUtc(gmt);
   g_src="server="+server+"; company="+company+"; terminal_build="+IntegerToString(TerminalInfoInteger(TERMINAL_BUILD))+"; exporter=TRILLZZ_SpecExport v1.00";
   string fname="TRILLZZ_OPUS\\TRILLZZ_spec_export_"+SafeName(server)+"_"+StringFormat("%I64d",(long)gmt)+".csv";
   g_h=FileOpen(fname,FILE_WRITE|FILE_TXT|FILE_ANSI);
   if(g_h==INVALID_HANDLE) { Print("TRILLZZ_SpecExport: cannot open output file, error ",GetLastError()); return; }
   FileWriteString(g_h,"category,symbol,field,value,unit,source,captured_utc,note\r\n");
   // ---- account / server level (no login, no name, no credentials)
   Row("*","server_name",server,"","ACCOUNT_SERVER");
   Row("*","company",company,"","ACCOUNT_COMPANY");
   Row("*","account_trade_mode","DEMO","","ACCOUNT_TRADE_MODE");
   Row("*","account_currency",AccountInfoString(ACCOUNT_CURRENCY),"","ACCOUNT_CURRENCY");
   Row("*","leverage",IntegerToString(AccountInfoInteger(ACCOUNT_LEVERAGE)),"x","ACCOUNT_LEVERAGE");
   Row("*","margin_call_level",D(AccountInfoDouble(ACCOUNT_MARGIN_SO_CALL),2),"","ACCOUNT_MARGIN_SO_CALL (unit per stop_out_mode)");
   Row("*","stop_out_level",D(AccountInfoDouble(ACCOUNT_MARGIN_SO_SO),2),"","ACCOUNT_MARGIN_SO_SO (unit per stop_out_mode)");
   Row("*","stop_out_mode",(AccountInfoInteger(ACCOUNT_MARGIN_SO_MODE)==ACCOUNT_STOPOUT_MODE_PERCENT)?"percent":"money","","ACCOUNT_MARGIN_SO_MODE");
   Row("*","server_gmt_offset_hours",D(offset,1),"h","TimeTradeServer()-TimeGMT() at export");
   Row("*","terminal_build",IntegerToString(TerminalInfoInteger(TERMINAL_BUILD)),"","TERMINAL_BUILD");
   // ---- per symbol
   string list[]; int n=StringSplit(InpSymbols,',',list);
   for(int i=0;i<n;i++)
     {
      string base=list[i]; StringTrimLeft(base); StringTrimRight(base);
      string sym=base+InpSuffix;
      if(!SymbolSelect(sym,true))
        {
         Print("TRILLZZ_SpecExport: symbol not available on this server: ",sym);
         continue;
        }
      Row(base,"contract_size",D(SymbolInfoDouble(sym,SYMBOL_TRADE_CONTRACT_SIZE),2),"units/lot","SYMBOL_TRADE_CONTRACT_SIZE; terminal symbol "+sym);
      Row(base,"min_volume",D(SymbolInfoDouble(sym,SYMBOL_VOLUME_MIN),4),"lots","SYMBOL_VOLUME_MIN");
      Row(base,"volume_step",D(SymbolInfoDouble(sym,SYMBOL_VOLUME_STEP),4),"lots","SYMBOL_VOLUME_STEP");
      Row(base,"max_volume",D(SymbolInfoDouble(sym,SYMBOL_VOLUME_MAX),2),"lots","SYMBOL_VOLUME_MAX");
      Row(base,"digits",IntegerToString(SymbolInfoInteger(sym,SYMBOL_DIGITS)),"","SYMBOL_DIGITS");
      Row(base,"point",D(SymbolInfoDouble(sym,SYMBOL_POINT),8),"price","SYMBOL_POINT");
      Row(base,"tick_size",D(SymbolInfoDouble(sym,SYMBOL_TRADE_TICK_SIZE),8),"price","SYMBOL_TRADE_TICK_SIZE");
      Row(base,"spread_snapshot_points",IntegerToString(SymbolInfoInteger(sym,SYMBOL_SPREAD)),"points","SYMBOL_SPREAD at export time only (not a typical spread)");
      Row(base,"spread_float",SymbolInfoInteger(sym,SYMBOL_SPREAD_FLOAT)?"floating":"fixed","","SYMBOL_SPREAD_FLOAT");
      long swm=SymbolInfoInteger(sym,SYMBOL_SWAP_MODE);
      Row(base,"swap_mode",EnumToString((ENUM_SYMBOL_SWAP_MODE)swm),"","SYMBOL_SWAP_MODE");
      Row(base,"swap_unit",SwapUnit(swm),"","derived from SYMBOL_SWAP_MODE");
      Row(base,"swap_long",D(SymbolInfoDouble(sym,SYMBOL_SWAP_LONG),4),"see swap_unit","SYMBOL_SWAP_LONG");
      Row(base,"swap_short",D(SymbolInfoDouble(sym,SYMBOL_SWAP_SHORT),4),"see swap_unit","SYMBOL_SWAP_SHORT");
      Row(base,"swap_triple_day",DayName(SymbolInfoInteger(sym,SYMBOL_SWAP_ROLLOVER3DAYS)),"","SYMBOL_SWAP_ROLLOVER3DAYS");
      Row(base,"margin_currency",SymbolInfoString(sym,SYMBOL_CURRENCY_MARGIN),"","SYMBOL_CURRENCY_MARGIN");
      Row(base,"profit_currency",SymbolInfoString(sym,SYMBOL_CURRENCY_PROFIT),"","SYMBOL_CURRENCY_PROFIT");
      Row(base,"calc_mode",EnumToString((ENUM_SYMBOL_CALC_MODE)SymbolInfoInteger(sym,SYMBOL_TRADE_CALC_MODE)),"","SYMBOL_TRADE_CALC_MODE");
      Row(base,"margin_initial",D(SymbolInfoDouble(sym,SYMBOL_MARGIN_INITIAL),4),"","SYMBOL_MARGIN_INITIAL (0 = calculated from leverage)");
      Row(base,"stops_level_points",IntegerToString(SymbolInfoInteger(sym,SYMBOL_TRADE_STOPS_LEVEL)),"points","SYMBOL_TRADE_STOPS_LEVEL");
      Row(base,"freeze_level_points",IntegerToString(SymbolInfoInteger(sym,SYMBOL_TRADE_FREEZE_LEVEL)),"points","SYMBOL_TRADE_FREEZE_LEVEL");
      Row(base,"execution_mode",EnumToString((ENUM_SYMBOL_TRADE_EXECUTION)SymbolInfoInteger(sym,SYMBOL_TRADE_EXEMODE)),"","SYMBOL_TRADE_EXEMODE");
      Row(base,"trade_mode",EnumToString((ENUM_SYMBOL_TRADE_MODE)SymbolInfoInteger(sym,SYMBOL_TRADE_MODE)),"","SYMBOL_TRADE_MODE");
      Row(base,"filling_modes",IntegerToString(SymbolInfoInteger(sym,SYMBOL_FILLING_MODE)),"flags","SYMBOL_FILLING_MODE (1=FOK, 2=IOC, 4=BOC)");
      Row(base,"commission_usd","UNKNOWN","USD","Not a symbol property in MQL5. Use TRILLZZ_AccountReport (demo deal history) or the broker's published schedule.");
     }
   FileClose(g_h);
   string path=TerminalInfoString(TERMINAL_DATA_PATH)+"\\MQL5\\Files\\"+fname;
   Print("TRILLZZ_SpecExport: written ",path);
   Print("TRILLZZ_SpecExport finished. File: ",path);
  }
