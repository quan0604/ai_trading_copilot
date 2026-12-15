//+------------------------------------------------------------------+
//|                                   R1_ExportEconomicCalendar.mq5  |
//|                          AI Trading Copilot - R1-DATA-002        |
//|   Read-only export of MQL5 Economic Calendar (USD, 2024-12..2026)|
//+------------------------------------------------------------------+
#property copyright "AI Trading Copilot"
#property version   "1.00"
#property script_show_inputs

input datetime InpFromServer = D'2024.12.01 00:00:00';
input datetime InpToServer   = D'2026.01.05 00:00:00';
input string   InpCurrency   = "USD";
input string   InpOutputFile = "R1_CALENDAR_USD_2025.csv";

bool IsUsDstUtc(const datetime utc_ts)
{
   MqlDateTime dt;
   TimeToStruct(utc_ts, dt);
   if(dt.mon < 3 || dt.mon > 11) return false;
   if(dt.mon > 3 && dt.mon < 11) return true;

   MqlDateTime first;
   first.year = dt.year;
   first.mon  = dt.mon;
   first.day  = 1;
   first.hour = 0;
   first.min  = 0;
   first.sec  = 0;
   datetime first_ts = StructToTime(first);
   MqlDateTime first_s;
   TimeToStruct(first_ts, first_s);
   int days_to_sun = (7 - first_s.day_of_week) % 7;

   if(dt.mon == 3)
   {
      int second_sun = 1 + days_to_sun + 7;
      if(dt.day > second_sun) return true;
      if(dt.day < second_sun) return false;
      return (dt.hour >= 7);
   }
   int first_sun = 1 + days_to_sun;
   if(dt.day < first_sun) return true;
   if(dt.day > first_sun) return false;
   return (dt.hour < 6);
}

bool ServerToUtcWithStatus(const datetime srv_ts, const bool in_fold, datetime &utc_ts, string &dst_status)
{
   datetime cand3 = srv_ts - 3 * 3600;
   datetime cand2 = srv_ts - 2 * 3600;
   bool valid3 = IsUsDstUtc(cand3);
   bool valid2 = !IsUsDstUtc(cand2);

   if(valid3 && !valid2)
   {
      utc_ts = cand3;
      dst_status = "OK";
      return true;
   }
   if(valid2 && !valid3)
   {
      utc_ts = cand2;
      dst_status = "OK";
      return true;
   }
   if(valid3 && valid2)
   {
      if(in_fold)
      {
         utc_ts = cand2;
         dst_status = "DST_FOLD_SECOND_PASS";
      }
      else
      {
         utc_ts = cand3;
         dst_status = "DST_FOLD_AMBIGUOUS";
      }
      return true;
   }
   utc_ts = cand2;
   dst_status = "DST_SPRING_FORWARD_GAP";
   return false;
}

string ImportanceToString(const ENUM_CALENDAR_EVENT_IMPORTANCE imp)
{
   switch(imp)
   {
      case CALENDAR_IMPORTANCE_NONE:     return "NONE";
      case CALENDAR_IMPORTANCE_LOW:      return "LOW";
      case CALENDAR_IMPORTANCE_MODERATE: return "MODERATE";
      case CALENDAR_IMPORTANCE_HIGH:     return "HIGH";
   }
   return "UNKNOWN";
}

string TimeModeToString(const ENUM_CALENDAR_EVENT_TIMEMODE mode)
{
   switch(mode)
   {
      case CALENDAR_TIMEMODE_DATETIME:  return "DATETIME";
      case CALENDAR_TIMEMODE_DATE:      return "DATE";
      case CALENDAR_TIMEMODE_NOTIME:    return "NOTIME";
      case CALENDAR_TIMEMODE_TENTATIVE: return "TENTATIVE";
   }
   return "UNKNOWN";
}

string CsvEscape(string s)
{
   StringReplace(s, "\"", "\"\"");
   return "\"" + s + "\"";
}

string FormatIsoUtc(const datetime ts)
{
   MqlDateTime dt;
   TimeToStruct(ts, dt);
   return StringFormat("%04d-%02d-%02dT%02d:%02d:%02dZ",
                       dt.year, dt.mon, dt.day, dt.hour, dt.min, dt.sec);
}

int ServerOffsetHours(const datetime srv_ts, const datetime utc_ts)
{
   return (int)((srv_ts - utc_ts) / 3600);
}

string FormatIsoServer(const datetime ts, const int offset_h)
{
   MqlDateTime dt;
   TimeToStruct(ts, dt);
   string sign = (offset_h >= 0) ? "+" : "-";
   int abs_h = (offset_h >= 0) ? offset_h : -offset_h;
   return StringFormat("%04d-%02d-%02dT%02d:%02d:%02d%s%02d:00",
                       dt.year, dt.mon, dt.day, dt.hour, dt.min, dt.sec, sign, abs_h);
}

void OnStart()
{
   if(AccountInfoInteger(ACCOUNT_TRADE_MODE) != ACCOUNT_TRADE_MODE_DEMO)
   {
      Print("ABORT: R1_ExportEconomicCalendar requires a DEMO account.");
      return;
   }
   string srv = AccountInfoString(ACCOUNT_SERVER);
   if(srv != "OANDA_Global-Demo-1")
   {
      PrintFormat("ABORT: Unexpected server '%s', expected 'OANDA_Global-Demo-1'.", srv);
      return;
   }
   string company = AccountInfoString(ACCOUNT_COMPANY);
   if(company != "OANDA Global Markets Limited")
   {
      PrintFormat("ABORT: Unexpected company '%s', expected 'OANDA Global Markets Limited'.", company);
      return;
   }
   string acct_ccy = AccountInfoString(ACCOUNT_CURRENCY);
   if(acct_ccy != "USD")
   {
      PrintFormat("ABORT: Unexpected account currency '%s', expected 'USD'.", acct_ccy);
      return;
   }

   MqlCalendarValue values[];
   ResetLastError();
   int total = CalendarValueHistory(values, InpFromServer, InpToServer, NULL, InpCurrency);
   if(total < 0)
   {
      PrintFormat("CalendarValueHistory failed: err=%d", GetLastError());
      return;
   }

   int handle = FileOpen(InpOutputFile, FILE_WRITE | FILE_CSV | FILE_COMMON | FILE_ANSI, ',');
   if(handle == INVALID_HANDLE)
   {
      PrintFormat("FileOpen failed for %s: err=%d", InpOutputFile, GetLastError());
      return;
   }

   uint header_bytes = FileWrite(handle,
             "event_id", "occurrence_id", "event_name", "currency", "importance",
             "raw_ts_server", "raw_iso_server", "utc_ts", "utc_iso", "server_offset_h",
             "dst_status", "time_mode", "provenance", "export_utc_iso");
   if(header_bytes == 0)
   {
      PrintFormat("INCOMPLETE: FileWrite header failed for %s: err=%d", InpOutputFile, GetLastError());
      FileClose(handle);
      FileDelete(InpOutputFile, FILE_COMMON);
      return;
   }

   string export_iso = FormatIsoUtc(TimeGMT());
   int written = 0;
   int filtered_currency = 0;
   int event_lookup_errors = 0;
   int country_lookup_errors = 0;
   int write_errors = 0;
   int dst_gap_errors = 0;
   int dst_ambiguity_errors = 0;
   datetime prev_utc_ts = 0;
   bool in_fold = false;

   for(int i = 0; i < total; i++)
   {
      MqlCalendarEvent ev;
      if(!CalendarEventById(values[i].event_id, ev))
      {
         event_lookup_errors++;
         continue;
      }
      MqlCalendarCountry country;
      if(!CalendarCountryById(ev.country_id, country))
      {
         country_lookup_errors++;
         continue;
      }
      if(InpCurrency != "" && country.currency != InpCurrency)
      {
         filtered_currency++;
         continue;
      }

      datetime srv_ts = values[i].time;
      datetime utc_ts = 0;
      string dst_status = "OK";
      if(!ServerToUtcWithStatus(srv_ts, in_fold, utc_ts, dst_status))
      {
         dst_gap_errors++;
         continue;
      }
      if(prev_utc_ts > 0 && utc_ts < prev_utc_ts && !in_fold)
      {
         in_fold = true;
         ServerToUtcWithStatus(srv_ts, true, utc_ts, dst_status);
      }
      if(dst_status == "DST_FOLD_AMBIGUOUS")
      {
         dst_ambiguity_errors++;
         continue;
      }
      prev_utc_ts = utc_ts;
      int offset_h = ServerOffsetHours(srv_ts, utc_ts);
      uint bytes_written = FileWrite(handle,
                (long)values[i].event_id,
                (long)values[i].id,
                CsvEscape(ev.name),
                country.currency,
                ImportanceToString(ev.importance),
                (long)srv_ts,
                FormatIsoServer(srv_ts, offset_h),
                (long)utc_ts,
                FormatIsoUtc(utc_ts),
                offset_h,
                dst_status,
                TimeModeToString(ev.time_mode),
                "MQL5_CalendarValueHistory_OANDA_Global-Demo-1",
                export_iso);
      if(bytes_written == 0)
      {
         write_errors++;
         continue;
      }
      written++;
   }

   FileClose(handle);
   int accounted = written + filtered_currency + event_lookup_errors + country_lookup_errors + write_errors + dst_gap_errors + dst_ambiguity_errors;
   PrintFormat("Calendar summary: total=%d written=%d filtered_currency=%d event_lookup_errors=%d country_lookup_errors=%d write_errors=%d dst_gap_errors=%d dst_ambiguity_errors=%d accounted=%d",
               total, written, filtered_currency, event_lookup_errors, country_lookup_errors, write_errors, dst_gap_errors, dst_ambiguity_errors, accounted);
   if(event_lookup_errors > 0 || country_lookup_errors > 0 || write_errors > 0 || dst_gap_errors > 0 || dst_ambiguity_errors > 0 || accounted != total)
   {
      PrintFormat("INCOMPLETE: calendar export had errors or count mismatch (total=%d accounted=%d)", total, accounted);
      FileDelete(InpOutputFile, FILE_COMMON);
      return;
   }
   PrintFormat("Exported %d %s calendar occurrences to Common\\Files\\%s",
               written, InpCurrency, InpOutputFile);
}
//+------------------------------------------------------------------+
