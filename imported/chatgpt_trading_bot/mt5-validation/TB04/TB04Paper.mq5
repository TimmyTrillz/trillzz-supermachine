#property strict
#property version "1.00"
#property tester_file "tb04-paper-EURUSD.csv"
#property tester_file "tb04-paper-USDJPY.csv"

// Research-only Strategy Tester Math calculations fixture. It reads the exact
// frozen artificial event stream and makes only paper fills in its own memory.
long balance,open_ms,entry,stop,volume;
string position_id,position_side;
long numerator,denominator,commission,slippage,hold_ms,age_cap,spread_cap;
long bid,ask,quote_ms,last_event;
int fills;

long ReadInt(const int h) { return StringToInteger(FileReadString(h)); }

long Pnl(const long points)
  {
   const long cash=points*volume*numerator;
   if(cash<0)
      return -((-cash+denominator/2)/denominator);
   return (cash+denominator/2)/denominator;
  }

void Fill(const int out,const long when,const bool entering,const string reason)
  {
   const bool buy=(entering && position_side=="buy") || (!entering && position_side=="sell");
   const string side=buy?"buy":"sell";
   const long price=buy ? ask+slippage : bid-slippage;
   const long net=entering ? 0 : Pnl(position_side=="buy" ? price-entry : entry-price);
   const long fee=-commission*volume;
   balance+=net+fee;
   FileWrite(out,when,position_id,side,entering?"in":"out",volume,price,fee,net,0,0,balance,reason);
   fills++;
   if(entering)
      entry=price;
   else
      position_id="";
  }

bool RunCase(const string expected_symbol)
  {
   const string prefix="tb04-paper-"+expected_symbol;
   const int input=FileOpen(prefix+".csv",FILE_READ|FILE_CSV|FILE_ANSI,',');
   if(input==INVALID_HANDLE)
      return false;
   const int cfg=FileOpen(prefix+"-config.csv",FILE_WRITE|FILE_CSV|FILE_ANSI,',');
   const int echo=FileOpen(prefix+"-echo.csv",FILE_WRITE|FILE_CSV|FILE_ANSI,',');
   const int out=FileOpen(prefix+"-fills.csv",FILE_WRITE|FILE_CSV|FILE_ANSI,',');
   if(cfg==INVALID_HANDLE || echo==INVALID_HANDLE || out==INVALID_HANDLE)
     {
      FileClose(input);
      if(cfg!=INVALID_HANDLE) FileClose(cfg);
      if(echo!=INVALID_HANDLE) FileClose(echo);
      if(out!=INVALID_HANDLE) FileClose(out);
      return false;
     }
   const string symbol=FileReadString(input);
   const long digits=ReadInt(input),pip_points=ReadInt(input),units_per_lot=ReadInt(input);
   numerator=ReadInt(input); denominator=ReadInt(input); balance=ReadInt(input);
   commission=ReadInt(input); slippage=ReadInt(input);
   const long latency=ReadInt(input);
   hold_ms=ReadInt(input); age_cap=ReadInt(input); spread_cap=ReadInt(input);
   FileWrite(cfg,symbol,digits,pip_points,units_per_lot,numerator,denominator,balance,commission,slippage,latency,hold_ms,age_cap,spread_cap);
   FileWrite(out,"timeMs","id","side","effect","units","pricePoints","commissionCents","profitCents","swapCents","feeCents","balanceCents","reason");
   position_id=""; last_event=0; bid=0; ask=0; quote_ms=0; fills=0;
   bool valid=symbol==expected_symbol && latency==0 && numerator>0 && denominator>0 && pip_points>0 && units_per_lot>0;
   while(valid && !FileIsEnding(input))
     {
      const long timestamp=ReadInt(input);
      const string kind=FileReadString(input);
      const long event_bid=ReadInt(input),event_ask=ReadInt(input),units=ReadInt(input),level=ReadInt(input);
      const string id=FileReadString(input), side=FileReadString(input);
      if(timestamp<last_event || timestamp==0 || (kind!="tick" && kind!="open" && kind!="close"))
        { valid=false; break; }
      last_event=timestamp;
      FileWrite(echo,timestamp,kind,event_bid,event_ask,units,level,id,side);
      if(kind=="tick")
        {
         if(event_bid<=0 || event_ask<event_bid)
           { bid=0; ask=0; continue; }
         bid=event_bid; ask=event_ask; quote_ms=timestamp;
         if(position_id!="" && ((position_side=="buy" && bid<=stop) || (position_side=="sell" && ask>=stop)))
            Fill(out,timestamp,false,"stop");
         continue;
        }
      if(bid<=0 || timestamp-quote_ms>age_cap)
         continue;
      if(kind=="open" && position_id=="" && ask-bid<=spread_cap && units>0 &&
         ((side=="buy" && level<bid) || (side=="sell" && level>ask)))
        {
         position_id=id; position_side=side; stop=level; volume=units; open_ms=timestamp;
         Fill(out,timestamp,true,"scheduled");
        }
      else if(kind=="close" && position_id==id && timestamp-open_ms>=hold_ms)
         Fill(out,timestamp,false,"scheduled");
     }
   FileClose(input); FileClose(cfg); FileClose(echo); FileClose(out);
   PrintFormat("TB04_PAPER symbol=%s fills=%d balance=%I64d valid=%d",symbol,fills,balance,valid);
   return valid && fills==2 && position_id=="";
  }

int OnInit()
  {
   if(!MQLInfoInteger(MQL_TESTER) || MQLInfoInteger(MQL_OPTIMIZATION))
      return INIT_FAILED;
   const bool eur=RunCase("EURUSD");
   const bool jpy=RunCase("USDJPY");
   return eur && jpy ? INIT_SUCCEEDED : INIT_FAILED;
  }
double OnTester() { return 1.0; }
