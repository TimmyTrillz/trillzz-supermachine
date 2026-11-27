//+------------------------------------------------------------------+
//| TRILLZZ_RiskV5.mqh - ACCOUNT_C v5 (OPUS_100). v4 engine + funded   |
//| flag: realised losses count toward the danger total ONLY on a      |
//| funded account. Mirrors risk_policy.py::check_entry_v5.            |
//+------------------------------------------------------------------+
#ifndef TRILLZZ_RISKV5_MQH
#define TRILLZZ_RISKV5_MQH
#include "..\mql5\TRILLZZ_RiskV4.mqh"

int RV5CheckEntry(const RV4Policy &p,const RV4State &s,const double stop_pips,const double cost_pips,
                  const double pipval_per001,const double notional_per001,const bool slow,const bool funded,
                  const bool has_stop,const bool has_max_hold,const int server_hour,double &lots)
  {
   RV4State s2=s;
   if(!funded) s2.realised_loss_cycle=0.0;
   return RV4CheckEntry(p,s2,stop_pips,cost_pips,pipval_per001,notional_per001,slow,has_stop,has_max_hold,server_hour,lots);
  }
#endif
