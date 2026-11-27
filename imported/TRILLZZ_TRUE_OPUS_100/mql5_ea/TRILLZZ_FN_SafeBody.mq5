//+------------------------------------------------------------------+
//| TRILLZZ_FN_SafeBody.mq5  v2  (Expert Advisor, DEMO ONLY)           |
//| FundedNext-safe "bot body" + signal slot.                           |
//| Body: 0.5% risk/trade (stop distance x tick value); daily loss lock |
//| 2% of day-start equity; permanent stop at 7% below start balance    |
//| (FundedNext: 4% daily / 8% max); max 3 entries/week; one position;  |
//| no Friday entries; flat Friday 21:45 server; no entry within 120min |
//| before HIGH-importance USD news; no entry while spread > max (waits |
//| until 04:00 server, then skips the day); refuses non-demo accounts. |
//| Signal v1 = M66 gold 10-day breakout, stop/target 2xATR14.          |
//| M66 status: FAILED at sealed costs (061e82bd); at FundedNext-like   |
//| costs +$2,071 2010-24 but only +$264 2018-24. UNPROVEN: demo only.  |
//| Log: MQL5\Files\TRILLZZ_OPUS\fn_body\events.csv                     |
//+------------------------------------------------------------------+
#property copyright "TRILLZZ research (demo only)"
#property version   "2.00"
#include <Trade\Trade.mqh>

input double InpRiskPct          = 0.5;    // risk per trade, % of balance
input double InpDailyLossPct     = 2.0;    // internal daily loss lock (FundedNext limit 4%)
input double InpMaxTotalLossPct  = 7.0;    // permanent stop below start balance (FundedNext limit 8%)
input int    InpMaxTradesPerWeek = 3;
input string InpFridayFlat       = "21:45";// server time
input int    InpNewsMinutes      = 120;    // no entry this many minutes before a high-importance USD event
input double InpMaxSpread        = 0.50;   // price units (gold $0.50); wait for a normal spread after rollover
input string InpEntryCutoff      = "04:00";// server time; no entry after this on the signal's entry day
input int    InpLookback         = 10;
input int    InpAtrPeriod        = 14;
input double InpStopAtr          = 2.0;
input double InpTargetAtr        = 2.0;
input long   InpMagic            = 66001;

CTrade trade;
int    atrHandle = INVALID_HANDLE;
datetime decidedDay = 0, lockedDay = 0, dayStartTime = 0;
double dayStartEquity = 0, startBalance = 0;
int    pendingDir = 0; double pendingAtr = 0;
string GV_START = "TRILLZZ_FN66_START_BALANCE", GV_HALT = "TRILLZZ_FN66_HALTED";

void Log(string ev, string detail)
  {
   int h = FileOpen("TRILLZZ_OPUS\\fn_body\\events.csv", FILE_READ|FILE_WRITE|FILE_TXT|FILE_ANSI|FILE_SHARE_READ);
   if(h == INVALID_HANDLE) return;
   FileSeek(h, 0, SEEK_END);
   if(FileTell(h) == 0) FileWriteString(h, "server_time,event,symbol,detail\r\n");
   FileWriteString(h, TimeToString(TimeCurrent(), TIME_DATE|TIME_SECONDS) + "," + ev + "," + _Symbol + "," + detail + "\r\n");
   FileClose(h);
  }

int OnInit()
  {
   if(AccountInfoInteger(ACCOUNT_TRADE_MODE) != ACCOUNT_TRADE_MODE_DEMO) { Print("TRILLZZ_FN_SafeBody: not a demo account - refusing."); return(INIT_FAILED); }
   atrHandle = iATR(_Symbol, PERIOD_D1, InpAtrPeriod);
   if(atrHandle == INVALID_HANDLE) return(INIT_FAILED);
   if(!GlobalVariableCheck(GV_START)) GlobalVariableSet(GV_START, AccountInfoDouble(ACCOUNT_BALANCE));
   startBalance = GlobalVariableGet(GV_START);
   trade.SetExpertMagicNumber(InpMagic);
   EventSetTimer(30);
   Log("INIT", StringFormat("v2 risk=%.2f%% daily=%.1f%% maxloss=%.1f%% start=%.2f maxwk=%d maxspread=%.2f", InpRiskPct, InpDailyLossPct, InpMaxTotalLossPct, startBalance, InpMaxTradesPerWeek, InpMaxSpread));
   return(INIT_SUCCEEDED);
  }

void OnDeinit(const int reason) { EventKillTimer(); if(atrHandle != INVALID_HANDLE) IndicatorRelease(atrHandle); Log("DEINIT", IntegerToString(reason)); }

datetime DayStart(datetime t) { return(t - (t % 86400)); }

bool HasPosition()
  {
   for(int i = PositionsTotal() - 1; i >= 0; i--)
      if(PositionGetTicket(i) > 0 && PositionGetInteger(POSITION_MAGIC) == InpMagic && PositionGetString(POSITION_SYMBOL) == _Symbol) return(true);
   return(false);
  }

void CloseAll(string why)
  {
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong tk = PositionGetTicket(i);
      if(tk > 0 && PositionGetInteger(POSITION_MAGIC) == InpMagic && PositionGetString(POSITION_SYMBOL) == _Symbol)
         if(trade.PositionClose(tk)) Log("CLOSE", why + " ticket=" + IntegerToString((long)tk));
     }
  }

int EntriesThisWeek()
  {
   MqlDateTime s; TimeToStruct(TimeCurrent(), s);
   datetime monday = DayStart(TimeCurrent()) - ((s.day_of_week + 6) % 7) * 86400;
   if(!HistorySelect(monday, TimeCurrent())) return(0);
   int n = 0;
   for(int i = HistoryDealsTotal() - 1; i >= 0; i--)
     {
      ulong d = HistoryDealGetTicket(i);
      if(HistoryDealGetInteger(d, DEAL_MAGIC) == InpMagic && HistoryDealGetInteger(d, DEAL_ENTRY) == DEAL_ENTRY_IN) n++;
     }
   return(n);
  }

bool NewsSoon()
  {
   MqlCalendarValue v[];
   int n = CalendarValueHistory(v, TimeCurrent(), TimeCurrent() + InpNewsMinutes * 60, NULL, "USD");
   for(int i = 0; i < n; i++)
     {
      MqlCalendarEvent e;
      if(CalendarEventById(v[i].event_id, e) && e.importance == CALENDAR_IMPORTANCE_HIGH) return(true);
     }
   return(false);
  }

// ---- signal slot (v1 = M66 breakout). Returns +1 buy, -1 sell, 0 none; sets atr.
int Signal(double &atr)
  {
   double a[]; if(CopyBuffer(atrHandle, 0, 1, 1, a) != 1) return(0);
   atr = a[0];
   double c1 = iClose(_Symbol, PERIOD_D1, 1);
   int hi = iHighest(_Symbol, PERIOD_D1, MODE_HIGH, InpLookback, 2);
   int lo = iLowest(_Symbol, PERIOD_D1, MODE_LOW, InpLookback, 2);
   if(hi < 0 || lo < 0) return(0);
   if(c1 > iHigh(_Symbol, PERIOD_D1, hi)) return(1);
   if(c1 < iLow(_Symbol, PERIOD_D1, lo)) return(-1);
   return(0);
  }

double LotsForRisk(double stopDist)
  {
   double tv = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE_LOSS), ts = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   double step = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP), vmin = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   if(tv <= 0 || ts <= 0 || step <= 0) return(0);
   double riskMoney = AccountInfoDouble(ACCOUNT_BALANCE) * InpRiskPct / 100.0;
   double lots = MathFloor(riskMoney / (stopDist / ts * tv) / step) * step;
   return(lots >= vmin ? lots : 0);
  }

void OnTimer()
  {
   datetime now = TimeCurrent();
   MqlDateTime s; TimeToStruct(now, s);
   datetime today = DayStart(now);
   double eq = AccountInfoDouble(ACCOUNT_EQUITY);
   if(today != dayStartTime) { dayStartTime = today; dayStartEquity = eq; pendingDir = 0; }
   // permanent max-loss stop
   if(GlobalVariableCheck(GV_HALT) || eq <= startBalance * (1 - InpMaxTotalLossPct / 100.0))
     {
      if(!GlobalVariableCheck(GV_HALT)) { GlobalVariableSet(GV_HALT, 1); CloseAll("max loss stop"); Log("HALT", "permanent max-loss stop"); }
      return;
     }
   // daily loss lock
   if(lockedDay != today && eq <= dayStartEquity * (1 - InpDailyLossPct / 100.0))
     { CloseAll("daily loss stop"); lockedDay = today; Log("LOCK", "daily loss stop hit"); }
   // Friday flat
   if(s.day_of_week == 5 && TimeToString(now, TIME_MINUTES) >= InpFridayFlat) { if(HasPosition()) CloseAll("Friday flat"); return; }
   if(lockedDay == today || s.day_of_week == 5 || s.day_of_week == 0 || s.day_of_week == 6) return;
   // decide once per day
   if(decidedDay != today)
     {
      decidedDay = today; pendingDir = 0;
      MqlDateTime y; TimeToStruct(iTime(_Symbol, PERIOD_D1, 1), y);
      if(y.day_of_week == 5 || HasPosition()) return;
      if(EntriesThisWeek() >= InpMaxTradesPerWeek) { Log("SKIP", "weekly cap"); return; }
      pendingDir = Signal(pendingAtr);
      if(pendingDir != 0) Log("SIGNAL", StringFormat("dir=%d atr=%.2f", pendingDir, pendingAtr));
     }
   if(pendingDir == 0 || HasPosition()) return;
   if(TimeToString(now, TIME_MINUTES) > InpEntryCutoff) { Log("SKIP", "no normal spread before cutoff"); pendingDir = 0; return; }
   double spread = SymbolInfoDouble(_Symbol, SYMBOL_ASK) - SymbolInfoDouble(_Symbol, SYMBOL_BID);
   if(spread > InpMaxSpread) return;                         // wait for the rollover spike to pass
   if(NewsSoon()) { Log("SKIP", "high-importance USD news soon"); pendingDir = 0; return; }
   double stopDist = InpStopAtr * pendingAtr, lots = LotsForRisk(stopDist);
   if(lots <= 0) { Log("SKIP", "min lot exceeds risk"); pendingDir = 0; return; }
   int dir = pendingDir; pendingDir = 0;
   double px = dir > 0 ? SymbolInfoDouble(_Symbol, SYMBOL_ASK) : SymbolInfoDouble(_Symbol, SYMBOL_BID);
   double sl = px - dir * stopDist, tp = px + dir * InpTargetAtr * pendingAtr;
   int dg = (int)SymbolInfoInteger(_Symbol, SYMBOL_DIGITS);
   bool ok = dir > 0 ? trade.Buy(lots, _Symbol, 0, NormalizeDouble(sl, dg), NormalizeDouble(tp, dg), "M66")
                     : trade.Sell(lots, _Symbol, 0, NormalizeDouble(sl, dg), NormalizeDouble(tp, dg), "M66");
   Log(ok ? "OPEN" : "OPEN_FAIL", StringFormat("dir=%d lots=%.2f spread=%.2f atr=%.2f sl=%.2f tp=%.2f ret=%d", dir, lots, spread, pendingAtr, sl, tp, (int)trade.ResultRetcode()));
  }

void OnTick() {}
