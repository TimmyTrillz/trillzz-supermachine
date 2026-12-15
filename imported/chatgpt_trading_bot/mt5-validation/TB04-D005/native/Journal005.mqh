#ifndef TB04_JOURNAL_005
#define TB04_JOURNAL_005

// Paper fixture only. On any existing journal, recovering automatic execution
// is prohibited until a separate authoritative receipt reconciles the intent.
// FileFlush/readback are checked as far as the MQL file API permits. This
// source makes no claim of durable media semantics under power loss.
class TjPaperJournal
  {
private:
   string file;
   string stem;
public:
   bool Begin(const string run)
     {
      stem=run;
      file=stem+".journal";
      return !FileIsExist(file) && !FileIsExist(stem+".pending");
     }

   bool Record(const string intent,const string state,const long time_ms,
               const long price,const long balance)
     {
      const string temp=stem+".pending";
      if(FileIsExist(temp))
         return false;
      const string payload=StringFormat("005|%s|%s|%I64d|%I64d|%I64d",intent,state,time_ms,price,balance);
      uchar bytes[], key[], hash[];
      StringToCharArray(payload,bytes,0,WHOLE_ARRAY,CP_UTF8);
      if(CryptEncode(CRYPT_HASH_SHA256,bytes,key,hash)!=32)
         return false;
      string hex="";
      for(int i=0;i<32;i++)
         hex+=StringFormat("%02X",(int)hash[i]);
      const string record=payload+"|"+hex;
      int h=FileOpen(temp,FILE_WRITE|FILE_TXT|FILE_ANSI);
      if(h==INVALID_HANDLE)
         return false;
      const uint written=FileWriteString(h,record);
      FileFlush(h);
      FileClose(h);
      if(written!=StringLen(record) || !FileMove(temp,0,file,FILE_REWRITE))
         return false;
      h=FileOpen(file,FILE_READ|FILE_TXT|FILE_ANSI);
      if(h==INVALID_HANDLE)
         return false;
      const string check=FileReadString(h);
      FileClose(h);
      return check==record;
     }
  };

#endif
