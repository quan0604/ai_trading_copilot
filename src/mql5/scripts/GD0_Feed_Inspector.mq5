//+------------------------------------------------------------------+
//| GD0_Feed_Inspector.mq5                                           |
//| Read-only feed inventory for GD0-MQL5-003.                       |
//| No order, position, account, or trade-management APIs are used.   |
//+------------------------------------------------------------------+
#property strict
#property script_show_inputs
#property version   "1.00"
#property description "GD0 read-only symbol, M5 OHLC, and local tick-history inventory"

enum ENUM_GD0_SERVER_TZ
  {
   GD0_TZ_NY_CLOSE = 0, // PO confirms broker uses UTC+2 winter / UTC+3 US DST
   GD0_TZ_FIXED    = 1, // PO supplies fixed UTC offset below
   GD0_TZ_UNSET    = 2  // No conversion/history query until PO confirms
  };

input ENUM_GD0_SERVER_TZ InpServerTZ = GD0_TZ_UNSET; // Do not guess broker timezone
input int                InpServerGMT = 99;          // Fixed UTC offset hours; 99 = unset
input int                InpGapReviewMinutes = 60;    // Investigation threshold only; not a missing-data verdict
input string             InpRunId = "";              // Digits only, <=16; empty = local timestamp + sequence

// Fixed scope from the Leader task. End is exclusive: the last included UTC date is 2026-11-27.
const datetime GD0_RANGE_START_UTC = D'2026.01.01 00:00:00';
const datetime GD0_RANGE_END_UTC   = D'2026.11.28 00:00:00';

string g_runId = "";
string g_symbolSafe = "";
string g_specName = "";
string g_m5Name = "";
string g_tickName = "";
string g_gapName = "";
int    g_specHandle = INVALID_HANDLE;
int    g_m5Handle = INVALID_HANDLE;
int    g_tickHandle = INVALID_HANDLE;
int    g_gapHandle = INVALID_HANDLE;

datetime NthSunday(const int year,const int month,const int nth)
  {
   MqlDateTime parts;
   ZeroMemory(parts);
   parts.year=year; parts.mon=month; parts.day=1;
   datetime first=StructToTime(parts);
   MqlDateTime firstParts;
   TimeToStruct(first,firstParts);
   int toSunday=(7-firstParts.day_of_week)%7;
   return first+(toSunday+7*(nth-1))*86400;
  }

bool IsUSDST(const datetime utcTime)
  {
   MqlDateTime parts;
   TimeToStruct(utcTime,parts);
   datetime begin=NthSunday(parts.year,3,2)+7*3600; // 02:00 EST = 07:00 UTC
   datetime end=NthSunday(parts.year,11,1)+6*3600;  // 02:00 EDT = 06:00 UTC
   return (utcTime>=begin && utcTime<end);
  }

bool TimezoneReady()
  {
   if(InpServerTZ==GD0_TZ_NY_CLOSE) return true;
   if(InpServerTZ==GD0_TZ_FIXED) return (InpServerGMT>=-12 && InpServerGMT<=14);
   return false;
  }

int OffsetForServerTime(const datetime serverTime)
  {
   if(InpServerTZ==GD0_TZ_FIXED) return InpServerGMT*3600;
   if(InpServerTZ==GD0_TZ_NY_CLOSE)
      return IsUSDST(serverTime-3*3600) ? 3*3600 : 2*3600;
   return 0;
  }

int OffsetForUtcTime(const datetime utcTime)
  {
   if(InpServerTZ==GD0_TZ_FIXED) return InpServerGMT*3600;
   if(InpServerTZ==GD0_TZ_NY_CLOSE) return IsUSDST(utcTime) ? 3*3600 : 2*3600;
   return 0;
  }

datetime ServerToUTC(const datetime serverTime)
  {
   return serverTime-OffsetForServerTime(serverTime);
  }

datetime UTCToServer(const datetime utcTime)
  {
   return utcTime+OffsetForUtcTime(utcTime);
  }

bool IsAmbiguousFallBackServerTime(const datetime serverTime)
  {
   if(InpServerTZ!=GD0_TZ_NY_CLOSE) return false;
   MqlDateTime parts;
   TimeToStruct(serverTime,parts);
   datetime fallUtc=NthSunday(parts.year,11,1)+6*3600;
   // On UTC+2/UTC+3 NY-close servers this wall-clock hour occurs twice.
   datetime repeatedStart=fallUtc+2*3600;
   datetime repeatedEnd=fallUtc+3*3600;
   return (serverTime>=repeatedStart && serverTime<repeatedEnd);
  }

string Stamp(const datetime timeValue)
  {
   return TimeToString(timeValue,TIME_DATE|TIME_SECONDS);
  }

string StampMsc(const long timeMsc)
  {
   int milli=(int)(timeMsc%1000);
   if(milli<0) milli+=1000;
   return Stamp((datetime)(timeMsc/1000))+"."+StringFormat("%03d",milli);
  }

string UtcStampMsc(const long serverTimeMsc)
  {
   datetime serverSec=(datetime)(serverTimeMsc/1000);
   if(IsAmbiguousFallBackServerTime(serverSec)) return "DST_AMBIGUOUS";
   long utcMsc=((long)ServerToUTC(serverSec))*1000+(serverTimeMsc%1000);
   return StampMsc(utcMsc);
  }

string PriceToString(const double value)
  {
   int digits=(int)SymbolInfoInteger(_Symbol,SYMBOL_DIGITS);
   if(digits<0) digits=0;
   if(digits>16) digits=16;
   return DoubleToString(value,digits);
  }

bool IsDigits(const string value)
  {
   int n=StringLen(value);
   if(n<=0) return false;
   for(int i=0;i<n;i++)
     {
      ushort ch=StringGetCharacter(value,i);
      if(ch<'0' || ch>'9') return false;
     }
   return true;
  }

string SafeSymbolName(const string symbol)
  {
   string safe=symbol;
   StringReplace(safe," ","_");
   StringReplace(safe,".","_");
   StringReplace(safe,"/","_");
   StringReplace(safe,":","_");
   StringReplace(safe,"#","_");
   return safe;
  }

bool AllOutputNamesFree()
  {
   return !FileIsExist(g_specName,FILE_COMMON)
       && !FileIsExist(g_m5Name,FILE_COMMON)
       && !FileIsExist(g_tickName,FILE_COMMON)
       && !FileIsExist(g_gapName,FILE_COMMON);
  }

bool PrepareRunId()
  {
   if(InpRunId!="")
     {
      if(!IsDigits(InpRunId) || StringLen(InpRunId)>16)
        {
         Print("GD0 Feed Inspector: InpRunId must contain digits only and be <=16 characters.");
         return false;
        }
      g_runId=InpRunId;
     }
   else
     {
      MqlDateTime localParts;
      TimeToStruct(TimeLocal(),localParts);
      string base=StringFormat("%04d%02d%02d%02d%02d%02d",localParts.year,localParts.mon,
                               localParts.day,localParts.hour,localParts.min,localParts.sec);
      for(int seq=1;seq<=99;seq++)
        {
         g_runId=base+StringFormat("%02d",seq);
         g_specName="GD0_FEED_"+g_symbolSafe+"_"+g_runId+"_SPEC.csv";
         g_m5Name="GD0_FEED_"+g_symbolSafe+"_"+g_runId+"_M5.csv";
         g_tickName="GD0_FEED_"+g_symbolSafe+"_"+g_runId+"_TICK_CHECK.csv";
         g_gapName="GD0_FEED_"+g_symbolSafe+"_"+g_runId+"_TICK_GAPS.csv";
         if(AllOutputNamesFree()) return true;
        }
      Print("GD0 Feed Inspector: no unused automatic Run ID is available for this second.");
      return false;
     }

   g_specName="GD0_FEED_"+g_symbolSafe+"_"+g_runId+"_SPEC.csv";
   g_m5Name="GD0_FEED_"+g_symbolSafe+"_"+g_runId+"_M5.csv";
   g_tickName="GD0_FEED_"+g_symbolSafe+"_"+g_runId+"_TICK_CHECK.csv";
   g_gapName="GD0_FEED_"+g_symbolSafe+"_"+g_runId+"_TICK_GAPS.csv";
   if(!AllOutputNamesFree())
     {
      Print("GD0 Feed Inspector: output name already exists; refusing to overwrite: ",g_runId);
      return false;
     }
   return true;
  }

void SpecRow(const string key,const string value,const string unit="",const string note="")
  {
   FileWrite(g_specHandle,key,value,unit,note);
  }

bool WriteSymbolSpec(const string historyStatus)
  {
   g_specHandle=FileOpen(g_specName,FILE_WRITE|FILE_CSV|FILE_COMMON|FILE_ANSI,',');
   if(g_specHandle==INVALID_HANDLE)
     {
      Print("GD0 Feed Inspector: cannot create spec file; error=",GetLastError());
      return false;
     }
   FileWrite(g_specHandle,"field","value","unit","note");
   SpecRow("schema_version","1");
   SpecRow("symbol",_Symbol,"","Chart symbol; no account identifier is exported.");
   SpecRow("symbol_path",SymbolInfoString(_Symbol,SYMBOL_PATH));
   SpecRow("symbol_description",SymbolInfoString(_Symbol,SYMBOL_DESCRIPTION));
   SpecRow("base_currency",SymbolInfoString(_Symbol,SYMBOL_CURRENCY_BASE));
   SpecRow("profit_currency",SymbolInfoString(_Symbol,SYMBOL_CURRENCY_PROFIT));
   SpecRow("digits",IntegerToString((long)SymbolInfoInteger(_Symbol,SYMBOL_DIGITS)),"digits");
   SpecRow("point",DoubleToString(SymbolInfoDouble(_Symbol,SYMBOL_POINT),16),"price");
   SpecRow("trade_tick_size",DoubleToString(SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE),16),"price");
   SpecRow("contract_size",DoubleToString(SymbolInfoDouble(_Symbol,SYMBOL_TRADE_CONTRACT_SIZE),8),"units per lot");
   SpecRow("volume_min",DoubleToString(SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN),8),"lots");
   SpecRow("volume_step",DoubleToString(SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP),8),"lots");
   SpecRow("volume_max",DoubleToString(SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX),8),"lots");
   SpecRow("stops_level",IntegerToString((long)SymbolInfoInteger(_Symbol,SYMBOL_TRADE_STOPS_LEVEL)),"points");
   SpecRow("trade_calc_mode",IntegerToString((long)SymbolInfoInteger(_Symbol,SYMBOL_TRADE_CALC_MODE)));
   SpecRow("server_timezone_mode",EnumToString(InpServerTZ),"","Must be confirmed by PO; no broker is selected by this script.");
   SpecRow("server_fixed_utc_offset_hours",IntegerToString(InpServerGMT),"hours","Used only for FIXED; 99 means unset.");
   SpecRow("terminal_connected",TerminalInfoInteger(TERMINAL_CONNECTED) ? "1" : "0");
   SpecRow("history_access_mode","OFFLINE_CACHE_ONLY","","History calls are skipped while connected to avoid implicit history synchronization.");
   SpecRow("history_range_utc_start",Stamp(GD0_RANGE_START_UTC)+"Z");
   SpecRow("history_range_utc_end_exclusive",Stamp(GD0_RANGE_END_UTC)+"Z");
   SpecRow("history_read_status",historyStatus);
   SpecRow("gap_review_threshold_minutes",IntegerToString(InpGapReviewMinutes),"minutes","Investigation threshold only; never a missing-data verdict.");
   SpecRow("account_identifiers","NOT_EXPORTED");
   FileFlush(g_specHandle);
   FileClose(g_specHandle);
   g_specHandle=INVALID_HANDLE;
   return true;
  }

bool OpenHistoryReports()
  {
   g_m5Handle=FileOpen(g_m5Name,FILE_WRITE|FILE_CSV|FILE_COMMON|FILE_ANSI,',');
   g_tickHandle=FileOpen(g_tickName,FILE_WRITE|FILE_CSV|FILE_COMMON|FILE_ANSI,',');
   g_gapHandle=FileOpen(g_gapName,FILE_WRITE|FILE_CSV|FILE_COMMON|FILE_ANSI,',');
   if(g_m5Handle==INVALID_HANDLE || g_tickHandle==INVALID_HANDLE || g_gapHandle==INVALID_HANDLE)
     {
      Print("GD0 Feed Inspector: cannot create one or more history reports; error=",GetLastError());
      if(g_m5Handle!=INVALID_HANDLE) { FileClose(g_m5Handle); g_m5Handle=INVALID_HANDLE; }
      if(g_tickHandle!=INVALID_HANDLE) { FileClose(g_tickHandle); g_tickHandle=INVALID_HANDLE; }
      if(g_gapHandle!=INVALID_HANDLE) { FileClose(g_gapHandle); g_gapHandle=INVALID_HANDLE; }
      return false;
     }
   FileWrite(g_m5Handle,"record_type","bar_open_server","bar_open_utc","bar_close_server","bar_close_utc",
             "open","high","low","close","tick_volume","real_volume","spread_points","note");
   FileWrite(g_tickHandle,"record_type","utc_date","tick_count","first_tick_server","first_tick_utc",
             "last_tick_server","last_tick_utc","largest_gap_seconds","gaps_over_threshold",
             "copyticks_result","last_error","note");
   FileWrite(g_gapHandle,"record_type","gap_start_server","gap_start_utc","gap_end_server","gap_end_utc",
             "gap_milliseconds","crosses_weekend","review_class","note");
   return true;
  }

void WriteSkippedReports(const string status,const string explanation)
  {
   FileWrite(g_m5Handle,"RUN_STATUS","NA","NA","NA","NA","NA","NA","NA","NA","0","0","0",status+": "+explanation);
   FileWrite(g_tickHandle,"RUN_STATUS","NA","0","NA","NA","NA","NA","0","0","NOT_CALLED","0",status+": "+explanation);
   FileWrite(g_gapHandle,"RUN_STATUS","NA","NA","NA","NA","NA","0","NA","NOT_CLASSIFIED",explanation);
  }

void CloseHistoryReports()
  {
   if(g_m5Handle!=INVALID_HANDLE) { FileFlush(g_m5Handle); FileClose(g_m5Handle); g_m5Handle=INVALID_HANDLE; }
   if(g_tickHandle!=INVALID_HANDLE) { FileFlush(g_tickHandle); FileClose(g_tickHandle); g_tickHandle=INVALID_HANDLE; }
   if(g_gapHandle!=INVALID_HANDLE) { FileFlush(g_gapHandle); FileClose(g_gapHandle); g_gapHandle=INVALID_HANDLE; }
  }

bool CrossesWeekend(const datetime serverStart,const datetime serverEnd)
  {
   MqlDateTime startParts,endParts;
   TimeToStruct(serverStart,startParts);
   TimeToStruct(serverEnd,endParts);
   startParts.hour=0; startParts.min=0; startParts.sec=0;
   endParts.hour=0; endParts.min=0; endParts.sec=0;
   datetime day=StructToTime(startParts);
   datetime last=StructToTime(endParts);
   for(;day<=last;day+=86400)
     {
      MqlDateTime parts;
      TimeToStruct(day,parts);
      if(parts.day_of_week==0 || parts.day_of_week==6) return true;
     }
   return false;
  }

int ExportM5Bars()
  {
   datetime startServer=UTCToServer(GD0_RANGE_START_UTC);
   datetime endServerExclusive=UTCToServer(GD0_RANGE_END_UTC);
   datetime endServerInclusive=endServerExclusive-1;
   MqlRates rates[];
   ArraySetAsSeries(rates,false);
   ResetLastError();
   int copied=CopyRates(_Symbol,PERIOD_M5,startServer,endServerInclusive,rates);
   int err=GetLastError();
   if(copied<0)
     {
      FileWrite(g_m5Handle,"QUERY_ERROR","NA","NA","NA","NA","NA","NA","NA","NA","0","0","0",
                "CopyRates result="+IntegerToString(copied)+" error="+IntegerToString(err));
      return copied;
     }
   for(int i=0;i<copied;i++)
     {
      datetime barOpenServer=rates[i].time;
      datetime barOpenUtc=ServerToUTC(barOpenServer);
      datetime barCloseServer=barOpenServer+PeriodSeconds(PERIOD_M5);
      // Close time is elapsed bar duration from the converted open; this avoids a DST jump changing the duration.
      datetime barCloseUtc=barOpenUtc+PeriodSeconds(PERIOD_M5);
      string utcOpen=IsAmbiguousFallBackServerTime(barOpenServer) ? "DST_AMBIGUOUS" : Stamp(barOpenUtc)+"Z";
      string utcClose=IsAmbiguousFallBackServerTime(barCloseServer) ? "DST_AMBIGUOUS" : Stamp(barCloseUtc)+"Z";
      FileWrite(g_m5Handle,"BAR",Stamp(barOpenServer),utcOpen,Stamp(barCloseServer),utcClose,
                PriceToString(rates[i].open),PriceToString(rates[i].high),PriceToString(rates[i].low),
                PriceToString(rates[i].close),IntegerToString(rates[i].tick_volume),
                IntegerToString(rates[i].real_volume),IntegerToString(rates[i].spread),
                "Raw M5 bar from local MT5 history; no strategy rounding applied.");
     }
   return copied;
  }

void ExportTickHistory()
  {
   long totalTicks=0;
   long firstTickMsc=0;
   long lastTickMsc=0;
   long largestGapMs=0;
   long gapsOverThreshold=0;
   long nonMonotonicTimestamps=0;
   int apiErrors=0;
   int emptyUtcDays=0;
   long previousTickMsc=0;
   long thresholdMs=(long)InpGapReviewMinutes*60*1000;

   for(datetime utcDay=GD0_RANGE_START_UTC;utcDay<GD0_RANGE_END_UTC;utcDay+=86400)
     {
      datetime nextUtcDay=utcDay+86400;
      if(nextUtcDay>GD0_RANGE_END_UTC) nextUtcDay=GD0_RANGE_END_UTC;
      datetime serverStart=UTCToServer(utcDay);
      datetime serverEndExclusive=UTCToServer(nextUtcDay);
      long fromMsc=(long)serverStart*1000;
      long toMsc=(long)serverEndExclusive*1000-1; // API boundaries are inclusive; keep the next date out.
      MqlTick ticks[];
      ResetLastError();
      int copied=CopyTicksRange(_Symbol,ticks,COPY_TICKS_ALL,(ulong)fromMsc,(ulong)toMsc);
      int err=GetLastError();
      long dayCount=0;
      long firstDayMsc=0;
      long lastDayMsc=0;
      long dayLargestGapMs=0;
      long dayGapCount=0;
      if(copied<0)
        {
         apiErrors++;
         FileWrite(g_tickHandle,"UTC_DAY",Stamp(utcDay),"0","NA","NA","NA","NA","0","0",
                   IntegerToString(copied),IntegerToString(err),"Query failed; inspect local cache/terminal history.");
        }
      else
        {
         for(int i=0;i<copied;i++)
           {
            long tickMsc=ticks[i].time_msc;
            if(tickMsc<=0) tickMsc=(long)ticks[i].time*1000;
            if(tickMsc<=0) continue;
            dayCount++;
            totalTicks++;
            if(firstTickMsc==0) firstTickMsc=tickMsc;
            lastTickMsc=tickMsc;
            if(firstDayMsc==0) firstDayMsc=tickMsc;
            lastDayMsc=tickMsc;
            if(previousTickMsc>0)
              {
               long gapMs=tickMsc-previousTickMsc;
               if(gapMs<0)
                 {
                  nonMonotonicTimestamps++;
                  FileWrite(g_gapHandle,"TIMESTAMP_ANOMALY",StampMsc(previousTickMsc),UtcStampMsc(previousTickMsc),
                            StampMsc(tickMsc),UtcStampMsc(tickMsc),IntegerToString(gapMs),"UNKNOWN",
                            "TIMESTAMP_ORDER_REVIEW","Non-monotonic time; not classified as a data gap.");
                 }
               else if(gapMs>dayLargestGapMs) dayLargestGapMs=gapMs;
               if(gapMs>largestGapMs) largestGapMs=gapMs;
               if(gapMs>=thresholdMs && gapMs>0)
                 {
                  bool weekend=CrossesWeekend((datetime)(previousTickMsc/1000),(datetime)(tickMsc/1000));
                  string weekendFlag=weekend ? "YES" : "NO";
                  string note=weekend ? "Crosses a Saturday/Sunday; compare with broker quote sessions/holidays." :
                                        "Compare with broker quote sessions/holidays; duration alone is not evidence of missing data.";
                  FileWrite(g_gapHandle,"GAP_REVIEW",StampMsc(previousTickMsc),UtcStampMsc(previousTickMsc),
                            StampMsc(tickMsc),UtcStampMsc(tickMsc),IntegerToString(gapMs),weekendFlag,
                            "INVESTIGATE_NOT_MISSING_VERDICT",note);
                  gapsOverThreshold++;
                  dayGapCount++;
                 }
              }
            previousTickMsc=tickMsc;
           }
         if(dayCount==0) emptyUtcDays++;
         string dayNote=(dayCount==0) ? "NO_TICKS_REVIEW: may be closed, holiday, or absent history; verify broker schedule." : "Observed local ticks; not proof of continuous coverage.";
         FileWrite(g_tickHandle,"UTC_DAY",Stamp(utcDay),IntegerToString(dayCount),
                   (firstDayMsc==0 ? "NA" : StampMsc(firstDayMsc)),
                   (firstDayMsc==0 ? "NA" : UtcStampMsc(firstDayMsc)),
                   (lastDayMsc==0 ? "NA" : StampMsc(lastDayMsc)),
                   (lastDayMsc==0 ? "NA" : UtcStampMsc(lastDayMsc)),
                   IntegerToString(dayLargestGapMs/1000),IntegerToString(dayGapCount),
                   IntegerToString(copied),IntegerToString(err),dayNote);
        }
      PrintFormat("GD0 Feed Inspector: checked UTC date %s, copied=%d, error=%d",Stamp(utcDay),copied,err);
     }

   string rangeNote="Offline local cache only. Gap rows are investigation candidates, not missing-data verdicts.";
   FileWrite(g_tickHandle,"RANGE_SUMMARY","2026-01-01/2026-11-27",IntegerToString(totalTicks),
             (firstTickMsc==0 ? "NA" : StampMsc(firstTickMsc)),
             (firstTickMsc==0 ? "NA" : UtcStampMsc(firstTickMsc)),
             (lastTickMsc==0 ? "NA" : StampMsc(lastTickMsc)),
             (lastTickMsc==0 ? "NA" : UtcStampMsc(lastTickMsc)),IntegerToString(largestGapMs/1000),
             IntegerToString(gapsOverThreshold),"DAILY_COPYTICKSRANGE","0",
             rangeNote+" api_error_days="+IntegerToString(apiErrors)+
             "; empty_utc_days="+IntegerToString(emptyUtcDays)+
             "; non_monotonic_timestamps="+IntegerToString(nonMonotonicTimestamps)+
             "; timezone="+EnumToString(InpServerTZ));
   FileWrite(g_gapHandle,"GAP_SUMMARY","NA","NA","NA","NA","0","NA",
             "INVESTIGATION_ONLY","gap_rows="+IntegerToString(gapsOverThreshold)+
             "; non_monotonic_timestamps="+IntegerToString(nonMonotonicTimestamps)+
             "; review broker sessions, closures, and DST before classifying.");
  }

void OnStart()
  {
   g_symbolSafe=SafeSymbolName(_Symbol);
   if(!PrepareRunId()) return;

   string status="READY_OFFLINE_CACHE_ONLY";
   if(!TimezoneReady()) status=(InpServerTZ==GD0_TZ_FIXED ? "SKIPPED_INVALID_FIXED_OFFSET" : "SKIPPED_SERVER_TIMEZONE_UNCONFIRMED");
   else if(InpGapReviewMinutes<1) status="SKIPPED_INVALID_GAP_THRESHOLD";
   else if(TerminalInfoInteger(TERMINAL_CONNECTED)) status="SKIPPED_TERMINAL_CONNECTED_TO_PREVENT_AUTOSYNC";

   if(!WriteSymbolSpec(status)) return;
   if(!OpenHistoryReports()) return;
   if(status!="READY_OFFLINE_CACHE_ONLY")
     {
      string why=(status=="SKIPPED_SERVER_TIMEZONE_UNCONFIRMED") ?
                 "Set the PO-confirmed server timezone, then rerun." :
                 (status=="SKIPPED_INVALID_FIXED_OFFSET" ? "Set a PO-confirmed fixed UTC offset from -12 to +14." :
                  (status=="SKIPPED_INVALID_GAP_THRESHOLD" ? "Set InpGapReviewMinutes to at least 1; it is only a review threshold." :
                   "History calls were skipped because MT5 is connected. Disconnect before reading local cache."));
      WriteSkippedReports(status,why);
      CloseHistoryReports();
      Print("GD0 Feed Inspector: ",status,". Wrote spec and status reports; no history query was made.");
      Print("GD0 Feed Inspector files: ",g_specName," | ",g_m5Name," | ",g_tickName," | ",g_gapName);
      return;
     }

   int bars=ExportM5Bars();
   ExportTickHistory();
   CloseHistoryReports();
   Print("GD0 Feed Inspector complete. M5 CopyRates result=",bars,
         "; history range UTC [2026-01-01, 2026-11-28); mode=OFFLINE_CACHE_ONLY.");
   Print("GD0 Feed Inspector files: ",g_specName," | ",g_m5Name," | ",g_tickName," | ",g_gapName);
  }
