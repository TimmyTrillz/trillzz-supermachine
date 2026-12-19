//+------------------------------------------------------------------+
//|                                         PropFirmChallengeEA.mq5  |
//|   Trend-pullback EA built around prop-firm challenge rules       |
//|   (defaults set for a FundedNext Stellar 2-Step $10,000 account) |
//|                                                                  |
//|   - Hard daily-loss and max-loss guards (stops BEFORE the firm's |
//|     limits, closes everything and locks itself)                  |
//|   - Stops trading when the phase profit target is reached, then  |
//|     optionally pings tiny trades until min days met (default off)|
//|   - Risk-per-trade sizing from the stop distance, shrinks risk   |
//|     when in drawdown and as the target gets close                |
//|   - High-impact news filter (live only), spread, session and     |
//|     Friday filters, minimum hold time (avoids "Quick Strike")    |
//|                                                                  |
//|   No EA can guarantee a pass. Backtest and demo it first.        |
//+------------------------------------------------------------------+
#property copyright "trillz"
#property version   "1.10"
#property description "Prop-firm challenge EA with built-in rule guards"

#include <Trade/Trade.mqh>

enum ENUM_PFC_PHASE
  {
   PFC_PHASE_1 = 0,   // Phase 1 (target 8%)
   PFC_PHASE_2 = 1,   // Phase 2 (target 5%)
   PFC_FUNDED  = 2    // Funded (no target stop)
  };

//--- Challenge rules
input group "=== Challenge rules ==="
input ENUM_PFC_PHASE InpPhase          = PFC_PHASE_1; // Account phase
input double InpInitialBalance         = 10000.0;     // Initial account balance (0 = current balance)
input double InpTargetP1               = 8.0;         // Phase 1 profit target %
input double InpTargetP2               = 5.0;         // Phase 2 profit target %
input double InpDailyStopPct           = 2.0;         // EA daily stop, % of initial (firm limit 5%; owner policy 2%)
input double InpMaxStopPct             = 6.0;         // EA overall stop, % of initial (firm limit 10%; owner policy 6%)
input int    InpResetHourServer        = 0;           // Hour (server time) when the trading day resets
input int    InpMinTradingDays         = 5;           // Minimum trading days per phase
input bool   InpAutoMinDays            = false;       // After target: ping trades until min days met (confirm with FundedNext first)

//--- Risk
input group "=== Risk ==="
input double InpRiskPct                = 0.5;         // Risk per trade, % of balance (owner policy 0.5%)
input double InpDrawdownRiskMult       = 0.5;         // Risk multiplier while below initial balance
input int    InpMaxTradesPerDay        = 3;           // Max new trades per day
input int    InpMaxLossesPerDay        = 2;           // Stop for the day after this many losses
input int    InpMaxSpreadPoints        = 30;          // Max spread in points (0 = off)

//--- Strategy
input group "=== Strategy ==="
input ENUM_TIMEFRAMES InpTrendTF       = PERIOD_H1;   // Trend timeframe
input ENUM_TIMEFRAMES InpEntryTF       = PERIOD_M15;  // Entry timeframe
input int    InpTrendFast              = 50;          // Trend fast EMA
input int    InpTrendSlow              = 200;         // Trend slow EMA
input int    InpEntryEMA               = 21;          // Entry pullback EMA
input int    InpRSIPeriod              = 14;          // RSI period
input double InpRSILongMin             = 45.0;        // Long: RSI above
input double InpRSILongMax             = 70.0;        // Long: RSI below
input int    InpATRPeriod              = 14;          // ATR period
input int    InpSwingBars              = 5;           // Bars for swing stop
input double InpSLBufferATR            = 0.3;         // Stop buffer beyond swing (x ATR)
input double InpSLMinATR               = 1.0;         // Min stop distance (x ATR)
input double InpSLMaxATR               = 3.0;         // Max stop distance (x ATR)
input double InpRR                     = 2.0;         // Take profit (R multiple)
input bool   InpUsePartial             = true;        // Take partial profit
input double InpPartialAtR             = 1.0;         // Partial / breakeven trigger (R)
input double InpPartialPct             = 50.0;        // Partial close %
input double InpTrailATR               = 0.0;         // ATR trail after breakeven (0 = off)

//--- Time filters
input group "=== Time filters (server time) ==="
input int    InpStartHour              = 8;           // Trading start hour
input int    InpEndHour                = 19;          // Trading end hour
input bool   InpFridayClose            = true;        // Close all on Friday
input int    InpFridayCloseHour        = 20;          // Friday close hour
input int    InpFridayNoNewHour        = 15;          // No new trades on Friday after

//--- News filter
input group "=== News filter (live/demo only) ==="
input bool   InpNewsFilter             = true;        // Block entries around high-impact news
input int    InpNewsMinsBefore         = 15;          // Minutes before news
input int    InpNewsMinsAfter          = 15;          // Minutes after news

//--- Misc
input group "=== Misc ==="
input long   InpMagic                  = 260319;      // Magic number (ping trades use +1)
input int    InpMinHoldSec             = 60;          // Min seconds before EA-managed exits
input int    InpSlippagePoints         = 20;          // Max slippage (points)

//--- Globals
CTrade   trade;
int      hTrendFast = INVALID_HANDLE;
int      hTrendSlow = INVALID_HANDLE;
int      hEntryEMA  = INVALID_HANDLE;
int      hRSI       = INVALID_HANDLE;
int      hATR       = INVALID_HANDLE;

double   g_initBal      = 0.0;
int      g_dayKey       = 0;
double   g_dayStartRef  = 0.0;
datetime g_dayStartTime = 0;
bool     g_dayLocked    = false;
bool     g_accLocked    = false;
bool     g_targetHit    = false;
datetime g_lastBarTime  = 0;
string   g_status       = "";
string   g_gvPrefix     = "";

//+------------------------------------------------------------------+
//| Helpers                                                          |
//+------------------------------------------------------------------+
datetime ShiftedTime(datetime t) { return t - (datetime)(InpResetHourServer * 3600); }

int DayKey(datetime t)
  {
   MqlDateTime d;
   TimeToStruct(ShiftedTime(t), d);
   return d.year * 10000 + d.mon * 100 + d.day;
  }

datetime DayStart(datetime t)
  {
   datetime s = ShiftedTime(t);
   return (datetime)(s - (s % 86400)) + (datetime)(InpResetHourServer * 3600);
  }

double TargetPct()
  {
   if(InpPhase == PFC_PHASE_1) return InpTargetP1;
   if(InpPhase == PFC_PHASE_2) return InpTargetP2;
   return 0.0;
  }

double TargetLevel()   { return (TargetPct() > 0.0) ? g_initBal * (1.0 + TargetPct() / 100.0) : 0.0; }
double MaxFloor()      { return g_initBal * (1.0 - InpMaxStopPct / 100.0); }
double DailyFloor()    { return g_dayStartRef - g_initBal * InpDailyStopPct / 100.0; }

bool IsOurMagic(long magic) { return (magic == InpMagic || magic == InpMagic + 1); }

bool GetBuf(int handle, int shift, double &val)
  {
   double b[];
   if(CopyBuffer(handle, 0, shift, 1, b) != 1) return false;
   val = b[0];
   return true;
  }

void SaveState()
  {
   GlobalVariableSet(g_gvPrefix + "daykey", g_dayKey);
   GlobalVariableSet(g_gvPrefix + "dayref", g_dayStartRef);
   GlobalVariableSet(g_gvPrefix + "daylock", g_dayLocked ? 1.0 : 0.0);
   GlobalVariableSet(g_gvPrefix + "acclock", g_accLocked ? 1.0 : 0.0);
   GlobalVariableSet(g_gvPrefix + "tgthit", g_targetHit ? 1.0 : 0.0);
  }

//+------------------------------------------------------------------+
//| Day rollover                                                     |
//+------------------------------------------------------------------+
void CheckNewDay()
  {
   datetime now = TimeCurrent();
   int key = DayKey(now);
   if(key == g_dayKey) return;
   g_dayKey       = key;
   g_dayStartTime = DayStart(now);
   g_dayStartRef  = MathMax(AccountInfoDouble(ACCOUNT_BALANCE), AccountInfoDouble(ACCOUNT_EQUITY));
   g_dayLocked    = false;
   SaveState();
  }

//+------------------------------------------------------------------+
//| Close every position this EA owns on this symbol                 |
//+------------------------------------------------------------------+
void CloseAll(string why)
  {
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong ticket = PositionGetTicket(i);
      if(ticket == 0) continue;
      if(PositionGetString(POSITION_SYMBOL) != _Symbol) continue;
      if(!IsOurMagic(PositionGetInteger(POSITION_MAGIC))) continue;
      if(!trade.PositionClose(ticket, InpSlippagePoints))
         PrintFormat("CloseAll(%s): failed to close #%I64u, retcode %u", why, ticket, trade.ResultRetcode());
     }
   PrintFormat("CloseAll: %s", why);
  }

int CountOurPositions()
  {
   int n = 0;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong ticket = PositionGetTicket(i);
      if(ticket == 0) continue;
      if(PositionGetString(POSITION_SYMBOL) != _Symbol) continue;
      if(IsOurMagic(PositionGetInteger(POSITION_MAGIC))) n++;
     }
   return n;
  }

//+------------------------------------------------------------------+
//| Today's trade and loss counts (this EA, this symbol)             |
//+------------------------------------------------------------------+
void TodayStats(int &trades, int &losses, bool &anyDealToday)
  {
   trades = 0; losses = 0; anyDealToday = false;
   if(!HistorySelect(g_dayStartTime, TimeCurrent() + 60)) return;
   int total = HistoryDealsTotal();
   for(int i = 0; i < total; i++)
     {
      ulong d = HistoryDealGetTicket(i);
      if(d == 0) continue;
      long entry = HistoryDealGetInteger(d, DEAL_ENTRY);
      long type  = HistoryDealGetInteger(d, DEAL_TYPE);
      if(type != DEAL_TYPE_BUY && type != DEAL_TYPE_SELL) continue;
      if(entry == DEAL_ENTRY_IN) anyDealToday = true;          // any symbol/EA counts as a trading day
      if(HistoryDealGetString(d, DEAL_SYMBOL) != _Symbol) continue;
      if(HistoryDealGetInteger(d, DEAL_MAGIC) != InpMagic) continue;
      if(entry == DEAL_ENTRY_IN) trades++;
      else if(entry == DEAL_ENTRY_OUT || entry == DEAL_ENTRY_INOUT)
        {
         double pl = HistoryDealGetDouble(d, DEAL_PROFIT) + HistoryDealGetDouble(d, DEAL_SWAP)
                   + HistoryDealGetDouble(d, DEAL_COMMISSION);
         if(pl < 0.0) losses++;
        }
     }
  }

//+------------------------------------------------------------------+
//| Distinct days with at least one opening deal (whole account)     |
//+------------------------------------------------------------------+
int TradingDays()
  {
   static datetime lastCalc = 0;
   static int cached = 0;
   if(TimeCurrent() - lastCalc < 60 && lastCalc != 0) return cached;
   lastCalc = TimeCurrent();
   int days[];
   int n = 0;
   if(HistorySelect(0, TimeCurrent() + 60))
     {
      int total = HistoryDealsTotal();
      for(int i = 0; i < total; i++)
        {
         ulong d = HistoryDealGetTicket(i);
         if(d == 0) continue;
         if(HistoryDealGetInteger(d, DEAL_ENTRY) != DEAL_ENTRY_IN) continue;
         long type = HistoryDealGetInteger(d, DEAL_TYPE);
         if(type != DEAL_TYPE_BUY && type != DEAL_TYPE_SELL) continue;
         int k = DayKey((datetime)HistoryDealGetInteger(d, DEAL_TIME));
         bool seen = false;
         for(int j = 0; j < n; j++) if(days[j] == k) { seen = true; break; }
         if(!seen) { ArrayResize(days, n + 1); days[n] = k; n++; }
        }
     }
   cached = n;
   return n;
  }

//+------------------------------------------------------------------+
//| Filters                                                          |
//+------------------------------------------------------------------+
bool SpreadOK()
  {
   if(InpMaxSpreadPoints <= 0) return true;
   return SymbolInfoInteger(_Symbol, SYMBOL_SPREAD) <= InpMaxSpreadPoints;
  }

bool SessionOK()
  {
   MqlDateTime t;
   TimeToStruct(TimeCurrent(), t);
   if(t.day_of_week == 0 || t.day_of_week == 6) return false;
   if(t.day_of_week == 5 && t.hour >= InpFridayNoNewHour) return false;
   if(InpStartHour <= InpEndHour) return (t.hour >= InpStartHour && t.hour < InpEndHour);
   return (t.hour >= InpStartHour || t.hour < InpEndHour); // session that wraps midnight
  }

bool NewsBlocked()
  {
   if(!InpNewsFilter || MQLInfoInteger(MQL_TESTER)) return false;
   static datetime lastCheck = 0;
   static bool cached = false;
   datetime now = TimeTradeServer();
   if(now - lastCheck < 60 && lastCheck != 0) return cached;
   lastCheck = now;
   cached = false;
   string cur[2];
   cur[0] = SymbolInfoString(_Symbol, SYMBOL_CURRENCY_BASE);
   cur[1] = SymbolInfoString(_Symbol, SYMBOL_CURRENCY_PROFIT);
   datetime from = now - InpNewsMinsAfter * 60;
   datetime to   = now + InpNewsMinsBefore * 60;
   for(int c = 0; c < 2 && !cached; c++)
     {
      if(cur[c] == "" || (c == 1 && cur[1] == cur[0])) continue;
      MqlCalendarValue vals[];
      int n = CalendarValueHistory(vals, from, to, NULL, cur[c]);
      for(int i = 0; i < n; i++)
        {
         MqlCalendarEvent ev;
         if(CalendarEventById(vals[i].event_id, ev) && ev.importance == CALENDAR_IMPORTANCE_HIGH)
           { cached = true; break; }
        }
     }
   return cached;
  }

//+------------------------------------------------------------------+
//| Lot size from money at risk                                      |
//+------------------------------------------------------------------+
double CalcLots(ENUM_ORDER_TYPE type, double entry, double sl, double riskMoney)
  {
   double pl = 0.0;
   if(!OrderCalcProfit(type, _Symbol, 1.0, entry, sl, pl)) return 0.0;
   double lossPerLot = MathAbs(pl);
   if(lossPerLot <= 0.0) return 0.0;

   double step   = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   double minLot = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double maxLot = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   if(step <= 0.0) step = 0.01;

   double lots = MathFloor((riskMoney / lossPerLot) / step) * step;
   if(lots > maxLot) lots = maxLot;

   double margin = 0.0;
   double free   = AccountInfoDouble(ACCOUNT_MARGIN_FREE);
   while(lots >= minLot && OrderCalcMargin(type, _Symbol, lots, entry, margin) && margin > free * 0.5)
      lots -= step;

   if(lots < minLot - 1e-9) return 0.0;   // min lot would risk too much: skip
   int digits = (int)MathMax(0, MathCeil(-MathLog10(step)));
   return NormalizeDouble(lots, digits);
  }

//+------------------------------------------------------------------+
//| Money to risk on the next trade                                  |
//+------------------------------------------------------------------+
double RiskMoney()
  {
   double bal = AccountInfoDouble(ACCOUNT_BALANCE);
   double eq  = AccountInfoDouble(ACCOUNT_EQUITY);
   double risk = bal * InpRiskPct / 100.0;
   if(bal < g_initBal) risk *= InpDrawdownRiskMult;

   // Only risk what is needed to reach the target (with a floor)
   double tgt = TargetLevel();
   if(tgt > 0.0 && tgt > eq)
     {
      double needed = (tgt - eq) / InpRR * 1.10;
      risk = MathMin(risk, MathMax(needed, g_initBal * 0.0025));
     }

   // Never let one stop-out breach the EA's own daily / overall stops
   double dailyRoom = eq - DailyFloor();
   double maxRoom   = eq - MaxFloor();
   double room = MathMin(dailyRoom, maxRoom) * 0.8;
   if(room < risk) risk = room;

   double minUseful = g_initBal * InpRiskPct / 100.0 * 0.25;
   if(risk < minUseful) return 0.0;
   return risk;
  }

//+------------------------------------------------------------------+
//| Entry signal                                                     |
//+------------------------------------------------------------------+
void CheckEntry()
  {
   if(!SessionOK())      { g_status = "Outside session"; return; }
   if(!SpreadOK())       { g_status = "Spread too wide"; return; }
   if(CountOurPositions() > 0) { g_status = "In a trade"; return; }

   int trades, losses; bool anyToday;
   TodayStats(trades, losses, anyToday);
   if(trades >= InpMaxTradesPerDay) { g_status = "Max trades today"; return; }
   if(losses >= InpMaxLossesPerDay) { g_status = "Max losses today"; return; }
   if(NewsBlocked())     { g_status = "News window"; return; }

   double tf, ts, ema1, rsi1, rsi2, atr;
   if(!GetBuf(hTrendFast, 1, tf) || !GetBuf(hTrendSlow, 1, ts) || !GetBuf(hEntryEMA, 1, ema1) ||
      !GetBuf(hRSI, 1, rsi1) || !GetBuf(hRSI, 2, rsi2) || !GetBuf(hATR, 1, atr)) return;
   if(atr <= 0.0) return;

   MqlRates r[];
   ArraySetAsSeries(r, true);
   if(CopyRates(_Symbol, InpEntryTF, 0, InpSwingBars + 2, r) < InpSwingBars + 2) return;
   double htfClose = iClose(_Symbol, InpTrendTF, 1);

   bool upTrend   = (tf > ts && htfClose > tf);
   bool downTrend = (tf < ts && htfClose < tf);

   double rsiShortMax = 100.0 - InpRSILongMin;   // mirror of long band
   double rsiShortMin = 100.0 - InpRSILongMax;

   bool longSig  = upTrend && r[1].low <= ema1 + 0.1 * atr && r[1].close > ema1 && r[1].close > r[1].open
                   && rsi1 > InpRSILongMin && rsi1 < InpRSILongMax && rsi1 > rsi2;
   bool shortSig = downTrend && r[1].high >= ema1 - 0.1 * atr && r[1].close < ema1 && r[1].close < r[1].open
                   && rsi1 < rsiShortMax && rsi1 > rsiShortMin && rsi1 < rsi2;
   if(!longSig && !shortSig) { g_status = "Waiting for setup"; return; }

   double risk = RiskMoney();
   if(risk <= 0.0) { g_status = "No risk room left today"; return; }

   double point     = SymbolInfoDouble(_Symbol, SYMBOL_POINT);
   int    digits    = (int)SymbolInfoInteger(_Symbol, SYMBOL_DIGITS);
   double stopLevel = SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL) * point;

   trade.SetExpertMagicNumber(InpMagic);
   if(longSig)
     {
      double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
      double swing = r[1].low;
      for(int i = 2; i <= InpSwingBars; i++) swing = MathMin(swing, r[i].low);
      double dist = ask - (swing - InpSLBufferATR * atr);
      dist = MathMax(dist, InpSLMinATR * atr);
      dist = MathMin(dist, InpSLMaxATR * atr);
      dist = MathMax(dist, stopLevel + 2 * point);
      double sl = NormalizeDouble(ask - dist, digits);
      double tp = NormalizeDouble(ask + dist * InpRR, digits);
      double lots = CalcLots(ORDER_TYPE_BUY, ask, sl, risk);
      if(lots <= 0.0) { g_status = "Lot size too small for risk"; return; }
      if(trade.Buy(lots, _Symbol, ask, sl, tp, "PFC long"))
         PrintFormat("BUY %.2f @ %.5f SL %.5f TP %.5f risk $%.2f", lots, ask, sl, tp, risk);
      else
         PrintFormat("BUY failed: %u %s", trade.ResultRetcode(), trade.ResultRetcodeDescription());
     }
   else
     {
      double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
      double swing = r[1].high;
      for(int i = 2; i <= InpSwingBars; i++) swing = MathMax(swing, r[i].high);
      double dist = (swing + InpSLBufferATR * atr) - bid;
      dist = MathMax(dist, InpSLMinATR * atr);
      dist = MathMin(dist, InpSLMaxATR * atr);
      dist = MathMax(dist, stopLevel + 2 * point);
      double sl = NormalizeDouble(bid + dist, digits);
      double tp = NormalizeDouble(bid - dist * InpRR, digits);
      double lots = CalcLots(ORDER_TYPE_SELL, bid, sl, risk);
      if(lots <= 0.0) { g_status = "Lot size too small for risk"; return; }
      if(trade.Sell(lots, _Symbol, bid, sl, tp, "PFC short"))
         PrintFormat("SELL %.2f @ %.5f SL %.5f TP %.5f risk $%.2f", lots, bid, sl, tp, risk);
      else
         PrintFormat("SELL failed: %u %s", trade.ResultRetcode(), trade.ResultRetcodeDescription());
     }
  }

//+------------------------------------------------------------------+
//| After the target: one tiny trade per day until min days are met  |
//+------------------------------------------------------------------+
void PingTrade()
  {
   int trades, losses; bool anyToday;
   TodayStats(trades, losses, anyToday);
   if(anyToday)                 { g_status = "Target hit - today counted"; return; }
   if(CountOurPositions() > 0)  return;
   if(!SessionOK() || !SpreadOK() || NewsBlocked()) { g_status = "Target hit - waiting to ping"; return; }

   double atr;
   if(!GetBuf(hATR, 1, atr) || atr <= 0.0) return;
   double minLot = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double ask    = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   int    digits = (int)SymbolInfoInteger(_Symbol, SYMBOL_DIGITS);
   double sl     = NormalizeDouble(ask - atr, digits);

   // Make sure even a full stop-out keeps us above the target
   double pl = 0.0;
   if(!OrderCalcProfit(ORDER_TYPE_BUY, _Symbol, minLot, ask, sl, pl)) return;
   if(AccountInfoDouble(ACCOUNT_EQUITY) + pl < TargetLevel()) { g_status = "Target hit - no cushion for ping"; return; }

   trade.SetExpertMagicNumber(InpMagic + 1);
   if(trade.Buy(minLot, _Symbol, ask, sl, 0.0, "PFC ping"))
      Print("Ping trade opened to count a trading day");
   trade.SetExpertMagicNumber(InpMagic);
  }

//+------------------------------------------------------------------+
//| Manage open positions: partial, breakeven, trail, ping, Friday    |
//+------------------------------------------------------------------+
void ManagePositions()
  {
   MqlDateTime t;
   TimeToStruct(TimeCurrent(), t);
   bool fridayExit = InpFridayClose && t.day_of_week == 5 && t.hour >= InpFridayCloseHour;

   double atr = 0.0;
   if(InpTrailATR > 0.0) GetBuf(hATR, 1, atr);

   double point  = SymbolInfoDouble(_Symbol, SYMBOL_POINT);
   int    digits = (int)SymbolInfoInteger(_Symbol, SYMBOL_DIGITS);
   double minLot = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double step   = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   if(step <= 0.0) step = 0.01;
   double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   double spread = ask - bid;

   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong ticket = PositionGetTicket(i);
      if(ticket == 0) continue;
      if(PositionGetString(POSITION_SYMBOL) != _Symbol) continue;
      long magic = PositionGetInteger(POSITION_MAGIC);
      if(!IsOurMagic(magic)) continue;

      long   held = (long)(TimeCurrent() - (datetime)PositionGetInteger(POSITION_TIME));
      if(held < InpMinHoldSec) continue;

      if(fridayExit) { trade.PositionClose(ticket, InpSlippagePoints); continue; }

      // Ping trades: close after the hold time
      if(magic == InpMagic + 1)
        {
         if(held >= MathMax(InpMinHoldSec, 120)) trade.PositionClose(ticket, InpSlippagePoints);
         continue;
        }

      long   type = PositionGetInteger(POSITION_TYPE);
      double open = PositionGetDouble(POSITION_PRICE_OPEN);
      double sl   = PositionGetDouble(POSITION_SL);
      double tp   = PositionGetDouble(POSITION_TP);
      double vol  = PositionGetDouble(POSITION_VOLUME);
      if(tp <= 0.0 || InpRR <= 0.0) continue;
      double R = MathAbs(tp - open) / InpRR;       // original stop distance
      if(R <= 0.0) continue;

      if(type == POSITION_TYPE_BUY)
        {
         bool atBE = (sl >= open);
         if(!atBE && bid >= open + R * InpPartialAtR)
           {
            if(InpUsePartial)
              {
               double part = MathFloor(vol * InpPartialPct / 100.0 / step) * step;
               if(part >= minLot && vol - part >= minLot - 1e-9)
                  trade.PositionClosePartial(ticket, part, InpSlippagePoints);
              }
            double be = NormalizeDouble(open + spread, digits);
            if(be < bid) trade.PositionModify(ticket, be, tp);
           }
         else if(atBE && InpTrailATR > 0.0 && atr > 0.0)
           {
            double nsl = NormalizeDouble(bid - atr * InpTrailATR, digits);
            if(nsl > sl + point && nsl < bid) trade.PositionModify(ticket, nsl, tp);
           }
        }
      else
        {
         bool atBE = (sl > 0.0 && sl <= open);
         if(!atBE && ask <= open - R * InpPartialAtR)
           {
            if(InpUsePartial)
              {
               double part = MathFloor(vol * InpPartialPct / 100.0 / step) * step;
               if(part >= minLot && vol - part >= minLot - 1e-9)
                  trade.PositionClosePartial(ticket, part, InpSlippagePoints);
              }
            double be = NormalizeDouble(open - spread, digits);
            if(be > ask) trade.PositionModify(ticket, be, tp);
           }
         else if(atBE && InpTrailATR > 0.0 && atr > 0.0)
           {
            double nsl = NormalizeDouble(ask + atr * InpTrailATR, digits);
            if(nsl < sl - point && nsl > ask) trade.PositionModify(ticket, nsl, tp);
           }
        }
     }
  }

//+------------------------------------------------------------------+
//| On-chart dashboard                                               |
//+------------------------------------------------------------------+
void ShowDashboard()
  {
   double bal = AccountInfoDouble(ACCOUNT_BALANCE);
   double eq  = AccountInfoDouble(ACCOUNT_EQUITY);
   double tgt = TargetLevel();
   string phase = (InpPhase == PFC_PHASE_1) ? "Phase 1" : (InpPhase == PFC_PHASE_2) ? "Phase 2" : "Funded";
   string s = "Prop Firm Challenge EA  |  " + phase + "\n";
   s += StringFormat("Initial: %.2f   Balance: %.2f   Equity: %.2f\n", g_initBal, bal, eq);
   if(tgt > 0.0)
      s += StringFormat("Target: %.2f  (%.1f%% done)\n", tgt, MathMax(0.0, (eq - g_initBal) / (tgt - g_initBal) * 100.0));
   s += StringFormat("Today P/L: %.2f   EA daily stop at equity %.2f\n", eq - g_dayStartRef, DailyFloor());
   s += StringFormat("EA overall stop at equity %.2f\n", MaxFloor());
   s += StringFormat("Trading days: %d / %d\n", TradingDays(), InpMinTradingDays);
   s += "Status: " + g_status;
   Comment(s);
  }

//+------------------------------------------------------------------+
//| Expert initialization                                            |
//+------------------------------------------------------------------+
int OnInit()
  {
   if(InpRR <= 0.0 || InpRiskPct <= 0.0 || InpSwingBars < 2)
     { Print("Invalid inputs"); return INIT_PARAMETERS_INCORRECT; }

   hTrendFast = iMA(_Symbol, InpTrendTF, InpTrendFast, 0, MODE_EMA, PRICE_CLOSE);
   hTrendSlow = iMA(_Symbol, InpTrendTF, InpTrendSlow, 0, MODE_EMA, PRICE_CLOSE);
   hEntryEMA  = iMA(_Symbol, InpEntryTF, InpEntryEMA, 0, MODE_EMA, PRICE_CLOSE);
   hRSI       = iRSI(_Symbol, InpEntryTF, InpRSIPeriod, PRICE_CLOSE);
   hATR       = iATR(_Symbol, InpEntryTF, InpATRPeriod);
   if(hTrendFast == INVALID_HANDLE || hTrendSlow == INVALID_HANDLE || hEntryEMA == INVALID_HANDLE ||
      hRSI == INVALID_HANDLE || hATR == INVALID_HANDLE)
     { Print("Failed to create indicators"); return INIT_FAILED; }

   g_initBal = (InpInitialBalance > 0.0) ? InpInitialBalance : AccountInfoDouble(ACCOUNT_BALANCE);

   trade.SetExpertMagicNumber(InpMagic);
   trade.SetDeviationInPoints(InpSlippagePoints);
   trade.SetTypeFillingBySymbol(_Symbol);

   g_gvPrefix = StringFormat("PFC_%I64d_%I64d_P%d_", AccountInfoInteger(ACCOUNT_LOGIN), InpMagic, (int)InpPhase);

   // Restore today's state after a restart so the daily guard can't be reset by reloading the EA
   g_dayKey = DayKey(TimeCurrent());
   g_dayStartTime = DayStart(TimeCurrent());
   if(GlobalVariableCheck(g_gvPrefix + "daykey") && (int)GlobalVariableGet(g_gvPrefix + "daykey") == g_dayKey)
     {
      g_dayStartRef = GlobalVariableGet(g_gvPrefix + "dayref");
      g_dayLocked   = GlobalVariableGet(g_gvPrefix + "daylock") > 0.5;
     }
   else
     {
      g_dayStartRef = MathMax(AccountInfoDouble(ACCOUNT_BALANCE), AccountInfoDouble(ACCOUNT_EQUITY));
      g_dayLocked   = false;
     }
   g_accLocked = GlobalVariableCheck(g_gvPrefix + "acclock") && GlobalVariableGet(g_gvPrefix + "acclock") > 0.5;
   // Target reached earlier on this account/phase: stay stopped after a restart
   g_targetHit = GlobalVariableCheck(g_gvPrefix + "tgthit") && GlobalVariableGet(g_gvPrefix + "tgthit") > 0.5;
   SaveState();

   g_status = "Ready";
   return INIT_SUCCEEDED;
  }

void OnDeinit(const int reason)
  {
   IndicatorRelease(hTrendFast);
   IndicatorRelease(hTrendSlow);
   IndicatorRelease(hEntryEMA);
   IndicatorRelease(hRSI);
   IndicatorRelease(hATR);
   Comment("");
  }

//+------------------------------------------------------------------+
//| Main loop                                                        |
//+------------------------------------------------------------------+
void OnTick()
  {
   CheckNewDay();

   double eq  = AccountInfoDouble(ACCOUNT_EQUITY);
   double bal = AccountInfoDouble(ACCOUNT_BALANCE);

   // 1) Overall loss guard: permanent stop
   if(!g_accLocked && eq <= MaxFloor())
     {
      CloseAll("overall loss guard hit");
      g_accLocked = true;
      SaveState();
     }
   // 2) Daily loss guard: stop until the next trading day
   if(!g_dayLocked && eq <= DailyFloor())
     {
      CloseAll("daily loss guard hit");
      g_dayLocked = true;
      SaveState();
     }
   // 3) Target guard: bank it and stop strategy trading
   double tgt = TargetLevel();
   if(tgt > 0.0 && !g_targetHit && (eq >= tgt || bal >= tgt))
     {
      CloseAll("profit target reached");
      g_targetHit = true;
      SaveState();
     }

   ManagePositions();

   if(g_accLocked)      g_status = "LOCKED: overall loss guard hit";
   else if(g_dayLocked) g_status = "Paused until tomorrow: daily guard hit";
   else if(g_targetHit)
     {
      if(InpAutoMinDays && TradingDays() < InpMinTradingDays) PingTrade();
      else g_status = "TARGET REACHED - stop and request next phase";
     }
   else
     {
      datetime bar = iTime(_Symbol, InpEntryTF, 0);
      if(bar != 0 && bar != g_lastBarTime)
        {
         g_lastBarTime = bar;
         CheckEntry();
        }
     }

   ShowDashboard();
  }
//+------------------------------------------------------------------+
