#property strict
#property version "1.00"
#property tester_file "tb04-005-lock-buy.csv"
#property tester_file "tb04-005-lock-sell.csv"
#include "Journal005.mqh"

// Isolated paper fixture only. No broker order API or shared state.
input string RunId="replace-with-a-fresh-run-id";
const long INITIAL=500000, COMMISSION=70, SLIP=3, HOLD=60000, AGE=1000, CENTS_PER_POINT=10;

int QuickFlags(const long strict_cents,const long exact_cents,const long positive_cents)
  {
   if(strict_cents<0 || exact_cents<0 || positive_cents<0 || positive_cents>1000000000000 ||
      strict_cents>positive_cents || exact_cents>positive_cents-strict_cents)
      return -1;
   if(positive_cents==0)
      return 0;
   int flags=(exact_cents>0 ? 4 : 0);
   if(strict_cents*5>=positive_cents) flags|=1;
   if(strict_cents*10>=positive_cents*3) flags|=2;
   return flags;
  }

bool RunFixture(const string name)
  {
   TjPaperJournal journal;
   const string prefix="tb04-005-"+RunId+"-"+name;
   if(FileIsExist(prefix+"-fills.csv") || !journal.Begin(prefix))
     {
      Print("TB04-005 reconciliation required; no paper fills authorised");
      return false;
     }
   const int input=FileOpen("tb04-005-lock-"+name+".csv",FILE_READ|FILE_CSV|FILE_ANSI,',');
   if(input==INVALID_HANDLE)
      return false;
   const int out=FileOpen(prefix+"-fills.csv",FILE_WRITE|FILE_CSV|FILE_ANSI,',');
   if(out==INVALID_HANDLE)
     {
      FileClose(input);
      return false;
     }
   FileWrite(out,"time_ms","event","price_points","fee_cents","pnl_cents","balance_cents","equity_cents");
   const bool buy=(name=="buy");
   long cash=INITIAL, bid=0, ask=0, quote_ms=0, last_ms=0, opened=0, entry=0, stop=0;
   bool open=false, seen=false, pending=false, complete=false, valid=true, quote_executable=false;
   while(valid && !FileIsEnding(input))
     {
      const long when=StringToInteger(FileReadString(input));
      const string event=FileReadString(input);
      const long qb=StringToInteger(FileReadString(input)), qa=StringToInteger(FileReadString(input));
      const bool online=StringToInteger(FileReadString(input))==1;
      const bool fresh=StringToInteger(FileReadString(input))==1;
      const bool executable=StringToInteger(FileReadString(input))==1;
      const long level=StringToInteger(FileReadString(input));
      if(when<=0 || when<last_ms)
        { valid=false;break; }
      last_ms=when;
      if(event=="quote")
        {
         bid=online && fresh && qb>0 && qa>=qb ? qb : 0;
         ask=bid>0 ? qa : 0;
         quote_ms=when;
         quote_executable=bid>0 && executable;
         if(open && bid>0 && (buy ? bid<=stop : ask>=stop))
           {
            pending=true;
            if(!journal.Record("intent","STOP_PENDING",when,0,cash))
              {valid=false;break;}
           }
         if(open && pending && bid>0 && executable)
           {
            const long exit_price=buy ? bid-SLIP : ask+SLIP;
            if(exit_price<=0 || !journal.Record("intent","CLOSE_UNCERTAIN",when,exit_price,cash))
              {valid=false;break;}
            const long gross=(buy ? exit_price-entry : entry-exit_price)*CENTS_PER_POINT;
            const long next_cash=cash+gross-COMMISSION;
            if(!journal.Record("intent","CLOSED",when,exit_price,next_cash))
              {valid=false;break;}
            cash=next_cash;open=false;pending=false;complete=true;
            if(FileWrite(out,when,"stop",exit_price,-COMMISSION,gross,cash,cash)==0)
              {valid=false;break;}
           }
        }
      else if(event=="open" && !open && !seen && !pending && quote_executable && when-quote_ms<=AGE)
        {
         const long proposed=buy ? ask+SLIP : bid-SLIP;
         if(level<=0 || (buy ? level>=bid : level<=ask) || proposed<=0 ||
            !journal.Record("intent","RESERVED",when,proposed,cash))
           {valid=false;break;}
         const long next_cash=cash-COMMISSION;
         if(!journal.Record("intent","OPEN",when,proposed,next_cash))
           {valid=false;break;}
         seen=true;open=true;opened=when;entry=proposed;stop=level;cash=next_cash;
         const long floating=(buy ? bid-entry : entry-ask)*CENTS_PER_POINT;
         if(FileWrite(out,when,"open",entry,-COMMISSION,0,cash,cash+floating)==0)
           {valid=false;break;}
        }
      else if(event=="discretionary" && open && when-opened<HOLD)
         Print("TB04-005 discretionary request denied before minimum hold");
      else if(event=="flatten" && open)
        {
         pending=true;
         if(!journal.Record("intent","STOP_PENDING",when,0,cash))
           {valid=false;break;}
        }
      else if(event!="open" && event!="discretionary")
        {valid=false;break;}
     }
   FileClose(out);FileClose(input);
   if(!valid || !complete)
      Print("TB04-005 incomplete paper ledger; reconciliation required");
   return valid && complete;
  }

int OnInit()
  {
   if(!MQLInfoInteger(MQL_TESTER) || MQLInfoInteger(MQL_OPTIMIZATION) ||
      RunId=="replace-with-a-fresh-run-id" || StringLen(RunId)<8 || StringLen(RunId)>48)
      return INIT_FAILED;
   for(int i=0;i<StringLen(RunId);i++)
     {
      ushort c=StringGetCharacter(RunId,i);
      if(!((c>='0' && c<='9') || (c>='a' && c<='z') || c=='-'))
         return INIT_FAILED;
     }
   // Strict 40%, inclusive 50%: review cannot erase definite warning/threshold.
   if(QuickFlags(4000,1000,10000)!=7)
      return INIT_FAILED;
   const bool long_ok=RunFixture("buy");
   const bool short_ok=RunFixture("sell");
   return long_ok && short_ok ? INIT_SUCCEEDED : INIT_FAILED;
  }
double OnTester() { return 1.0; }
