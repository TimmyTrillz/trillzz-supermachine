//+------------------------------------------------------------------+
//| TRILLZZ_RiskV4.mqh  - ACCOUNT_C v4 risk engine (OPUS_100)         |
//| Mirrors outputs/code/risk_policy.py::check_entry_v4 exactly       |
//| (policy sealed 152698d5). Pure decision functions + state         |
//| gathering from the terminal + decision log.                      |
//| All money is in the ACCOUNT currency, as shares of the initial   |
//| balance (USD 5000 -> 120/40/100/300; GBP 5000 -> GBP 120/...).   |
//+------------------------------------------------------------------+
#ifndef TRILLZZ_RISKV4_MQH
#define TRILLZZ_RISKV4_MQH

#define RV4_EPS 1e-9

enum RV4_REASON { RV4_OK=0, RV4_STOP_MISSING=1, RV4_MAX_HOLD_MISSING=2, RV4_SETTLEMENT_WINDOW=3, RV4_TARGET_LOCK=4,
                  RV4_OVERALL_SHUTDOWN=5, RV4_DAILY_PAUSE=6, RV4_MAX_POSITIONS=7, RV4_BRAKE_POSITION_LIMIT=8,
                  RV4_RISK_BUDGET=9, RV4_NOTIONAL_CAP=10 };

string RV4ReasonName(const int r)
  {
   string n[11]={"OK","STOP_MISSING","MAX_HOLD_MISSING","SETTLEMENT_WINDOW","TARGET_LOCK","OVERALL_SHUTDOWN","DAILY_PAUSE",
                 "MAX_POSITIONS","BRAKE_POSITION_LIMIT","RISK_BUDGET","NOTIONAL_CAP"};
   if(r<0 || r>10) return "UNKNOWN";
   return n[r];
  }

struct RV4Policy
  {
   double initial_balance, danger_total, per_trade_max, daily, overall, notional_cap, drawdown_brake_at, finish_brake_within, brake_factor, lot_step;
   int    max_open_plus_pending, min_trading_days, no_entry_hour_a, no_entry_hour_b;
  };

struct RV4State
  {
   double equity, day_pnl, open_stop_risk, pending_stop_risk, floating_loss, realised_loss_cycle, open_pending_notional,
          realised_phase_profit, phase_target;
   int    n_open_plus_pending, trading_days_done;
  };

void RV4MakePolicy(RV4Policy &p,const double initial_balance)
  {
   p.initial_balance=initial_balance;
   p.danger_total=NormalizeDouble(0.024*initial_balance,2);
   p.per_trade_max=NormalizeDouble(0.008*initial_balance,2);
   p.daily=NormalizeDouble(0.02*initial_balance,2);
   p.overall=NormalizeDouble(0.06*initial_balance,2);
   p.notional_cap=NormalizeDouble(1.0*initial_balance,2);
   p.drawdown_brake_at=NormalizeDouble(0.04*initial_balance,2);
   p.finish_brake_within=NormalizeDouble(0.01*initial_balance,2);
   p.brake_factor=0.5; p.lot_step=0.01;
   p.max_open_plus_pending=3; p.min_trading_days=2; p.no_entry_hour_a=0; p.no_entry_hour_b=1;
  }

bool RV4TargetLock(const RV4Policy &p,const RV4State &s)
  { return (s.realised_phase_profit>=s.phase_target-RV4_EPS && s.trading_days_done>=p.min_trading_days); }

int RV4Brakes(const RV4Policy &p,const RV4State &s)
  {
   int nb=0;
   if(p.initial_balance-s.equity>=p.drawdown_brake_at) nb++;
   if(s.phase_target-s.realised_phase_profit<=p.finish_brake_within) nb++;
   return nb;
  }

double RV4Danger(const RV4State &s)
  { return s.open_stop_risk+s.pending_stop_risk+s.floating_loss+s.realised_loss_cycle; }

// remaining budget; fast strategies halve the cap per brake, slow ones keep it (v4)
double RV4Budget(const RV4Policy &p,const RV4State &s,const bool slow)
  {
   double cap=p.per_trade_max;
   if(!slow)
     {
      if(p.initial_balance-s.equity>=p.drawdown_brake_at) cap*=p.brake_factor;
      if(s.phase_target-s.realised_phase_profit<=p.finish_brake_within) cap*=p.brake_factor;
     }
   double daily_left=p.daily+s.day_pnl;
   double total_left=p.overall-(p.initial_balance-s.equity);
   double danger_left=p.danger_total-RV4Danger(s);
   return MathMin(MathMin(cap,daily_left),MathMin(total_left,danger_left));
  }

int RV4TruncInt(const double x) { return (int)(x>=0 ? MathFloor(x) : MathCeil(x)); }   // Python int(): toward zero

// Returns a RV4_REASON; lots is set (>0) only when RV4_OK.
int RV4CheckEntry(const RV4Policy &p,const RV4State &s,const double stop_pips,const double cost_pips,
                  const double pipval_per001,const double notional_per001,const bool slow,
                  const bool has_stop,const bool has_max_hold,const int server_hour,double &lots)
  {
   lots=0.0;
   if(!has_stop || stop_pips<=0) return RV4_STOP_MISSING;
   if(!has_max_hold) return RV4_MAX_HOLD_MISSING;
   if(server_hour==p.no_entry_hour_a || server_hour==p.no_entry_hour_b) return RV4_SETTLEMENT_WINDOW;
   if(RV4TargetLock(p,s)) return RV4_TARGET_LOCK;
   if(p.initial_balance-s.equity>=p.overall) return RV4_OVERALL_SHUTDOWN;
   if(s.day_pnl<=-p.daily) return RV4_DAILY_PAUSE;
   if(slow)
     {
      int nb=RV4Brakes(p,s);
      if(s.n_open_plus_pending>=p.max_open_plus_pending-nb) return (nb==0 ? RV4_MAX_POSITIONS : RV4_BRAKE_POSITION_LIMIT);
     }
   else if(s.n_open_plus_pending>=p.max_open_plus_pending) return RV4_MAX_POSITIONS;
   double budget=RV4Budget(p,s,slow);
   double per001=(stop_pips+cost_pips)*pipval_per001;
   int k=(budget>0 ? RV4TruncInt(budget/per001+RV4_EPS) : 0);
   if(k<1) return RV4_RISK_BUDGET;
   int kn=RV4TruncInt((p.notional_cap-s.open_pending_notional)/notional_per001+RV4_EPS);
   if(kn<k) k=kn;
   if(k<1) return RV4_NOTIONAL_CAP;
   lots=NormalizeDouble(k*p.lot_step,2);
   return RV4_OK;
  }

//+------------------------------------------------------------------+
//| Terminal-side helpers (used by the EA; not by the vector tests)  |
//+------------------------------------------------------------------+
// money (account currency) lost if a position/order of `volume` goes from price_from to price_to
double RV4LossAccount(const string sym,const ENUM_ORDER_TYPE type,const double volume,const double price_from,const double price_to)
  {
   double pr=0.0;
   if(!OrderCalcProfit(type,sym,volume,price_from,price_to,pr)) return 0.0;
   return (pr<0 ? -pr : 0.0);
  }

// value in account currency of 1 pip and of the notional, per 0.01 lot
bool RV4SymbolMoney(const string sym,double &pipval_per001,double &notional_per001)
  {
   double tv=SymbolInfoDouble(sym,SYMBOL_TRADE_TICK_VALUE), ts=SymbolInfoDouble(sym,SYMBOL_TRADE_TICK_SIZE);
   double cs=SymbolInfoDouble(sym,SYMBOL_TRADE_CONTRACT_SIZE), bid=SymbolInfoDouble(sym,SYMBOL_BID);
   int dg=(int)SymbolInfoInteger(sym,SYMBOL_DIGITS);
   double pip=(dg==3 || dg==5) ? 10*SymbolInfoDouble(sym,SYMBOL_POINT) : SymbolInfoDouble(sym,SYMBOL_POINT);
   if(tv<=0 || ts<=0 || cs<=0 || bid<=0) return false;
   pipval_per001=tv*(pip/ts)*0.01;
   double rate=tv/(ts*cs);                       // account currency per 1 unit of profit currency
   notional_per001=cs*0.01*bid*rate;
   return true;
  }

// Builds the risk state from the live demo account. cycle_start: payout-cycle start; phase_start: phase start;
// day_start_equity: equity at the start of the broker day (tracked by the EA); cost_allow_per001: commission+slippage allowance per 0.01 lot.
void RV4GatherState(RV4State &s,const datetime cycle_start,const datetime phase_start,const double phase_target,
                    const double day_start_equity,const double cost_allow_per001)
  {
   s.equity=AccountInfoDouble(ACCOUNT_EQUITY);
   s.day_pnl=s.equity-day_start_equity;
   s.open_stop_risk=0; s.pending_stop_risk=0; s.floating_loss=0; s.open_pending_notional=0; s.n_open_plus_pending=0;
   for(int i=PositionsTotal()-1;i>=0;i--)
     {
      ulong tk=PositionGetTicket(i); if(tk==0) continue;
      string sym=PositionGetString(POSITION_SYMBOL); double vol=PositionGetDouble(POSITION_VOLUME);
      double sl=PositionGetDouble(POSITION_SL);
      ENUM_ORDER_TYPE ot=(PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY) ? ORDER_TYPE_BUY : ORDER_TYPE_SELL;
      double fl=PositionGetDouble(POSITION_PROFIT)+PositionGetDouble(POSITION_SWAP);
      if(fl<0) s.floating_loss+=-fl;
      // stop risk measured from the CURRENT price, so floating loss and stop risk do not double count
      double cur=(ot==ORDER_TYPE_BUY) ? SymbolInfoDouble(sym,SYMBOL_BID) : SymbolInfoDouble(sym,SYMBOL_ASK);
      s.open_stop_risk+=(sl>0 ? RV4LossAccount(sym,ot,vol,cur,sl) : 1e9)+cost_allow_per001*vol/0.01;   // no stop = treated as unlimited
      double pv,np; if(RV4SymbolMoney(sym,pv,np)) s.open_pending_notional+=np*vol/0.01;
      s.n_open_plus_pending++;
     }
   for(int j=OrdersTotal()-1;j>=0;j--)
     {
      ulong tk=OrderGetTicket(j); if(tk==0) continue;
      string sym=OrderGetString(ORDER_SYMBOL); double vol=OrderGetDouble(ORDER_VOLUME_CURRENT);
      double op=OrderGetDouble(ORDER_PRICE_OPEN), sl=OrderGetDouble(ORDER_SL);
      long t=OrderGetInteger(ORDER_TYPE);
      ENUM_ORDER_TYPE ot=(t==ORDER_TYPE_BUY_LIMIT || t==ORDER_TYPE_BUY_STOP || t==ORDER_TYPE_BUY_STOP_LIMIT) ? ORDER_TYPE_BUY : ORDER_TYPE_SELL;
      s.pending_stop_risk+=(sl>0 ? RV4LossAccount(sym,ot,vol,op,sl) : 1e9)+cost_allow_per001*vol/0.01;
      double pv,np; if(RV4SymbolMoney(sym,pv,np)) s.open_pending_notional+=np*vol/0.01;
      s.n_open_plus_pending++;
     }
   // realised losses this cycle (profits do NOT offset: strict reading), realised phase profit, trading days this phase
   s.realised_loss_cycle=0; s.realised_phase_profit=0; s.trading_days_done=0; s.phase_target=phase_target;
   if(HistorySelect(MathMin(cycle_start,phase_start),TimeCurrent()+60))
     {
      string days="";
      for(int d=HistoryDealsTotal()-1;d>=0;d--)
        {
         ulong dk=HistoryDealGetTicket(d); if(dk==0) continue;
         long typ=HistoryDealGetInteger(dk,DEAL_TYPE); if(typ!=DEAL_TYPE_BUY && typ!=DEAL_TYPE_SELL) continue;
         datetime tm=(datetime)HistoryDealGetInteger(dk,DEAL_TIME); long ent=HistoryDealGetInteger(dk,DEAL_ENTRY);
         double net=HistoryDealGetDouble(dk,DEAL_PROFIT)+HistoryDealGetDouble(dk,DEAL_SWAP)+HistoryDealGetDouble(dk,DEAL_COMMISSION);
         if(ent==DEAL_ENTRY_OUT || ent==DEAL_ENTRY_INOUT || ent==DEAL_ENTRY_OUT_BY)
           {
            if(tm>=cycle_start && net<0) s.realised_loss_cycle+=-net;
            if(tm>=phase_start) s.realised_phase_profit+=net;
           }
         else if(tm>=phase_start) s.realised_phase_profit+=HistoryDealGetDouble(dk,DEAL_COMMISSION);   // entry commission
         if(ent==DEAL_ENTRY_IN && tm>=phase_start)
           {
            string key="|"+TimeToString(tm,TIME_DATE)+"|";
            if(StringFind(days,key)<0) { days+=key; s.trading_days_done++; }
           }
        }
     }
  }

//+------------------------------------------------------------------+
//| Decision log: MQL5\Files\TRILLZZ_OPUS\riskv4_log_<YYYYMMDD>.csv   |
//+------------------------------------------------------------------+
void RV4Log(const string event,const string sym,const RV4State &s,const int reason,const double lots,const string note)
  {
   string d=TimeToString(TimeCurrent(),TIME_DATE); StringReplace(d,".","");
   string f="TRILLZZ_OPUS\\riskv4_log_"+d+".csv";
   int h=FileOpen(f,FILE_READ|FILE_WRITE|FILE_TXT|FILE_ANSI|FILE_SHARE_READ);
   if(h==INVALID_HANDLE) { Print("RV4Log: cannot open ",f," err ",GetLastError()); return; }
   if(FileSize(h)==0) FileWriteString(h,"server_time,event,symbol,equity,day_pnl,danger_total,open_plus_pending,realised_phase_profit,trading_days,reason,lots,note\r\n");
   FileSeek(h,0,SEEK_END);
   FileWriteString(h,StringFormat("%s,%s,%s,%.2f,%.2f,%.2f,%d,%.2f,%d,%s,%.2f,%s\r\n",TimeToString(TimeCurrent(),TIME_DATE|TIME_SECONDS),event,sym,
                   s.equity,s.day_pnl,RV4Danger(s),s.n_open_plus_pending,s.realised_phase_profit,s.trading_days_done,RV4ReasonName(reason),lots,note));
   FileClose(h);
  }
#endif
