//+------------------------------------------------------------------+
//| TRILLZZ_SymbolList.mq5  (Script, READ-ONLY)                        |
//| Lists every symbol the DEMO server offers (name, path, profit     |
//| currency, contract size, digits, trade mode, calc mode) to        |
//| MQL5\Files\TRILLZZ_OPUS\symbol_list.csv. No prices, no orders.    |
//+------------------------------------------------------------------+
#property copyright "TRILLZZ research (read-only tooling)"
#property version   "1.00"

string Clean(string s) { StringReplace(s,","," "); StringReplace(s,"\r"," "); StringReplace(s,"\n"," "); return s; }

void OnStart()
  {
   if(AccountInfoInteger(ACCOUNT_TRADE_MODE)!=ACCOUNT_TRADE_MODE_DEMO) { Print("TRILLZZ_SymbolList: NOT a demo account. Nothing done."); return; }
   int h=FileOpen("TRILLZZ_OPUS\\symbol_list.csv",FILE_WRITE|FILE_TXT|FILE_ANSI);
   if(h==INVALID_HANDLE) { Print("cannot open output"); return; }
   FileWriteString(h,"# server="+AccountInfoString(ACCOUNT_SERVER)+"; terminal_build="+IntegerToString(TerminalInfoInteger(TERMINAL_BUILD))+"; listed_utc="+TimeToString(TimeGMT(),TIME_DATE|TIME_SECONDS)+"\r\n");
   FileWriteString(h,"symbol,path,description,currency_base,currency_profit,contract_size,digits,trade_mode,calc_mode,volume_min,volume_step\r\n");
   int n=SymbolsTotal(false);
   for(int i=0;i<n;i++)
     {
      string s=SymbolName(i,false);
      FileWriteString(h,Clean(s)+","+Clean(SymbolInfoString(s,SYMBOL_PATH))+","+Clean(SymbolInfoString(s,SYMBOL_DESCRIPTION))+","+
                      SymbolInfoString(s,SYMBOL_CURRENCY_BASE)+","+SymbolInfoString(s,SYMBOL_CURRENCY_PROFIT)+","+
                      DoubleToString(SymbolInfoDouble(s,SYMBOL_TRADE_CONTRACT_SIZE),2)+","+IntegerToString(SymbolInfoInteger(s,SYMBOL_DIGITS))+","+
                      EnumToString((ENUM_SYMBOL_TRADE_MODE)SymbolInfoInteger(s,SYMBOL_TRADE_MODE))+","+
                      EnumToString((ENUM_SYMBOL_CALC_MODE)SymbolInfoInteger(s,SYMBOL_TRADE_CALC_MODE))+","+
                      DoubleToString(SymbolInfoDouble(s,SYMBOL_VOLUME_MIN),2)+","+DoubleToString(SymbolInfoDouble(s,SYMBOL_VOLUME_STEP),2)+"\r\n");
     }
   FileClose(h);
   Print("TRILLZZ_SymbolList: ",n," symbols listed.");
  }
