//+------------------------------------------------------------------+
//| TRILLZZ_CurrencyAudit.mq5  (Script, READ-ONLY)                    |
//| Verifies account currency and the terminal's profit conversion.  |
//| - ACCOUNT_CURRENCY, balance and equity (account currency).       |
//| - For each symbol: base/profit/margin currency, contract, point, |
//|   tick size/value. OrderCalcProfit() on FIXED HYPOTHETICAL       |
//|   prices compared with (a) a hand calculation using the          |
//|   terminal's own conversion quote and (b) tick-value arithmetic. |
//| PROTECTED-DATA RULE: today's conversion rates (2026) are used     |
//| only inside the terminal; the file contains pass/fail and        |
//| relative errors, never a market price or an implied rate.        |
//| Places NO orders. Demo only. No login/name/credentials.          |
//+------------------------------------------------------------------+
#property copyright "TRILLZZ research (read-only tooling)"
#property version   "1.01"

input string InpSymbols = "EURUSD,GBPUSD,USDJPY,EURGBP,AUDUSD,NZDUSD,USDCHF,USDCAD";

double Mid(const string s)
  {
   double b=SymbolInfoDouble(s,SYMBOL_BID), a=SymbolInfoDouble(s,SYMBOL_ASK);
   return (b>0 && a>0) ? (b+a)/2.0 : 0.0;
  }

// Convert an amount in currency 'from' into currency 'to' using a direct terminal quote (to+from or from+to).
// Returns -1 if no direct quote exists (fail closed; no chained guesses).
double Convert(const double amt,const string from,const string to)
  {
   if(from==to) return amt;
   string s1=to+from;              // e.g. GBPUSD to convert USD -> GBP : GBP = USD / GBPUSD
   if(SymbolSelect(s1,true) && Mid(s1)>0) return amt/Mid(s1);
   string s2=from+to;              // e.g. USDGBP (rare)          : GBP = USD * USDGBP
   if(SymbolSelect(s2,true) && Mid(s2)>0) return amt*Mid(s2);
   return -1.0;
  }

// One explicit hop via USD when no direct quote exists (e.g. JPY -> USD -> GBP). Still fails closed if a leg is missing.
double ConvertViaUSD(const double amt,const string from,const string to)
  {
   double d=Convert(amt,from,to);
   if(d>=0) return d;
   if(from=="USD" || to=="USD") return -1.0;
   double u=Convert(amt,from,"USD");
   if(u<0) return -1.0;
   return Convert(u,"USD",to);
  }

double HypotheticalOpen(const string sym)
  {
   if(StringFind(sym,"JPY")>=0) return 150.000;
   if(sym=="EURGBP") return 0.85000;
   if(sym=="GBPUSD") return 1.30000;
   if(sym=="USDCHF") return 0.90000;
   if(sym=="USDCAD") return 1.35000;
   if(sym=="AUDUSD") return 0.66000;
   if(sym=="NZDUSD") return 0.60000;
   return 1.10000;
  }

void OnStart()
  {
   if(AccountInfoInteger(ACCOUNT_TRADE_MODE)!=ACCOUNT_TRADE_MODE_DEMO) { Print("TRILLZZ_CurrencyAudit: NOT a demo account. Nothing done."); return; }
   string acc=AccountInfoString(ACCOUNT_CURRENCY);
   int h=FileOpen("TRILLZZ_OPUS\\currency_audit.csv",FILE_WRITE|FILE_TXT|FILE_ANSI);
   if(h==INVALID_HANDLE) { Print("cannot open output"); return; }
   FileWriteString(h,"# server="+AccountInfoString(ACCOUNT_SERVER)+"; build="+IntegerToString(TerminalInfoInteger(TERMINAL_BUILD))+"; captured_utc="+TimeToString(TimeGMT(),TIME_DATE|TIME_SECONDS)+
                   "; v1.01: test prices = current mid inside the terminal; only PASS/FAIL at 1% is written (no numeric errors: they can encode price levels); no rates or prices\r\n");
   FileWriteString(h,"section,symbol,field,value\r\n");
   FileWriteString(h,"account,*,account_currency,"+acc+"\r\n");
   FileWriteString(h,"account,*,balance_account_ccy,"+DoubleToString(AccountInfoDouble(ACCOUNT_BALANCE),2)+"\r\n");
   FileWriteString(h,"account,*,equity_account_ccy,"+DoubleToString(AccountInfoDouble(ACCOUNT_EQUITY),2)+"\r\n");
   FileWriteString(h,"account,*,leverage,"+IntegerToString(AccountInfoInteger(ACCOUNT_LEVERAGE))+"\r\n");
   FileWriteString(h,"account,*,margin_mode,"+EnumToString((ENUM_ACCOUNT_MARGIN_MODE)AccountInfoInteger(ACCOUNT_MARGIN_MODE))+"\r\n");
   string list[]; int n=StringSplit(InpSymbols,',',list);
   for(int i=0;i<n;i++)
     {
      string sym=list[i]; StringTrimLeft(sym); StringTrimRight(sym);
      if(!SymbolSelect(sym,true)) { FileWriteString(h,"symbol,"+sym+",available,NO\r\n"); continue; }
      string base=SymbolInfoString(sym,SYMBOL_CURRENCY_BASE), prof=SymbolInfoString(sym,SYMBOL_CURRENCY_PROFIT), marg=SymbolInfoString(sym,SYMBOL_CURRENCY_MARGIN);
      double cs=SymbolInfoDouble(sym,SYMBOL_TRADE_CONTRACT_SIZE), pt=SymbolInfoDouble(sym,SYMBOL_POINT), ts=SymbolInfoDouble(sym,SYMBOL_TRADE_TICK_SIZE);
      double tv=SymbolInfoDouble(sym,SYMBOL_TRADE_TICK_VALUE);
      int dg=(int)SymbolInfoInteger(sym,SYMBOL_DIGITS);
      FileWriteString(h,"symbol,"+sym+",available,YES\r\n");
      FileWriteString(h,"symbol,"+sym+",base_currency,"+base+"\r\n");
      FileWriteString(h,"symbol,"+sym+",profit_currency,"+prof+"\r\n");
      FileWriteString(h,"symbol,"+sym+",margin_currency,"+marg+"\r\n");
      FileWriteString(h,"symbol,"+sym+",contract_size,"+DoubleToString(cs,2)+"\r\n");
      FileWriteString(h,"symbol,"+sym+",digits,"+IntegerToString(dg)+"\r\n");
      FileWriteString(h,"symbol,"+sym+",point,"+DoubleToString(pt,8)+"\r\n");
      FileWriteString(h,"symbol,"+sym+",tick_size,"+DoubleToString(ts,8)+"\r\n");
      // v1.01: P0 = the terminal's CURRENT mid (used inside the terminal only, never written); close P0 + 100 points (BUY, 0.01 lot).
      // Errors then depend only on spread/rounding, not on the price level, so nothing written reveals a market rate.
      double p0=Mid(sym), p1=p0+100*pt, lots=0.01, prof_acc=0.0;
      if(p0<=0) { FileWriteString(h,"profit_test,"+sym+",ordercalcprofit_ok,NO_QUOTE\r\n"); continue; }
      bool ok=OrderCalcProfit(ORDER_TYPE_BUY,sym,lots,p0,p1,prof_acc);
      double hand_profit_ccy=(p1-p0)*cs*lots;                         // in profit currency, exact by construction
      double hand_acc=ConvertViaUSD(hand_profit_ccy,prof,acc);              // today's quote, inside the terminal only
      double tick_acc=(ts>0)?((p1-p0)/ts)*tv*lots:0.0;                // tick-value method (account currency)
      FileWriteString(h,"profit_test,"+sym+",hand_profit_in_profit_ccy_0.01lot_100points,"+DoubleToString(hand_profit_ccy,6)+" "+prof+"\r\n");
      FileWriteString(h,"profit_test,"+sym+",ordercalcprofit_ok,"+(ok?"YES":"NO")+"\r\n");
      if(ok && hand_acc>0)
        {
         double e1=MathAbs(prof_acc-hand_acc)/MathMax(MathAbs(hand_acc),1e-9);
         FileWriteString(h,"profit_test,"+sym+",pass_hand_1pct,"+(e1<=0.01?"PASS":"FAIL")+"\r\n");
        }
      else
         FileWriteString(h,"profit_test,"+sym+",pass_hand_1pct,"+(prof==acc?"N/A_same_ccy":"NO_DIRECT_CONVERSION_QUOTE")+"\r\n");
      if(ok && tick_acc>0)
        {
         double e2=MathAbs(prof_acc-tick_acc)/MathMax(MathAbs(tick_acc),1e-9);
         FileWriteString(h,"profit_test,"+sym+",pass_tickvalue_1pct,"+(e2<=0.01?"PASS":"FAIL")+"\r\n");
        }
      FileWriteString(h,"profit_test,"+sym+",ordercalcprofit_sign_positive,"+(prof_acc>0?"YES":"NO")+"\r\n");
     }
   FileClose(h);
   Print("TRILLZZ_CurrencyAudit finished: MQL5\\Files\\TRILLZZ_OPUS\\currency_audit.csv");
  }
