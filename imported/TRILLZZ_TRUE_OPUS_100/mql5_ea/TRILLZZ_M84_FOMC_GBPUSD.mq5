//+------------------------------------------------------------------+
//| TRILLZZ_M84_FOMC_GBPUSD.mq5  v1  (Expert Advisor, RESEARCH ONLY,   |
//| DEMO/PAPER ONLY - refuses non-demo accounts)                       |
//| *** DOWNGRADED 2026-12-15: failed placebo audit. DO NOT RUN. ***    |
//| Rule (sealed M84 2751cf82 + RA1 e0d195f5, passed W1-W4 2010-2022): |
//|  on each scheduled FOMC statement day: BUY GBPUSD at 02:15 server, |
//|  stop 1.0 x ATR14 (D1, completed days), target 2.0 x ATR14,        |
//|  close at 11:45 New York time (always before the statement).       |
//| Risk: InpRiskPct of balance at the stop. One trade per event.      |
//| Dates: InpFomcDays (statement days, YYYY.MM.DD;...), from the Fed  |
//|  calendar (2027 dates are TENTATIVE - update when confirmed).      |
//| Log: MQL5\Files\TRILLZZ_OPUS\m84\events.csv                         |
//+------------------------------------------------------------------+
#property copyright "TRILLZZ research (research only, demo/paper only)"
#property version   "1.00"
#include <Trade\Trade.mqh>

input string InpFomcDays = "2027.01.27;2027.03.17;2027.04.28;2027.06.09;2027.07.28;2027.09.15;2027.10.27;2027.11.17";
input double InpRiskPct  = 1.0;
input double InpStopAtr  = 1.0;
input double InpTgtAtr   = 2.0;
input int    InpEntryHour = 2;   // server time
input int    InpEntryMin  = 15;
input int    InpExitNyHour = 11; // New York time
input int    InpExitNyMin  = 45;
input long   InpMagic    = 84001;

CTrade trade;
int atrH = INVALID_HANDLE;
datetime doneDay = 0;

void Log(string ev, string d)
  {
   int h = FileOpen("TRILLZZ_OPUS\\m84\\events.csv", FILE_READ|FILE_WRITE|FILE_TXT|FILE_ANSI|FILE_SHARE_READ);
   if(h == INVALID_HANDLE) return;
   FileSeek(h, 0, SEEK_END);
   if(FileTell(h) == 0) FileWriteString(h, "server_time,event,detail\r\n");
   FileWriteString(h, TimeToString(TimeCurrent(), TIME_DATE|TIME_SECONDS) + "," + ev + "," + d + "\r\n");
   FileClose(h);
  }

datetime Day(datetime t) { return t - (t % 86400); }

bool IsFomcDay(datetime serverDay)
  {
   string parts[]; int n = StringSplit(InpFomcDays, ';', parts);
   string d = TimeToString(serverDay, TIME_DATE);
   for(int i = 0; i < n; i++) { string p = parts[i]; StringTrimLeft(p); StringTrimRight(p); if(p == d) return true; }
   return false;
  }

// US DST: second Sunday of March 02:00 local to first Sunday of November 02:00 local
bool UsDst(datetime utc)
  {
   MqlDateTime s; TimeToStruct(utc, s);
   MqlDateTime m; m.year = s.year; m.mon = 3; m.day = 1; m.hour = 0; m.min = 0; m.sec = 0;
   datetime mar1 = StructToTime(m); MqlDateTime w; TimeToStruct(mar1, w);
   datetime start = mar1 + ((7 - w.day_of_week) % 7 + 7) * 86400 + 7 * 3600;      // 2nd Sunday 07:00 UTC
   m.mon = 11; datetime nov1 = StructToTime(m); TimeToStruct(nov1, w);
   datetime end = nov1 + ((7 - w.day_of_week) % 7) * 86400 + 6 * 3600;            // 1st Sunday 06:00 UTC
   return utc >= start && utc < end;
  }

// server datetime of New York hh:mm on the current server day
datetime NyToServer(datetime serverDay, int hh, int mm)
  {
   long srvOffset = (long)(TimeCurrent() - TimeGMT());           // server - UTC, seconds
   srvOffset = (long)MathRound(srvOffset / 3600.0) * 3600;
   datetime approxUtc = serverDay + hh * 3600 + mm * 60 + 5 * 3600;
   int nyOff = UsDst(approxUtc) ? 4 : 5;                          // UTC = NY + nyOff
   return serverDay + hh * 3600 + mm * 60 + nyOff * 3600 + (datetime)srvOffset;
  }

int OnInit()
  {
   if(AccountInfoInteger(ACCOUNT_TRADE_MODE) != ACCOUNT_TRADE_MODE_DEMO) { Print("M84: not a demo account - refusing."); return INIT_FAILED; }
   if(_Symbol != "GBPUSD") Print("M84 warning: attach to GBPUSD (current ", _Symbol, ")");
   atrH = iATR(_Symbol, PERIOD_D1, 14);
   if(atrH == INVALID_HANDLE) return INIT_FAILED;
   trade.SetExpertMagicNumber(InpMagic);
   EventSetTimer(20);
   Log("INIT", "research-only v1 risk=" + DoubleToString(InpRiskPct, 2) + " days=" + InpFomcDays);
   return INIT_SUCCEEDED;
  }

void OnDeinit(const int r) { EventKillTimer(); if(atrH != INVALID_HANDLE) IndicatorRelease(atrH); Log("DEINIT", IntegerToString(r)); }

bool Open()
  {
   for(int i = PositionsTotal() - 1; i >= 0; i--)
      if(PositionGetTicket(i) > 0 && PositionGetInteger(POSITION_MAGIC) == InpMagic) return true;
   return false;
  }

void CloseAll(string why)
  {
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong tk = PositionGetTicket(i);
      if(tk > 0 && PositionGetInteger(POSITION_MAGIC) == InpMagic && trade.PositionClose(tk)) Log("CLOSE", why);
     }
  }

void OnTimer()
  {
   datetime now = TimeCurrent(), today = Day(now);
   if(!IsFomcDay(today)) { if(Open()) CloseAll("not an event day (safety)"); return; }
   datetime tIn = today + InpEntryHour * 3600 + InpEntryMin * 60;
   datetime tOut = NyToServer(today, InpExitNyHour, InpExitNyMin);
   if(now >= tOut) { if(Open()) CloseAll("time exit 11:45 NY"); return; }
   if(doneDay == today || now < tIn || Open()) return;
   if(now >= tIn + 15 * 60) { doneDay = today; Log("SKIP", "entry window missed"); return; }
   doneDay = today;
   double a[]; if(CopyBuffer(atrH, 0, 1, 1, a) != 1) { Log("SKIP", "no ATR"); return; }
   double atr = a[0], ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   double tv = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE_LOSS), ts = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   double step = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP), vmin = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double stopD = InpStopAtr * atr;
   double lots = MathFloor(AccountInfoDouble(ACCOUNT_BALANCE) * InpRiskPct / 100.0 / (stopD / ts * tv) / step) * step;
   if(lots < vmin) { Log("SKIP", "min lot exceeds risk"); return; }
   int dg = (int)SymbolInfoInteger(_Symbol, SYMBOL_DIGITS);
   bool ok = trade.Buy(lots, _Symbol, 0, NormalizeDouble(ask - stopD, dg), NormalizeDouble(ask + InpTgtAtr * atr, dg), "M84");
   Log(ok ? "OPEN" : "OPEN_FAIL", StringFormat("lots=%.2f atr=%.5f exit_server=%s ret=%d", lots, atr, TimeToString(tOut), (int)trade.ResultRetcode()));
  }

void OnTick() {}
