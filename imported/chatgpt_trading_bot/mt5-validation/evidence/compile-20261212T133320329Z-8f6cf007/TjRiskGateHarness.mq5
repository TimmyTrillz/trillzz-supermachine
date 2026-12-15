#property version "1.00"
#include "RiskGate.mqh"

int failed=0;
int checked=0;
long ticks_seen=0;
long bid_ask_ticks=0;

void Expect(const string name,const TjRiskDecision actual,const TjRiskDecision expected)
  {
   checked++;
   if(actual==expected)
      return;
   failed++;
   PrintFormat("TJ_RISK_FAIL %s actual=%d expected=%d",name,actual,expected);
  }

int OnInit()
  {
   if(!MQLInfoInteger(MQL_TESTER) || MQLInfoInteger(MQL_OPTIMIZATION))
      return INIT_FAILED;

   TjRiskLimits limits={500000,20000,40000,1000,15000,8000,1500,0.0005};
   TjRiskSnapshot baseline={500000,500000,500000,3000,2000,20261212,20261212,
                            true,true,false,200000,199500,1.10000,1.10020};
   TjRiskSnapshot state=baseline;

   Expect("normal",TjEvaluateRisk(limits,state,2000),TJ_RISK_ALLOW);
   Expect("invalid proposed risk",TjEvaluateRisk(limits,state,0),TJ_RISK_INVALID_INPUT);

   state.connected=false;
   Expect("disconnected",TjEvaluateRisk(limits,state,2000),TJ_RISK_UNRECONCILED);
   state=baseline;
   state.reconciled=false;
   Expect("restart before reconciliation",TjEvaluateRisk(limits,state,2000),TJ_RISK_UNRECONCILED);
   state=baseline;
   state.server_day=20261213;
   Expect("server midnight",TjEvaluateRisk(limits,state,2000),TJ_RISK_UNRECONCILED);
   state.server_day=20260229;
   state.reconciled_day=20260229;
   Expect("invalid server date",TjEvaluateRisk(limits,state,2000),TJ_RISK_UNRECONCILED);
   state=baseline;
   state.intent_already_reserved=true;
   Expect("duplicate intent",TjEvaluateRisk(limits,state,2000),TJ_RISK_DUPLICATE);

   state=baseline;
   state.quote_ms=198499;
   Expect("stale quote",TjEvaluateRisk(limits,state,2000),TJ_RISK_QUOTE);
   state.quote_ms=200001;
   Expect("future quote",TjEvaluateRisk(limits,state,2000),TJ_RISK_QUOTE);
   state=baseline;
   state.ask=1.10060;
   Expect("wide spread",TjEvaluateRisk(limits,state,2000),TJ_RISK_QUOTE);
   state.ask=1.09990;
   Expect("crossed quote",TjEvaluateRisk(limits,state,2000),TJ_RISK_QUOTE);

   state=baseline;
   state.equity=486000;
   Expect("daily floor equality",TjEvaluateRisk(limits,state,2000),TJ_RISK_DRAWDOWN);
   state.equity++;
   Expect("one cent above protected floor",TjEvaluateRisk(limits,state,2000),TJ_RISK_ALLOW);
   state.opening_balance=470000;
   state.balance=466000;
   Expect("absolute floor uses lower balance",TjEvaluateRisk(limits,state,2000),TJ_RISK_DRAWDOWN);
   state=baseline;
   state.correlated_group_risk=7000;
   state.open_and_pending_risk=7000;
   Expect("correlated exposure",TjEvaluateRisk(limits,state,2000),TJ_RISK_EXPOSURE);
   state=baseline;
   state.open_and_pending_risk=14000;
   Expect("portfolio exposure",TjEvaluateRisk(limits,state,2000),TJ_RISK_EXPOSURE);

   PrintFormat("TJ_RISK_SELFTEST checked=%d failed=%d",checked,failed);
   return failed==0 ? INIT_SUCCEEDED : INIT_FAILED;
  }

void OnTick()
  {
   MqlTick tick;
   ticks_seen++;
   if(SymbolInfoTick(_Symbol,tick) && tick.bid>0 && tick.ask>=tick.bid)
      bid_ask_ticks++;
  }

double OnTester()
  {
   PrintFormat("TJ_RISK_TICKS seen=%I64d valid_bid_ask=%I64d",ticks_seen,bid_ask_ticks);
   return failed==0 ? checked : -failed;
  }
