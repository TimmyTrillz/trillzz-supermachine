//+------------------------------------------------------------------+
//| TrillzzRiskGuard.mqh - FundedNext Stellar Lite $5K guard (draft) |
//| Not compiled/tested yet. Research draft for Search B, 2026-12-12.|
//| Firm rules: daily loss 4% of initial ($200) incl. floating, swap, |
//| commission, reset at server midnight; equity >= $4,600 always;    |
//| >= 2 trading days per phase; a trade at least every 60 days.      |
//| Internal limits are tighter: day guard $180, floor $4,650.        |
//+------------------------------------------------------------------+
#property strict
input double RG_InitialBalance = 5000.0;
input double RG_DailyGuard     = 180.0;   // firm limit 200
input double RG_EquityFloor    = 4650.0;  // firm floor 4600
input int    RG_MaxPositions   = 2;
input int    RG_KeepAliveDays  = 30;      // firm deactivates after 60 days without a trade

double   g_dayStartBalance = 0;   // balance at server midnight (firm uses the higher of balance/equity? check: uses initial-based amount)
datetime g_dayStart = 0;

void RG_OnTick()
{
   datetime now = TimeCurrent();
   MqlDateTime t; TimeToStruct(now, t);
   datetime midnight = now - (t.hour*3600 + t.min*60 + t.sec);
   if(midnight != g_dayStart){ g_dayStart = midnight; g_dayStartBalance = AccountInfoDouble(ACCOUNT_BALANCE); }
   double eq = AccountInfoDouble(ACCOUNT_EQUITY);
   double dayLoss = g_dayStartBalance - eq;           // realized + floating since server midnight
   if(dayLoss >= RG_DailyGuard || eq <= RG_EquityFloor) RG_FlattenAll("guard: dayLoss="+DoubleToString(dayLoss,2)+" eq="+DoubleToString(eq,2));
}

bool RG_CanOpen(double riskUsd)
{
   double eq = AccountInfoDouble(ACCOUNT_EQUITY);
   double dayLoss = g_dayStartBalance - eq;
   double openRisk = RG_OpenRisk();
   if(PositionsTotal() >= RG_MaxPositions) return false;
   if(dayLoss + openRisk + riskUsd > RG_DailyGuard) return false;     // worst case all stops hit today
   if(eq - openRisk - riskUsd < RG_EquityFloor) return false;
   return true;
}

double RG_OpenRisk()
{
   double r = 0;
   for(int i = PositionsTotal()-1; i >= 0; i--)
   {
      ulong tk = PositionGetTicket(i); if(!PositionSelectByTicket(tk)) continue;
      string s = PositionGetString(POSITION_SYMBOL);
      double sl = PositionGetDouble(POSITION_SL), px = PositionGetDouble(POSITION_PRICE_CURRENT), vol = PositionGetDouble(POSITION_VOLUME);
      double tv = SymbolInfoDouble(s, SYMBOL_TRADE_TICK_VALUE), ts = SymbolInfoDouble(s, SYMBOL_TRADE_TICK_SIZE);
      if(sl <= 0 || ts <= 0) { r += 1e6; continue; }                    // no stop = block everything
      r += MathAbs(px - sl)/ts*tv*vol;
   }
   return r;
}

void RG_FlattenAll(string why)
{
   Print("RiskGuard flatten: ", why);
   MqlTradeRequest q; MqlTradeResult res;
   for(int i = PositionsTotal()-1; i >= 0; i--)
   {
      ulong tk = PositionGetTicket(i); if(!PositionSelectByTicket(tk)) continue;
      ZeroMemory(q); ZeroMemory(res);
      q.action = TRADE_ACTION_DEAL; q.position = tk; q.symbol = PositionGetString(POSITION_SYMBOL);
      q.volume = PositionGetDouble(POSITION_VOLUME);
      q.type = (PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY) ? ORDER_TYPE_SELL : ORDER_TYPE_BUY;
      q.price = (q.type == ORDER_TYPE_SELL) ? SymbolInfoDouble(q.symbol, SYMBOL_BID) : SymbolInfoDouble(q.symbol, SYMBOL_ASK);
      q.deviation = 50; q.type_filling = ORDER_FILLING_IOC;
      if(!OrderSend(q, res)) Print("flatten failed ", res.retcode);
   }
}

// Lots for a given $ risk and stop distance (price units); returns 0 if below minimum lot.
double RG_Lots(string s, double riskUsd, double stopDist)
{
   double tv = SymbolInfoDouble(s, SYMBOL_TRADE_TICK_VALUE), ts = SymbolInfoDouble(s, SYMBOL_TRADE_TICK_SIZE);
   double step = SymbolInfoDouble(s, SYMBOL_VOLUME_STEP), vmin = SymbolInfoDouble(s, SYMBOL_VOLUME_MIN);
   if(ts <= 0 || tv <= 0 || stopDist <= 0) return 0;
   double perLot = stopDist/ts*tv;
   double lots = MathFloor(riskUsd/perLot/step)*step;
   return (lots < vmin) ? 0 : lots;
}
