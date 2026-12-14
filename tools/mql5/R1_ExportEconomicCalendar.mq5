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

datetime ServerToUtc(const datetime srv_ts)
{
   datetime cand3 = srv_ts - 3 * 3600;
   datetime cand2 = srv_ts - 2 * 3600;
   if(IsUsDstUtc(cand3)) return cand3;
   return cand2;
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

   FileWrite(handle,
             "event_id", "occurrence_id", "event_name", "currency", "importance",
             "raw_ts_server", "raw_iso_server", "utc_ts", "utc_iso",
             "time_mode", "provenance", "export_utc_iso");

   string export_iso = FormatIsoUtc(TimeGMT());
   int written = 0;

   for(int i = 0; i < total; i++)
   {
      MqlCalendarEvent ev;
      if(!CalendarEventById(values[i].event_id, ev))
         continue;
      MqlCalendarCountry country;
      if(!CalendarCountryById(ev.country_id, country))
         continue;
      if(InpCurrency != "" && country.currency != InpCurrency)
         continue;

      datetime srv_ts = values[i].time;
      datetime utc_ts = ServerToUtc(srv_ts);
      FileWrite(handle,
                (long)values[i].event_id,
                (long)values[i].id,
                CsvEscape(ev.name),
                country.currency,
                ImportanceToString(ev.importance),
                (long)srv_ts,
                FormatIsoUtc(srv_ts),
                (long)utc_ts,
                FormatIsoUtc(utc_ts),
                TimeModeToString(ev.time_mode),
                "MQL5_CalendarValueHistory_OANDA_Global-Demo-1",
                export_iso);
      written++;
   }

   FileClose(handle);
   PrintFormat("Exported %d %s calendar occurrences to Common\\Files\\%s",
               written, InpCurrency, InpOutputFile);
}
//+------------------------------------------------------------------+
