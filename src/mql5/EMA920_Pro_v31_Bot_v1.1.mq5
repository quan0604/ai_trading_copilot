//+------------------------------------------------------------------+
//|                                     EMA920_Pro_v31_Bot_v1.1.mq5   |
//|  GD0-MQL5-001: EA v1.1 - strategy parity candidate                |
//|  Logic source of truth: baseline/pine/03_EMA_9_20_Cross_Pro_v3.1  |
//|  Scope: PAPER only, Strategy Tester only, M5. No real orders,     |
//|  no external notifications (compiled out, see GD0_* guards).      |
//|  Research aid only - not investment advice.                       |
//+------------------------------------------------------------------+
#property copyright "EMA920 v3.1 MT5 port - GD0 candidate"
#property version   "1.10"
#property description "EMA 9/20 Cross Pro v3.1 - PAPER only, Strategy Tester only, audit CSV"

//--- GD0 guards (compile-time). Do not change in GD0 ----------------
// Real order path. Keep this line commented out in GD0: undefined = real
// order code is compiled out. External notifications (Push/Email/Telegram)
// have no code at all in v1.1, so there is no flag for them.
// #define GD0_ALLOW_REAL_TRADING
#define GD0_REQUIRE_TESTER         1   // 1: refuse to run outside Strategy Tester
#define GD0_REQUIRE_M5             1   // 1: refuse any timeframe other than M5
#define GD0_EA_VERSION             "1.1.0-GD0"

#ifdef GD0_ALLOW_REAL_TRADING
#include <Trade\Trade.mqh>
#endif

#define NA_PRICE       EMPTY_VALUE
#define PIV_EVENT_CAP  80      // Pine: lvP keeps the last 80 pivot events
#define WARMUP_MIN     1500    // EMA seed / warmup requirement (checklist item 2)

//--- enums ----------------------------------------------------------
enum ENUM_PRESET
  {
   PRESET_CUSTOM = 0, // Custom (use inputs below)
   PRESET_A      = 1, // Preset A  V31-A-20261127
   PRESET_B      = 2  // Preset B  V31-B-20261130
  };
enum ENUM_BOT_MODE
  {
   BOT_SIGNAL_PAPER = 0, // PAPER (only allowed mode in GD0)
   BOT_AUTO_TRADE   = 1  // Real orders - REFUSED in GD0
  };
enum ENUM_TRAIL_MODE
  {
   TRAIL_RSTEP = 0, // R-Step
   TRAIL_SWING = 1, // Swing
   TRAIL_ATR   = 2, // ATR
   TRAIL_NONE  = 3  // None
  };
enum ENUM_RUNNER_MODE
  {
   RUNNER_NEXT_ZONE  = 0, // Next zone (Pine: "Vung can ke tiep")
   RUNNER_FIXED_R    = 1, // Fixed R
   RUNNER_TRAIL_ONLY = 2  // Trailing only
  };
enum ENUM_SERVER_TZ
  {
   SRV_TZ_NY_CLOSE = 0, // Broker server: GMT+2 winter / GMT+3 US DST (NY-close convention)
   SRV_TZ_FIXED    = 1  // Fixed offset from InpServerGMT
  };

//--- inputs ---------------------------------------------------------
// Preset A/B override every "config" input below. Inputs that are not
// part of configs/02_CONFIG_PRESETS.json (server time, log) still apply.
input group "0. Mode / preset"
input ENUM_PRESET   InpPreset     = PRESET_CUSTOM;       // Preset (A/B frozen from JSON)
input ENUM_BOT_MODE InpMode       = BOT_SIGNAL_PAPER;    // Mode (PAPER only)
input int           InpCalcBars   = 1500;                // Bars loaded for indicators (>= 1500)

input group "1. EMA & signal"
input int  InpFastLen    = 9;     // EMA fast
input int  InpSlowLen    = 20;    // EMA slow
input int  InpSigWindow  = 3;     // Confirmation window after cross (bars)
input bool InpNeedBeyond = false; // Candle must close beyond both EMAs, same colour
input bool InpAllowLong  = true;  // Allow long
input bool InpAllowShort = true;  // Allow short
input bool InpExitOnOpp  = false; // Exit on opposite cross - NOT SUPPORTED (must be false)

input group "2. Capital & risk"
input double InpRiskPct      = 0.75;  // Risk per trade (% of equity base)
input bool   InpCompound     = true;  // Compound on equity
input double InpFixedCapital = 2500;  // Initial capital (USD)
input int    InpSlipTicks    = 5;     // Model slippage (ticks)
input double InpQtyStepIn    = 0;     // Lot step (0 = symbol volume step)
input double InpFeePerLot    = 0;     // Fee reserve (USD/lot) - NOT SUPPORTED (must be 0)
input double InpExtraStopPx  = 0;     // Extra stop distance (price) - NOT SUPPORTED (must be 0)

input group "3. Stop loss (swing)"
input int    InpSwingStr   = 2;    // Swing strength (bars each side)
input int    InpSlLookback = 15;   // Swing search lookback (bars)
input double InpSlBufATR   = 0.10; // Buffer beyond swing (x ATR)
input double InpMinSLATR   = 0.50; // Minimum SL (x ATR)
input double InpMaxSLATR   = 2.50; // Maximum SL (x ATR)
input int    InpAtrLen     = 14;   // ATR length (RMA, as Pine ta.atr)

input group "4. Filters"
input bool   InpUseChop   = true;    // Choppiness filter
input double InpChopMax   = 55.0;    // Choppiness max
input int    InpChopLen   = 14;      // Choppiness length
input bool   InpUseWhip   = true;    // Whipsaw filter
input int    InpMaxPrevX  = 1;       // Max previous crosses
input int    InpWhipLen   = 20;      // Whipsaw window (bars)
input bool   InpUseSep    = true;    // EMA separation filter
input double InpSepMin    = 0.05;    // Minimum EMA separation (x ATR)
input bool   InpUseTrend  = true;    // Trend filter (EMA long)
input int    InpTrendLen  = 200;     // Trend EMA length
input bool   InpUseSess   = true;    // Session filter
input string InpSessStart = "06:00"; // Session start HH:MM (bar open)
input string InpSessEnd   = "23:30"; // Session end HH:MM (exclusive; 00:00 = midnight)
input int    InpSessUTC   = 7;       // Session time zone (UTC+7 = Asia/Ho_Chi_Minh)
input bool   InpUseADX    = false;   // ADX filter - NOT SUPPORTED (must be false)
input bool   InpUseHTF    = false;   // Higher-timeframe trend - NOT SUPPORTED (must be false)

input group "5. S/R zones"
input bool   InpUseRoom  = false; // Require room to next zone
input double InpMinRoomR = 0.8;   // Minimum room (x R)
input int    InpPivLen   = 10;    // Pivot strength (bars each side)
input int    InpZoneAge  = 150;   // Only pivots within N bars
input bool   InpUsePDHL  = true;  // Include previous-day high/low

input group "6. Entry extension (preset B)"
input bool   InpUseExt = false;   // Entry Extension: abs(close-EMA fast)/ATR <= InpExtMax
input double InpExtMax = 0.75;    // Max extension (x ATR)

input group "7. Trade management"
input double           InpTP1R      = 1.0;              // TP1 (x R)
input int              InpTP1Pct    = 50;               // % size closed at TP1
input double           InpBeOffR    = 0.05;             // Move SL to BE + (x R)
input ENUM_TRAIL_MODE  InpTrail     = TRAIL_RSTEP;      // Trailing after TP1
input int              InpTrailSwN  = 5;                // Swing trailing: bars
input double           InpTrailATRm = 2.0;              // ATR trailing multiple
input ENUM_RUNNER_MODE InpRunMode   = RUNNER_NEXT_ZONE; // Runner target
input double           InpRunR      = 3.0;              // Runner fixed R

input group "8. Server time (environment, not in JSON)"
input ENUM_SERVER_TZ InpServerTZ = SRV_TZ_NY_CLOSE; // Broker server time rule
input int            InpServerGMT = 2;              // Fixed GMT offset (if FIXED)

input group "9. P1 research flags (unsupported)"
input bool InpResearchOn = false; // Any P1 research flag ON - NOT SUPPORTED (must be false)

input group "10. Log & display"
input bool  InpLogCSV        = true;  // Write audit CSV files (Common\Files)
input bool  InpLogCandidates = true;  // Log candidate bars (CANDIDATE)
input bool  InpDrawArrows    = true;  // Draw signal arrows
input bool  InpShowPanel     = true;  // Show status panel

//--- configuration (filled from inputs or preset) -------------------
struct SCfg
  {
   string          configId;
   string          presetName;
   int             fastLen;
   int             slowLen;
   int             sigWindow;
   bool            needBeyond;
   bool            allowLong;
   bool            allowShort;
   bool            exitOnOpp;
   double          riskPct;
   bool            compound;
   double          fixedCapital;
   int             slipTicks;
   double          qtyStepIn;
   double          feePerLot;
   double          extraStopPx;
   int             swingStr;
   int             slLookback;
   double          slBufATR;
   double          minSLATR;
   double          maxSLATR;
   int             atrLen;
   bool            useChop;
   double          chopMax;
   int             chopLen;
   bool            useWhip;
   int             maxPrevX;
   int             whipLen;
   bool            useSep;
   double          sepMin;
   bool            useTrend;
   int             trendLen;
   bool            useSess;
   string          sessStart;
   string          sessEnd;
   int             sessUTC;
   bool            useADX;
   bool            useHTF;
   bool            researchOn;
   bool            useExt;
   double          extMax;
   bool            useRoom;
   double          minRoomR;
   int             pivLen;
   int             zoneAge;
   bool            usePDHL;
   double          tp1R;
   int             tp1Pct;
   double          beOffR;
   ENUM_TRAIL_MODE trail;
   int             trailSwN;
   double          trailATRm;
   ENUM_RUNNER_MODE runMode;
   double          runR;
   int             calcBars;
  };

SCfg     cfg;
int      g_sessStartMin = 360, g_sessEndMin = 1410;
bool     g_logOn = true;
string   g_runId = "";

//--- log kinds (one CSV file per kind, one header per file) -----------
enum ENUM_LOG_KIND
  {
   LK_META = 0,
   LK_BAR,
   LK_CANDIDATE,
   LK_SIGNAL,
   LK_LEG,
   LK_SLMOVE,
   LK_POSITION,
   LK_SIZE_REJECT,
   LK_SUMMARY,
   LK_COUNT
  };
string g_kindNames[LK_COUNT] = {"META", "BAR", "CANDIDATE", "SIGNAL", "LEG", "SLMOVE", "POSITION", "SIZE_REJECT", "SUMMARY"};
int    g_fh[LK_COUNT];

//--- market arrays (closed bars only) -----------------------------------
int      g_n = 0;
datetime gT[];
double   gO[], gH[], gL[], gC[];
int      gSpr[];
double   gEF[], gES[], gET[], gTR[], gATR[];
double   g_sprAll[];        // spread (points) of every processed bar, for SUMMARY
int      g_sprN = 0;

// cross state (as Pine upBar/upUsed/upPrevX)
datetime g_upTime = 0, g_dnTime = 0;
int      g_upPrevX = 0, g_dnPrevX = 0;
bool     g_upUsed = true, g_dnUsed = true;

datetime g_lastBarOpen = 0;
datetime g_lastProcessed = 0;
bool     g_firstRun = true;

// position state (PAPER only in GD0)
bool     P_in = false;
bool     P_real = false;          // always false in GD0 (real legs compiled out)
int      P_dir = 0;
datetime P_sigTime = 0;
long     P_key = 0;               // link key = signal_close_utc_ms
double   P_entry = 0, P_sl0 = 0, P_sl = 0, P_risk = 0, P_tp1 = 0, P_runTP = 0, P_zone = NA_PRICE, P_ext = 0;
double   P_partLots = 0, P_runLots = 0, P_riskCash = 0;
bool     P_partOpen = false, P_runOpen = false, P_tp1Hit = false;
double   P_partR = 0, P_runR = 0, P_partFill = NA_PRICE, P_runFill = NA_PRICE;
string   P_partWhy = "", P_runWhy = "";

// stats
int      ST_n = 0, ST_w = 0, ST_l = 0, ST_be = 0;
double   ST_sumR = 0, ST_net = 0;
double   G_paperEq = 0;
string   G_lastSignal = "-", G_lastEvent = "-";

//+------------------------------------------------------------------+
//| Helpers                                                           |
//+------------------------------------------------------------------+
bool   IsTester()  { return (bool)MQLInfoInteger(MQL_TESTER); }
double TickSz()
  {
   double t = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   if(t <= 0) t = _Point;
   return t;
  }
double Norm(double p)               { return NormalizeDouble(p, _Digits); }
double RoundTick(double p)          { double t = TickSz(); return Norm(MathRound(p / t) * t); }
double FloorTick(double p)          { double t = TickSz(); return Norm(MathFloor(p / t + 1e-8) * t); }
double CeilTick(double p)           { double t = TickSz(); return Norm(MathCeil(p / t - 1e-8) * t); }
double StopRound(double p, int d)   { return (d == 1) ? FloorTick(p) : CeilTick(p); }
double TargetRound(double p, int d) { return (d == 1) ? CeilTick(p) : FloorTick(p); }
double SlipPx()                     { return cfg.slipTicks * TickSz(); }
string P2S(double v)                { return (v == NA_PRICE) ? "NA" : DoubleToString(v, _Digits); }
string D2S(double v, int dg = 4)    { return (v == NA_PRICE) ? "NA" : DoubleToString(v, dg); }
string TS(datetime t)               { return TimeToString(t, TIME_DATE | TIME_MINUTES); }

//--- time zone --------------------------------------------------------
// Rule (checklist item 4): server GMT+2 in winter, GMT+3 during US DST.
// US DST interval is defined on UTC instants. Server time is UTC+2 or UTC+3,
// so the classification is evaluated on (server - 3h), which is the UTC
// instant whenever the server is on DST. Hours that are ambiguous at the
// autumn switch remain UNVERIFIED (see handover).
datetime NthSunday(int year, int mon, int nth)
  {
   MqlDateTime s;
   ZeroMemory(s);
   s.year = year; s.mon = mon; s.day = 1;
   datetime d = StructToTime(s);
   MqlDateTime x;
   TimeToStruct(d, x);
   int add = (7 - x.day_of_week) % 7;
   return d + (add + 7 * (nth - 1)) * 86400;
  }
bool IsUSDST(datetime utcInstant)
  {
   MqlDateTime s;
   TimeToStruct(utcInstant, s);
   datetime a = NthSunday(s.year, 3, 2) + 7 * 3600;   // 02:00 EST = 07:00 UTC
   datetime b = NthSunday(s.year, 11, 1) + 6 * 3600;  // 02:00 EDT = 06:00 UTC
   return (utcInstant >= a && utcInstant < b);
  }
int ServerGMTOffsetSec(datetime serverTime)
  {
   if(InpServerTZ == SRV_TZ_FIXED) return InpServerGMT * 3600;
   // Tester: NY-close convention. Evaluate DST on (server - 3h) - see note above.
   return IsUSDST(serverTime - 3 * 3600) ? 3 * 3600 : 2 * 3600;
  }
datetime ServerToUTC(datetime t) { return t - ServerGMTOffsetSec(t); }
datetime ServerToVN(datetime t)  { return ServerToUTC(t) + 7 * 3600; }
// Link key and UTC timestamp of the bar CLOSE (Pine time_close), in ms.
long BarCloseUtcMs(datetime barOpenServer)
  {
   return ((long)ServerToUTC(barOpenServer) + (long)PeriodSeconds()) * 1000;
  }

int ParseHHMM(string s)
  {
   int p = StringFind(s, ":");
   if(p < 0) return -1;
   int h = (int)StringToInteger(StringSubstr(s, 0, p));
   int m = (int)StringToInteger(StringSubstr(s, p + 1));
   if(h < 0 || h > 24 || m < 0 || m > 59) return -1;
   return h * 60 + m;
  }
// Pine: time(timeframe.period, sessStr, sessTZ) on bar open time; end exclusive.
bool InSession(datetime barOpenServer)
  {
   datetime loc = ServerToUTC(barOpenServer) + cfg.sessUTC * 3600;
   MqlDateTime s;
   TimeToStruct(loc, s);
   int m = s.hour * 60 + s.min;
   if(g_sessStartMin <= g_sessEndMin) return (m >= g_sessStartMin && m < g_sessEndMin);
   return (m >= g_sessStartMin || m < g_sessEndMin);
  }

//+------------------------------------------------------------------+
//| Indicators (Pine-compatible)                                      |
//+------------------------------------------------------------------+
// ta.ema: seed = SMA of first len bars, then recursive.
void CalcEMA(const double &src[], int n, int len, double &out[])
  {
   ArrayResize(out, n);
   double alpha = 2.0 / (len + 1.0);
   double sum = 0.0;
   for(int i = 0; i < n; i++)
     {
      if(i < len - 1) { out[i] = NA_PRICE; sum += src[i]; continue; }
      if(i == len - 1) { sum += src[i]; out[i] = sum / len; continue; }
      out[i] = alpha * src[i] + (1.0 - alpha) * out[i - 1];
     }
  }
// ta.atr = ta.rma(ta.tr(true), len) (Wilder, SMA seed). Not iATR (SMA).
void CalcATR(int n)
  {
   ArrayResize(gTR, n);
   ArrayResize(gATR, n);
   int len = cfg.atrLen;
   double sum = 0.0;
   for(int i = 0; i < n; i++)
     {
      if(i == 0) gTR[i] = gH[i] - gL[i];
      else gTR[i] = MathMax(gH[i] - gL[i], MathMax(MathAbs(gH[i] - gC[i - 1]), MathAbs(gL[i] - gC[i - 1])));
      if(i < len - 1) { gATR[i] = NA_PRICE; sum += gTR[i]; }
      else if(i == len - 1) { sum += gTR[i]; gATR[i] = sum / len; }
      else gATR[i] = (gATR[i - 1] * (len - 1) + gTR[i]) / len;
     }
  }

int MinIdx()
  {
   int m = cfg.trendLen;
   m = MathMax(m, cfg.slowLen + cfg.whipLen + 2);
   m = MathMax(m, cfg.slLookback + cfg.swingStr + 5);
   m = MathMax(m, cfg.pivLen * 2 + cfg.zoneAge + 2);
   m = MathMax(m, cfg.atrLen + cfg.chopLen + 2);
   m = MathMax(m, cfg.trailSwN + 2);
   return m + 5;
  }

bool LoadData()
  {
   MqlRates r[];
   ArraySetAsSeries(r, false);
   int got = CopyRates(_Symbol, _Period, 1, cfg.calcBars, r);   // closed bars only
   if(got < MinIdx() + 30) return false;
   if(r[0].time > r[got - 1].time) { Print("CopyRates order unexpected"); return false; }
   g_n = got;
   ArrayResize(gT, got); ArrayResize(gO, got); ArrayResize(gH, got);
   ArrayResize(gL, got); ArrayResize(gC, got); ArrayResize(gSpr, got);
   for(int i = 0; i < got; i++)
     {
      gT[i] = r[i].time; gO[i] = r[i].open; gH[i] = r[i].high;
      gL[i] = r[i].low;  gC[i] = r[i].close; gSpr[i] = r[i].spread;
     }
   CalcEMA(gC, got, cfg.fastLen, gEF);
   CalcEMA(gC, got, cfg.slowLen, gES);
   CalcEMA(gC, got, cfg.trendLen, gET);
   CalcATR(got);
   return true;
  }

double Chop(int i)
  {
   int len = cfg.chopLen;
   double s = 0.0, hh = -DBL_MAX, ll = DBL_MAX;
   for(int k = 0; k < len; k++)
     {
      int j = i - k;
      s += gTR[j];
      hh = MathMax(hh, gH[j]);
      ll = MathMin(ll, gL[j]);
     }
   double rng = hh - ll;
   if(rng > 0) return 100.0 * MathLog10(s / rng) / MathLog10((double)len);
   return 100.0;
  }

bool CrossUp(int i)
  {
   if(i < 1 || gEF[i - 1] == NA_PRICE || gES[i - 1] == NA_PRICE) return false;
   return (gEF[i] > gES[i] && gEF[i - 1] <= gES[i - 1]);
  }
bool CrossDn(int i)
  {
   if(i < 1 || gEF[i - 1] == NA_PRICE || gES[i - 1] == NA_PRICE) return false;
   return (gEF[i] < gES[i] && gEF[i - 1] >= gES[i - 1]);
  }
// Pine: prevX = sum(anyCross, whipLen) - (anyCross ? 1 : 0)
int PrevX(int i)
  {
   int cnt = 0;
   for(int k = i - cfg.whipLen + 1; k <= i; k++)
     {
      if(k < 1) continue;
      if(CrossUp(k) || CrossDn(k)) cnt++;
     }
   if(CrossUp(i) || CrossDn(i)) cnt--;
   return cnt;
  }

int IndexOfTime(datetime t)
  {
   if(t == 0) return -1;
   for(int k = g_n - 1; k >= 0; k--)
     {
      if(gT[k] == t) return k;
      if(gT[k] < t) return -1;
     }
   return -1;
  }

// Pine f_swingStopLong / f_swingStopShort: non-strict pivot test, first pivot found.
double SwingLowRaw(int i)
  {
   int idx = -1;
   for(int off = cfg.swingStr; off <= cfg.slLookback; off++)
     {
      bool piv = true;
      for(int j = 1; j <= cfg.swingStr; j++)
        {
         if(gL[i - (off - j)] < gL[i - off] || gL[i - (off + j)] < gL[i - off]) { piv = false; break; }
        }
      if(piv) { idx = off; break; }
     }
   int upto = (idx < 0) ? cfg.slLookback : idx;
   double m = gL[i];
   for(int k = 1; k <= upto; k++) m = MathMin(m, gL[i - k]);
   return m;
  }
double SwingHighRaw(int i)
  {
   int idx = -1;
   for(int off = cfg.swingStr; off <= cfg.slLookback; off++)
     {
      bool piv = true;
      for(int j = 1; j <= cfg.swingStr; j++)
        {
         if(gH[i - (off - j)] > gH[i - off] || gH[i - (off + j)] > gH[i - off]) { piv = false; break; }
        }
      if(piv) { idx = off; break; }
     }
   int upto = (idx < 0) ? cfg.slLookback : idx;
   double m = gH[i];
   for(int k = 1; k <= upto; k++) m = MathMax(m, gH[i - k]);
   return m;
  }

// ta.pivothigh/pivotlow(pivLen, pivLen). Ties: non-strict (UNVERIFIED vs TradingView).
bool IsPivHigh(int p)
  {
   if(p - cfg.pivLen < 0 || p + cfg.pivLen >= g_n) return false;
   for(int k = 1; k <= cfg.pivLen; k++)
      if(gH[p - k] > gH[p] || gH[p + k] > gH[p]) return false;
   return true;
  }
bool IsPivLow(int p)
  {
   if(p - cfg.pivLen < 0 || p + cfg.pivLen >= g_n) return false;
   for(int k = 1; k <= cfg.pivLen; k++)
      if(gL[p - k] < gL[p] || gL[p + k] < gL[p]) return false;
   return true;
  }

// PDH/PDL = D1 bar before the bar that contains bar i (broker server day).
double PrevDayHL(int i, bool wantHigh)
  {
   int d = iBarShift(_Symbol, PERIOD_D1, gT[i], false);
   if(d < 0) return NA_PRICE;
   double v = wantHigh ? iHigh(_Symbol, PERIOD_D1, d + 1) : iLow(_Symbol, PERIOD_D1, d + 1);
   return (v > 0) ? v : NA_PRICE;
  }

// Pine f_above / f_below.
// Pivot events are pushed in Pine order: at the confirmation bar, pivot HIGH
// first, then pivot LOW. Only the last PIV_EVENT_CAP events are kept, and the
// age test uses the pivot centre bar (bar_index - lvB <= zoneAge).
// Scan newest -> oldest: for each centre p, LOW (pushed later) before HIGH.
double ScanLevel(int i, double px, bool wantAbove)
  {
   double best = NA_PRICE;
   int events = 0;
   int lowest = MathMax(cfg.pivLen, i - cfg.zoneAge);
   for(int p = i - cfg.pivLen; p >= lowest; p--)
     {
      if(IsPivLow(p))
        {
         if(events >= PIV_EVENT_CAP) break;
         events++;
         double v = gL[p];
         if(wantAbove ? (v > px) : (v < px))
            best = (best == NA_PRICE) ? v : (wantAbove ? MathMin(best, v) : MathMax(best, v));
        }
      if(IsPivHigh(p))
        {
         if(events >= PIV_EVENT_CAP) break;
         events++;
         double v = gH[p];
         if(wantAbove ? (v > px) : (v < px))
            best = (best == NA_PRICE) ? v : (wantAbove ? MathMin(best, v) : MathMax(best, v));
        }
     }
   if(cfg.usePDHL)
     {
      double ph = PrevDayHL(i, true), pl = PrevDayHL(i, false);
      if(ph != NA_PRICE && (wantAbove ? ph > px : ph < px))
         best = (best == NA_PRICE) ? ph : (wantAbove ? MathMin(best, ph) : MathMax(best, ph));
      if(pl != NA_PRICE && (wantAbove ? pl > px : pl < px))
         best = (best == NA_PRICE) ? pl : (wantAbove ? MathMin(best, pl) : MathMax(best, pl));
     }
   return best;
  }
double Above(int i, double px) { return ScanLevel(i, px, true); }
double Below(int i, double px) { return ScanLevel(i, px, false); }

double LowestLow(int i, int len)   { double m = gL[i]; for(int k = 1; k < len; k++) m = MathMin(m, gL[i - k]); return m; }
double HighestHigh(int i, int len) { double m = gH[i]; for(int k = 1; k < len; k++) m = MathMax(m, gH[i - k]); return m; }

// Pine f_runner
double Runner(double entry, double risk, double zone, int d)
  {
   if(cfg.runMode == RUNNER_TRAIL_ONLY) return 0.0;
   double fixedTP = entry + d * cfg.runR * risk;
   bool zoneOK = (zone != NA_PRICE) && (d * (zone - entry) > (cfg.tp1R + 0.25) * risk);
   double chosen = (cfg.runMode == RUNNER_FIXED_R || !zoneOK) ? fixedTP : zone;
   return TargetRound(chosen, d);
  }

//+------------------------------------------------------------------+
//| Sizing (PAPER)                                                    |
//+------------------------------------------------------------------+
double VolStep() { double s = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP); return (s > 0) ? s : 0.01; }
double LotStep() { return (cfg.qtyStepIn > 0) ? cfg.qtyStepIn : VolStep(); }
double LossPerLot(int d, double entry, double stopPx)
  {
   double pr = 0.0;
   ENUM_ORDER_TYPE ot = (d == 1) ? ORDER_TYPE_BUY : ORDER_TYPE_SELL;
   if(!OrderCalcProfit(ot, _Symbol, 1.0, entry, stopPx, pr)) return -1.0;
   return MathAbs(pr);
  }
double RiskBudget()
  {
   double base = cfg.fixedCapital;
   if(cfg.compound) base = G_paperEq;
   return base * cfg.riskPct / 100.0;
  }
double CalcLots(int d, double entry, double dist, double budget, double step)
  {
   double lpl = LossPerLot(d, entry, entry - d * (dist + SlipPx()));
   if(lpl <= 0) return 0.0;
   lpl += cfg.feePerLot;
   double lots = MathFloor(budget / lpl / step + 1e-9) * step;
   double vmax = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   if(vmax > 0 && lots > vmax) lots = MathFloor(vmax / step) * step;
   return NormalizeDouble(lots, 8);
  }

//+------------------------------------------------------------------+
//| Audit log (one file per kind; CONFIG_ID and run id on every row)  |
//+------------------------------------------------------------------+
// Output: Common\Files\EMA920_v11_<CONFIG_ID>_<RUN_ID>_<KIND>.csv
// Encoding ASCII, CRLF, comma separated, no commas inside fields.
bool LogOpen(int k, string header)
  {
   if(!g_logOn) return true;
   string nm = StringFormat("EMA920_v11_%s_%s_%s.csv", cfg.configId, g_runId, g_kindNames[k]);
   int h = FileOpen(nm, FILE_WRITE | FILE_TXT | FILE_ANSI | FILE_COMMON);
   if(h == INVALID_HANDLE)
     {
      Print("Khong mo duoc file log: ", nm, " err=", GetLastError());
      return false;
     }
   g_fh[k] = h;
   FileWriteString(h, "config_id,run_id," + header + "\r\n");
   Print("GD0 log file: ", nm);
   return true;
  }
void LogRow(int k, string fields)
  {
   if(!g_logOn || g_fh[k] == INVALID_HANDLE) return;
   FileWriteString(g_fh[k], cfg.configId + "," + g_runId + "," + fields + "\r\n");
  }
void LogClose()
  {
   for(int k = 0; k < LK_COUNT; k++)
     {
      if(g_fh[k] != INVALID_HANDLE) FileClose(g_fh[k]);
      g_fh[k] = INVALID_HANDLE;
     }
  }
string Ind(double v) { return (v == NA_PRICE) ? "NA" : DoubleToString(v, 6); }

void DrawSignal(int i, int d)
  {
   if(!InpDrawArrows) return;
   string nm = "EMA920_" + IntegerToString((long)gT[i]) + ((d == 1) ? "_B" : "_S");
   if(ObjectFind(0, nm) >= 0) return;
   ENUM_OBJECT ot = (d == 1) ? OBJ_ARROW_BUY : OBJ_ARROW_SELL;
   double px = (d == 1) ? gL[i] : gH[i];
   ObjectCreate(0, nm, ot, 0, gT[i], px);
  }

//+------------------------------------------------------------------+
//| Real orders - COMPILED OUT in GD0 (GD0_ALLOW_REAL_TRADING = 0)    |
//| Kept from v1.0 for reference. Not reachable in GD0 builds.        |
//+------------------------------------------------------------------+
#ifdef GD0_ALLOW_REAL_TRADING
CTrade   g_trade;
bool OpenLeg(int d, double lots, double sl, string cmt, ulong &ticket, ulong &posId, double &openPx)
  {
   bool ok = (d == 1) ? g_trade.Buy(lots, _Symbol, 0.0, sl, 0.0, cmt)
                      : g_trade.Sell(lots, _Symbol, 0.0, sl, 0.0, cmt);
   uint rc = g_trade.ResultRetcode();
   if(!ok || (rc != TRADE_RETCODE_DONE && rc != TRADE_RETCODE_PLACED && rc != TRADE_RETCODE_DONE_PARTIAL))
     {
      Print("Vao lenh loi ", cmt, " rc=", rc, " ", g_trade.ResultRetcodeDescription());
      return false;
     }
   posId = 0;
   ulong deal = g_trade.ResultDeal();
   if(deal > 0 && HistoryDealSelect(deal)) posId = (ulong)HistoryDealGetInteger(deal, DEAL_POSITION_ID);
   for(int k = PositionsTotal() - 1; k >= 0; k--)
     {
      ulong tk = PositionGetTicket(k);
      if(tk == 0) continue;
      if(PositionGetString(POSITION_SYMBOL) != _Symbol) continue;
      ulong id = (ulong)PositionGetInteger(POSITION_IDENTIFIER);
      bool match = (posId != 0) ? (id == posId) : false;
      if(match)
        {
         ticket = tk;
         posId  = id;
         openPx = PositionGetDouble(POSITION_PRICE_OPEN);
         return true;
        }
     }
   return false;
  }
void CloseAllLegs() { }
void SyncRealLegs(int i) { }
#endif

//+------------------------------------------------------------------+
//| Notifications: Print only (external channels compiled out)        |
//+------------------------------------------------------------------+
void Note(string msg)
  {
   Print(msg);
  }

//+------------------------------------------------------------------+
//| Paper fills - broker emulator heuristic (UNVERIFIED vs TV)        |
//| Path: open -> nearer extreme (high/low) -> other extreme          |
//+------------------------------------------------------------------+
int SegHit(int d, double stop, double target, double from, double to, double slip, double &fill)
  {
   if(to > from)
     {
      if(d == 1) { if(target > 0 && to >= target) { fill = target; return 1; } }
      else       { if(to >= stop) { fill = stop + slip; return -1; } }
     }
   else if(to < from)
     {
      if(d == 1) { if(to <= stop) { fill = stop - slip; return -1; } }
      else       { if(target > 0 && to <= target) { fill = target; return 1; } }
     }
   return 0;
  }
int PaperLeg(int d, double stop, double target, int i, double &fill)
  {
   double o = gO[i], h = gH[i], l = gL[i];
   double slip = SlipPx();
   if(d == 1)
     {
      if(o <= stop) { fill = o - slip; return -1; }
      if(target > 0 && o >= target) { fill = o; return 1; }
     }
   else
     {
      if(o >= stop) { fill = o + slip; return -1; }
      if(target > 0 && o <= target) { fill = o; return 1; }
     }
   bool highFirst = (h - o) < (o - l);
   double p1 = highFirst ? h : l;
   double p2 = highFirst ? l : h;
   int r = SegHit(d, stop, target, o, p1, slip, fill);
   if(r != 0) return r;
   return SegHit(d, stop, target, p1, p2, slip, fill);
  }

void LogLeg(int i, string leg, string why, double fill, double legR)
  {
   LogRow(LK_LEG, IntegerToString(P_key) + "," + leg + "," + IntegerToString(BarCloseUtcMs(gT[i])) + "," +
          why + "," + P2S(fill) + "," + D2S(legR, 4));
  }

void PaperEvalBar(int i)
  {
   double fill = 0;
   if(P_partOpen)
     {
      int r = PaperLeg(P_dir, P_sl, P_tp1, i, fill);
      if(r != 0)
        {
         P_partOpen = false;
         P_partFill = fill;
         P_partR = P_dir * (fill - P_entry) / P_risk;
         P_partWhy = (r == 1) ? "TP1" : "SL";
         if(r == 1) P_tp1Hit = true;
         LogLeg(i, "TP1", P_partWhy, fill, P_partR);
        }
     }
   if(P_runOpen)
     {
      int r = PaperLeg(P_dir, P_sl, P_runTP, i, fill);
      if(r != 0)
        {
         P_runOpen = false;
         P_runFill = fill;
         P_runR = P_dir * (fill - P_entry) / P_risk;
         P_runWhy = (r == 1) ? "TP2" : (P_tp1Hit ? "BE/Trail" : "SL");
         LogLeg(i, "RUN", P_runWhy, fill, P_runR);
        }
     }
  }

//+------------------------------------------------------------------+
//| Position lifecycle                                                |
//+------------------------------------------------------------------+
void ResetPosition()
  {
   P_in = false; P_real = false; P_dir = 0; P_sigTime = 0; P_key = 0;
   P_partOpen = false; P_runOpen = false; P_tp1Hit = false;
   P_partFill = NA_PRICE; P_runFill = NA_PRICE;
   P_zone = NA_PRICE;
  }

void FinalizePosition(int i)
  {
   double tot = P_partLots + P_runLots;
   double posR = (tot > 0) ? (P_partLots * P_partR + P_runLots * P_runR) / tot : 0;
   double pnl = posR * P_riskCash;
   G_paperEq += pnl;

   ST_n++;
   ST_sumR += posR;
   ST_net += pnl;
   if(pnl > 0) ST_w++;
   else if(pnl < 0) ST_l++;
   else ST_be++;

   string tp2exp = (P_runTP > 0) ? P2S(P_runTP) : "trail";
   LogRow(LK_POSITION, IntegerToString(P_key) + "," + IntegerToString(P_dir) + ",PAPER," +
          P2S(P_entry) + "," + P2S(P_sl0) + "," + P2S(P_sl) + "," + P2S(P_tp1) + "," + P2S(P_partFill) + "," +
          tp2exp + "," + P2S(P_runFill) + "," + (P_tp1Hit ? "1" : "0") + "," + P_partWhy + "," + P_runWhy + "," +
          IntegerToString(BarCloseUtcMs(gT[i])) + "," + D2S(posR, 4) + "," + D2S(pnl, 2) + "," + D2S(G_paperEq, 2));

   G_lastEvent = StringFormat("Dong %s %+.2fR (%s/%s)", (P_dir == 1) ? "LONG" : "SHORT", posR, P_partWhy, P_runWhy);
   ResetPosition();
  }

void ManagePosition(int i)
  {
   int d = P_dir;
   P_ext = (d == 1) ? MathMax(P_ext, gH[i]) : MathMin(P_ext, gL[i]);
   if(cfg.tp1Pct == 0 && !P_tp1Hit) P_tp1Hit = (d == 1) ? (gH[i] >= P_tp1) : (gL[i] <= P_tp1);
   if(!P_tp1Hit) return;

   double nsl = P_sl;
   double be = P_entry + d * cfg.beOffR * P_risk;
   nsl = (d == 1) ? MathMax(nsl, be) : MathMin(nsl, be);
   if(cfg.trail == TRAIL_RSTEP)
     {
      int k = (int)MathFloor(d * (P_ext - P_entry) / P_risk);
      if(k >= 2)
        {
         double st = P_entry + d * (k - 1) * P_risk;
         nsl = (d == 1) ? MathMax(nsl, st) : MathMin(nsl, st);
        }
     }
   else if(cfg.trail == TRAIL_SWING)
     {
      double sw = (d == 1) ? LowestLow(i, cfg.trailSwN) - cfg.slBufATR * gATR[i]
                           : HighestHigh(i, cfg.trailSwN) + cfg.slBufATR * gATR[i];
      nsl = (d == 1) ? MathMax(nsl, sw) : MathMin(nsl, sw);
     }
   else if(cfg.trail == TRAIL_ATR)
     {
      double at = P_ext - d * cfg.trailATRm * gATR[i];
      nsl = (d == 1) ? MathMax(nsl, at) : MathMin(nsl, at);
     }
   double rounded = StopRound(nsl, d);
   double newSL = (d == 1) ? MathMax(P_sl, rounded) : MathMin(P_sl, rounded);
   if(MathAbs(newSL - P_sl) > TickSz() * 0.5)
     {
      double old = P_sl;
      P_sl = newSL;
      LogRow(LK_SLMOVE, IntegerToString(P_key) + "," + IntegerToString(BarCloseUtcMs(gT[i])) + "," +
             P2S(old) + "," + P2S(newSL) + "," + P2S(P_ext));
      G_lastEvent = "SL " + P2S(old) + " -> " + P2S(newSL);
     }
  }

void Enter(int i, int d, double rawSL)
  {
   double planned = RoundTick(gC[i] + d * SlipPx());   // expected entry (close + slippage)
   double sl = StopRound(rawSL, d);
   double dist = d * (planned - sl);
   if(dist <= 0) return;

   double budget = RiskBudget();
   double step = LotStep();
   double lots = CalcLots(d, planned, dist, budget, step);
   double vmin = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   if(lots <= 0 || lots < MathMax(step, vmin) - 1e-9)
     {
      LogRow(LK_SIZE_REJECT, IntegerToString(BarCloseUtcMs(gT[i])) + "," + IntegerToString(d) + "," +
             D2S(lots, 2) + "," + P2S(dist) + "," + D2S(budget, 2));
      G_lastEvent = "Tin hieu bi bo: khoi luong < lot toi thieu";
      return;
     }
   int units = (int)MathRound(lots / step);
   int partU = (int)MathFloor(units * cfg.tp1Pct / 100.0);
   if(cfg.tp1Pct > 0 && cfg.tp1Pct < 100 && partU == 0) partU = units;   // Pine pNoSplit
   double partLots = NormalizeDouble(partU * step, 8);
   double runLots  = NormalizeDouble((units - partU) * step, 8);
   if(runLots > 0 && runLots < vmin - 1e-9)  { partLots += runLots; runLots = 0; }
   if(partLots > 0 && partLots < vmin - 1e-9) { runLots += partLots; partLots = 0; }

   double zone = (d == 1) ? Above(i, planned + (cfg.tp1R + 0.25) * dist)
                          : Below(i, planned - (cfg.tp1R + 0.25) * dist);

   // Pine: upUsed/dnUsed := true when the order is placed
   if(d == 1) g_upUsed = true; else g_dnUsed = true;

   ResetPosition();
   P_in = true; P_real = false; P_dir = d; P_sigTime = gT[i];
   P_key = BarCloseUtcMs(gT[i]);
   P_sl0 = sl; P_sl = sl; P_zone = zone;
   P_partLots = partLots; P_runLots = runLots;
   P_partR = 0; P_runR = 0; P_partWhy = "-"; P_runWhy = "-";

   double entry = planned;               // PAPER: simulated entry = expected entry
   P_entry = entry;
   P_risk = d * (entry - sl);
   if(P_risk <= 0) { ResetPosition(); return; }
   P_tp1 = TargetRound(entry + d * cfg.tp1R * P_risk, d);
   P_runTP = (P_runLots > 0) ? Runner(entry, P_risk, zone, d) : 0.0;
   P_ext = entry;
   P_partOpen = (P_partLots > 0);
   P_runOpen = (P_runLots > 0);
   double lpl = LossPerLot(d, entry, sl);
   P_riskCash = (lpl > 0) ? lpl * (P_partLots + P_runLots) : budget;

   DrawSignal(i, d);
   string side = (d == 1) ? "BUY" : "SELL";
   datetime closeServer = gT[i] + PeriodSeconds();
   string vn = TS(ServerToVN(closeServer));
   string tp2 = (P_runTP > 0) ? P2S(P_runTP) : "trail";
   G_lastSignal = side + " " + vn + " VN";
   G_lastEvent = side + " E " + P2S(P_entry) + " SL " + P2S(sl);

   LogRow(LK_SIGNAL, IntegerToString(P_key) + "," + TS(gT[i]) + "," + TS(closeServer) + "," + vn + "," +
          IntegerToString(d) + ",PAPER," + P2S(gC[i]) + "," + P2S(planned) + "," + P2S(P_entry) + "," + P2S(sl) + "," +
          P2S(P_tp1) + "," + tp2 + "," + P2S(P_risk) + "," + D2S(P_partLots + P_runLots, 2) + "," +
          D2S(P_partLots, 2) + "," + D2S(P_runLots, 2) + "," + D2S(P_riskCash, 2) + "," + P2S(zone) + "," +
          Ind(gATR[i]) + "," + Ind(gEF[i]) + "," + Ind(gES[i]) + "," + IntegerToString(gSpr[i]));

   string msgLong = StringFormat("[EMA920 v1.1] %s %s M%d | Nen dong %s (VN) | Entry %s | SL %s | TP1 %s | TP2 %s | R=%s | Lot %s",
                                 side, _Symbol, PeriodSeconds() / 60, vn, P2S(P_entry), P2S(sl), P2S(P_tp1), tp2,
                                 P2S(P_risk), D2S(P_partLots + P_runLots, 2));
   Note(msgLong);
  }

//+------------------------------------------------------------------+
//| Cross state                                                       |
//+------------------------------------------------------------------+
void UpdateCrossAt(int i)
  {
   if(CrossUp(i)) { g_upTime = gT[i]; g_upPrevX = PrevX(i); g_upUsed = false; }
   if(CrossDn(i)) { g_dnTime = gT[i]; g_dnPrevX = PrevX(i); g_dnUsed = false; }
  }
bool UpWin(int i)
  {
   if(g_upUsed || g_upTime == 0) return false;
   int k = IndexOfTime(g_upTime);
   if(k < 0) return false;
   return ((i - k) <= cfg.sigWindow && gEF[i] > gES[i]);
  }
bool DnWin(int i)
  {
   if(g_dnUsed || g_dnTime == 0) return false;
   int k = IndexOfTime(g_dnTime);
   if(k < 0) return false;
   return ((i - k) <= cfg.sigWindow && gEF[i] < gES[i]);
  }

//+------------------------------------------------------------------+
//| One closed bar - same order as Pine                               |
//+------------------------------------------------------------------+
void ProcessBar(int i, bool allowEntry)
  {
   UpdateCrossAt(i);

   // 1) record closed legs -> 2) close position if flat -> 3) manage SL
   if(P_in && gT[i] > P_sigTime)
     {
      PaperEvalBar(i);
      if(!P_partOpen && !P_runOpen) FinalizePosition(i);
      else ManagePosition(i);
     }

   if(i < MinIdx()) return;

   // BAR row (indicator trace for parity; every processed bar from MinIdx)
   double atr = gATR[i];
   double cl = gC[i];
   double emaDiff = gEF[i] - gES[i];
   bool sessOK = !cfg.useSess || InSession(gT[i]);
   LogRow(LK_BAR, TS(gT[i]) + "," + IntegerToString(BarCloseUtcMs(gT[i])) + "," + P2S(gO[i]) + "," + P2S(gH[i]) + "," +
          P2S(gL[i]) + "," + P2S(gC[i]) + "," + Ind(gEF[i]) + "," + Ind(gES[i]) + "," + Ind(gET[i]) + "," +
          Ind(atr) + "," + D2S(Chop(i), 6) + "," + (CrossUp(i) ? "1" : "0") + "," + (CrossDn(i) ? "1" : "0") + "," +
          IntegerToString(PrevX(i)) + "," + (sessOK ? "1" : "0") + "," + IntegerToString(gSpr[i]));
   ArrayResize(g_sprAll, g_sprN + 1);
   g_sprAll[g_sprN++] = (double)gSpr[i];

   // 4) signal
   double swLow  = SwingLowRaw(i) - cfg.slBufATR * atr;
   double swHigh = SwingHighRaw(i) + cfg.slBufATR * atr;
   double riskL = MathMax(cl - swLow, cfg.minSLATR * atr);
   double riskS = MathMax(swHigh - cl, cfg.minSLATR * atr);
   double slL = cl - riskL, slS = cl + riskS;
   bool slOKL = (riskL > 0 && riskL <= cfg.maxSLATR * atr);
   bool slOKS = (riskS > 0 && riskS <= cfg.maxSLATR * atr);

   double chop = Chop(i);
   bool chopOK = !cfg.useChop || chop <= cfg.chopMax;
   double diff = emaDiff, diff1 = gEF[i - 1] - gES[i - 1];
   bool sepL = !cfg.useSep || (diff >= cfg.sepMin * atr && diff > diff1);
   bool sepS = !cfg.useSep || (-diff >= cfg.sepMin * atr && diff < diff1);
   bool whipL = !cfg.useWhip || g_upPrevX <= cfg.maxPrevX;
   bool whipS = !cfg.useWhip || g_dnPrevX <= cfg.maxPrevX;
   bool trendL = !cfg.useTrend || cl > gET[i];
   bool trendS = !cfg.useTrend || cl < gET[i];
   bool candleL = !cfg.needBeyond || (cl > gEF[i] && cl > gES[i] && cl > gO[i]);
   bool candleS = !cfg.needBeyond || (cl < gEF[i] && cl < gES[i] && cl < gO[i]);
   // Entry Extension (Pine rExt / rExtOK). Invalid ATR -> rExt NA -> rejected when ON.
   double extAtr = (atr > 0) ? MathAbs(cl - gEF[i]) / atr : NA_PRICE;
   bool extOK = !cfg.useExt || (extAtr != NA_PRICE && extAtr <= cfg.extMax);
   bool roomOKL = true, roomOKS = true;
   if(cfg.useRoom)
     {
      double res = Above(i, cl), sup = Below(i, cl);
      roomOKL = (res == NA_PRICE) || (res - cl) >= cfg.minRoomR * riskL;
      roomOKS = (sup == NA_PRICE) || (cl - sup) >= cfg.minRoomR * riskS;
     }

   bool baseL = cfg.allowLong && UpWin(i) && candleL;
   bool baseS = cfg.allowShort && DnWin(i) && candleS;
   bool longSig  = baseL && sessOK && chopOK && sepL && whipL && trendL && slOKL && roomOKL && extOK;
   bool shortSig = baseS && sessOK && chopOK && sepS && whipS && trendS && slOKS && roomOKS && extOK;

   if(!P_in && (baseL || baseS) && InpLogCandidates)
     {
      int cd = baseL ? 1 : -1;
      bool pass = (cd == 1) ? longSig : shortSig;
      string rs = "";
      if(!chopOK) rs += "CHOP|";
      if(!sessOK) rs += "SESSION|";
      if(!((cd == 1) ? sepL : sepS)) rs += "SEPARATION|";
      if(!((cd == 1) ? whipL : whipS)) rs += "WHIPSAW|";
      if(!((cd == 1) ? trendL : trendS)) rs += "EMA_TREND|";
      if(!((cd == 1) ? slOKL : slOKS)) rs += "ATR_SL|";
      if(!((cd == 1) ? roomOKL : roomOKS)) rs += "ROOM|";
      if(!extOK) rs += "EXTENSION|";
      LogRow(LK_CANDIDATE, IntegerToString(BarCloseUtcMs(gT[i])) + "," + TS(gT[i]) + "," + IntegerToString(cd) + "," +
             (pass ? "PASS" : "REJECT") + "," + (rs == "" ? "NONE" : rs) + "," + P2S(cl) + "," +
             Ind(gEF[i]) + "," + Ind(gES[i]) + "," + Ind(atr) + "," + D2S(chop, 2) + "," +
             D2S(atr > 0 ? MathAbs(diff) / atr : NA_PRICE, 4) + "," +
             D2S(atr > 0 ? ((cd == 1) ? riskL : riskS) / atr : NA_PRICE, 4) + "," +
             D2S(extAtr, 4) + "," + IntegerToString((cd == 1) ? g_upPrevX : g_dnPrevX) + "," +
             IntegerToString(gSpr[i]));
     }

   if(!P_in && allowEntry)
     {
      int d = longSig ? 1 : (shortSig ? -1 : 0);
      if(d != 0) Enter(i, d, (d == 1) ? slL : slS);
     }
  }

void OnNewBar()
  {
   if(!LoadData()) return;
   int c = g_n - 1;
   bool first = g_firstRun;
   int start;
   if(first) start = MathMax(1, c - (cfg.sigWindow + 2));
   else
     {
      int k = IndexOfTime(g_lastProcessed);
      start = (k < 0) ? c : k + 1;
     }
   for(int i = start; i <= c; i++) ProcessBar(i, (!first && i == c));
   g_lastProcessed = gT[c];
   g_firstRun = false;
   UpdatePanel();
  }

void UpdatePanel()
  {
   if(!InpShowPanel) return;
   if(IsTester() && !MQLInfoInteger(MQL_VISUAL_MODE)) return;
   string pos = "FLAT";
   if(P_in)
      pos = StringFormat("PAPER %s | E %s SL %s TP1 %s TP2 %s%s", (P_dir == 1) ? "LONG" : "SHORT",
                         P2S(P_entry), P2S(P_sl), P2S(P_tp1), (P_runTP > 0) ? P2S(P_runTP) : "trail", P_tp1Hit ? " | TP1 DONE" : "");
   double wr = (ST_n > 0) ? 100.0 * ST_w / ST_n : 0;
   Comment("EMA920 v1.1 GD0 | ", cfg.configId, "\n",
           "Tin hieu cuoi: ", G_lastSignal, "\n",
           "Vi the: ", pos, "\n",
           "Su kien: ", G_lastEvent, "\n",
           StringFormat("Thong ke: %d lenh | Win %d (%.1f%%) | Tong %.2fR | Net %.2f", ST_n, ST_w, wr, ST_sumR, ST_net));
  }

//+------------------------------------------------------------------+
//| Configuration                                                     |
//+------------------------------------------------------------------+
void SetPresetA()
  {
   cfg.configId = "V31-A-20261127"; cfg.presetName = "A";
   cfg.fastLen = 9; cfg.slowLen = 20; cfg.sigWindow = 3; cfg.needBeyond = false;
   cfg.allowLong = true; cfg.allowShort = true; cfg.exitOnOpp = false;
   cfg.riskPct = 0.75; cfg.compound = true; cfg.fixedCapital = 2500; cfg.slipTicks = 5;
   cfg.qtyStepIn = 0; cfg.feePerLot = 0; cfg.extraStopPx = 0;
   cfg.swingStr = 2; cfg.slLookback = 15; cfg.slBufATR = 0.10; cfg.minSLATR = 0.5; cfg.maxSLATR = 2.5; cfg.atrLen = 14;
   cfg.useChop = true; cfg.chopMax = 55; cfg.chopLen = 14;
   cfg.useWhip = true; cfg.maxPrevX = 1; cfg.whipLen = 20;
   cfg.useSep = true; cfg.sepMin = 0.05;
   cfg.useTrend = true; cfg.trendLen = 200;
   cfg.useSess = true; cfg.sessStart = "06:00"; cfg.sessEnd = "23:30"; cfg.sessUTC = 7;
   cfg.useADX = false; cfg.useHTF = false; cfg.researchOn = false;
   cfg.useExt = false; cfg.extMax = 0.75;
   cfg.useRoom = false; cfg.minRoomR = 0.8; cfg.pivLen = 10; cfg.zoneAge = 150; cfg.usePDHL = true;
   cfg.tp1R = 1.0; cfg.tp1Pct = 50; cfg.beOffR = 0.05; cfg.trail = TRAIL_RSTEP; cfg.trailSwN = 5; cfg.trailATRm = 2.0;
   cfg.runMode = RUNNER_NEXT_ZONE; cfg.runR = 3.0;
   cfg.calcBars = InpCalcBars;
  }
void SetPresetB()
  {
   SetPresetA();
   cfg.configId = "V31-B-20261130"; cfg.presetName = "B";
   cfg.riskPct = 0.80;
   cfg.slLookback = 20;
   cfg.useTrend = false;
   cfg.sessStart = "06:00"; cfg.sessEnd = "00:00";
   cfg.useExt = true; cfg.extMax = 0.75;
  }
void SetCustomFromInputs()
  {
   cfg.configId = "CUSTOM"; cfg.presetName = "Custom";
   cfg.fastLen = InpFastLen; cfg.slowLen = InpSlowLen; cfg.sigWindow = InpSigWindow; cfg.needBeyond = InpNeedBeyond;
   cfg.allowLong = InpAllowLong; cfg.allowShort = InpAllowShort; cfg.exitOnOpp = InpExitOnOpp;
   cfg.riskPct = InpRiskPct; cfg.compound = InpCompound; cfg.fixedCapital = InpFixedCapital; cfg.slipTicks = InpSlipTicks;
   cfg.qtyStepIn = InpQtyStepIn; cfg.feePerLot = InpFeePerLot; cfg.extraStopPx = InpExtraStopPx;
   cfg.swingStr = InpSwingStr; cfg.slLookback = InpSlLookback; cfg.slBufATR = InpSlBufATR;
   cfg.minSLATR = InpMinSLATR; cfg.maxSLATR = InpMaxSLATR; cfg.atrLen = InpAtrLen;
   cfg.useChop = InpUseChop; cfg.chopMax = InpChopMax; cfg.chopLen = InpChopLen;
   cfg.useWhip = InpUseWhip; cfg.maxPrevX = InpMaxPrevX; cfg.whipLen = InpWhipLen;
   cfg.useSep = InpUseSep; cfg.sepMin = InpSepMin;
   cfg.useTrend = InpUseTrend; cfg.trendLen = InpTrendLen;
   cfg.useSess = InpUseSess; cfg.sessStart = InpSessStart; cfg.sessEnd = InpSessEnd; cfg.sessUTC = InpSessUTC;
   cfg.useADX = InpUseADX; cfg.useHTF = InpUseHTF; cfg.researchOn = InpResearchOn;
   cfg.useExt = InpUseExt; cfg.extMax = InpExtMax;
   cfg.useRoom = InpUseRoom; cfg.minRoomR = InpMinRoomR; cfg.pivLen = InpPivLen; cfg.zoneAge = InpZoneAge; cfg.usePDHL = InpUsePDHL;
   cfg.tp1R = InpTP1R; cfg.tp1Pct = InpTP1Pct; cfg.beOffR = InpBeOffR; cfg.trail = InpTrail;
   cfg.trailSwN = InpTrailSwN; cfg.trailATRm = InpTrailATRm; cfg.runMode = InpRunMode; cfg.runR = InpRunR;
   cfg.calcBars = InpCalcBars;
  }

// Returns false and prints the reason when the run must not start.
bool ValidateConfig()
  {
   if(InpMode != BOT_SIGNAL_PAPER) { Print("GD0: chi cho phep PAPER. Tu choi BOT_AUTO_TRADE."); return false; }
   if(GD0_REQUIRE_TESTER && !IsTester()) { Print("GD0: chi chay trong Strategy Tester."); return false; }
   if(GD0_REQUIRE_M5 && _Period != PERIOD_M5) { Print("GD0: chi chay tren M5, chart hien tai la ", EnumToString(_Period)); return false; }
   if(cfg.exitOnOpp) { Print("GD0: exitOnOpp chua ho tro (phai false)."); return false; }
   if(cfg.useADX) { Print("GD0: bo loc ADX chua ho tro (phai false)."); return false; }
   if(cfg.useHTF) { Print("GD0: HTF chua ho tro (phai false)."); return false; }
   if(cfg.researchOn) { Print("GD0: cac co nghien cuu P1 (tru Entry Extension) chua ho tro (phai OFF)."); return false; }
   if(cfg.feePerLot != 0) { Print("GD0: feeReserve chua ho tro (phai 0)."); return false; }
   if(cfg.extraStopPx != 0) { Print("GD0: extraStopPx chua ho tro (phai 0)."); return false; }
   if(cfg.calcBars < WARMUP_MIN) { Print("GD0: InpCalcBars phai >= ", WARMUP_MIN); return false; }
   if(cfg.calcBars < MinIdx() + 300) { Print("InpCalcBars qua nho, can >= ", MinIdx() + 300); return false; }
   if(cfg.fastLen < 1 || cfg.slowLen < 2 || cfg.tp1Pct < 0 || cfg.tp1Pct > 100 || cfg.atrLen < 1 || cfg.chopLen < 2)
      return false;
   if(cfg.sigWindow < 0 || cfg.pivLen < 1 || cfg.zoneAge < 20) return false;
   g_sessStartMin = ParseHHMM(cfg.sessStart);
   g_sessEndMin = ParseHHMM(cfg.sessEnd);
   if(g_sessStartMin < 0 || g_sessEndMin < 0) { Print("Sai dinh dang phien HH:MM"); return false; }
   return true;
  }

//+------------------------------------------------------------------+
//| Events                                                            |
//+------------------------------------------------------------------+
int OnInit()
  {
   g_logOn = InpLogCSV;
   for(int k = 0; k < LK_COUNT; k++) g_fh[k] = INVALID_HANDLE;

   if(InpPreset == PRESET_A) SetPresetA();
   else if(InpPreset == PRESET_B) SetPresetB();
   else SetCustomFromInputs();

   if(!ValidateConfig()) return INIT_PARAMETERS_INCORRECT;

   g_runId = IntegerToString((long)TimeLocal());
   G_paperEq = cfg.fixedCapital;

   bool ok = true;
   ok = ok && LogOpen(LK_META, "key,value");
   ok = ok && LogOpen(LK_BAR, "bar_open_server,bar_close_utc_ms,open,high,low,close,ema_fast,ema_slow,ema_trend,atr,chop,cross_up,cross_dn,prev_x,session_ok,spread_pts");
   ok = ok && LogOpen(LK_CANDIDATE, "signal_close_utc_ms,bar_open_server,dir,result,reasons,close,ema_fast,ema_slow,atr,chop,sep_atr,risk_atr,ext_atr,prev_x,spread_pts");
   ok = ok && LogOpen(LK_SIGNAL, "signal_close_utc_ms,bar_open_server,signal_close_server,signal_close_vn,dir,mode,signal_close_price,entry_expected,entry_sim,sl_initial,tp1_expected,tp2_expected,risk_px,lots_total,lots_tp1,lots_run,risk_cash,zone_level,atr,ema_fast,ema_slow,spread_pts");
   ok = ok && LogOpen(LK_LEG, "signal_close_utc_ms,leg,event_bar_close_utc_ms,why,fill,leg_R");
   ok = ok && LogOpen(LK_SLMOVE, "signal_close_utc_ms,event_bar_close_utc_ms,old_sl,new_sl,ext_extreme");
   ok = ok && LogOpen(LK_POSITION, "signal_close_utc_ms,dir,mode,entry_sim,sl_initial,sl_final,tp1_expected,tp1_fill,tp2_expected,tp2_fill,tp1_hit,part_why,run_why,exit_bar_close_utc_ms,R,pnl_usd,equity_paper");
   ok = ok && LogOpen(LK_SIZE_REJECT, "event_bar_close_utc_ms,dir,lots,dist_px,budget_usd");
   ok = ok && LogOpen(LK_SUMMARY, "positions,win,loss,be,winrate_pct,sumR,net_usd,paper_equity,spread_n,spread_median_pts,spread_min_pts,spread_max_pts,spread_unit");

   LogRow(LK_META, "ea_version," + GD0_EA_VERSION);
   LogRow(LK_META, "preset," + cfg.presetName);
   LogRow(LK_META, "config_id," + cfg.configId);
   LogRow(LK_META, "run_id," + g_runId);
   LogRow(LK_META, "symbol," + _Symbol);
   LogRow(LK_META, "period," + EnumToString(_Period));
   LogRow(LK_META, "tick_size," + DoubleToString(TickSz(), 8));
   LogRow(LK_META, "point," + DoubleToString(_Point, 8));
   LogRow(LK_META, "digits," + IntegerToString(_Digits));
   LogRow(LK_META, "volume_step," + DoubleToString(VolStep(), 8));
   LogRow(LK_META, "lot_step_used," + DoubleToString(LotStep(), 8));
   LogRow(LK_META, "contract_size," + DoubleToString(SymbolInfoDouble(_Symbol, SYMBOL_TRADE_CONTRACT_SIZE), 2));
   LogRow(LK_META, "mode,PAPER");
   LogRow(LK_META, "tester," + (IsTester() ? "1" : "0"));
   LogRow(LK_META, "server_tz," + EnumToString(InpServerTZ));
   LogRow(LK_META, "server_gmt_fixed," + IntegerToString(InpServerGMT));
   LogRow(LK_META, "session_start," + cfg.sessStart);
   LogRow(LK_META, "session_end," + cfg.sessEnd);
   LogRow(LK_META, "session_utc_offset," + IntegerToString(cfg.sessUTC));
   LogRow(LK_META, "risk_pct," + DoubleToString(cfg.riskPct, 2));
   LogRow(LK_META, "compound," + (cfg.compound ? "1" : "0"));
   LogRow(LK_META, "fixed_capital," + DoubleToString(cfg.fixedCapital, 2));
   LogRow(LK_META, "slip_ticks," + IntegerToString(cfg.slipTicks));
   LogRow(LK_META, "calc_bars," + IntegerToString(cfg.calcBars));
   LogRow(LK_META, "warmup_min," + IntegerToString(WARMUP_MIN));
   LogRow(LK_META, "min_idx," + IntegerToString(MinIdx()));
   LogRow(LK_META, "entry_extension_on," + (cfg.useExt ? "1" : "0"));
   LogRow(LK_META, "entry_extension_max," + DoubleToString(cfg.extMax, 2));
   LogRow(LK_META, "real_trading_compiled,0");
   LogRow(LK_META, "external_notify_compiled,0");
   LogRow(LK_META, "start_server," + TS(TimeCurrent()));

   if(!ok) Print("Mot so file log khong mo duoc - kiem tra Common\\Files");

   Print("EMA920 v1.1 GD0 khoi dong: preset=", cfg.presetName, " config_id=", cfg.configId, " run=", g_runId);
   return INIT_SUCCEEDED;
  }

void OnDeinit(const int reason)
  {
   double wr = (ST_n > 0) ? 100.0 * ST_w / ST_n : 0;
   int nS = ArraySize(g_sprAll);
   double med = 0, mn = 0, mx = 0;
   if(nS > 0)
     {
      double sorted[];
      ArrayResize(sorted, nS);
      for(int k = 0; k < nS; k++) sorted[k] = g_sprAll[k];
      ArraySort(sorted);
      med = (nS % 2 == 1) ? sorted[nS / 2] : 0.5 * (sorted[nS / 2 - 1] + sorted[nS / 2]);
      mn = sorted[0];
      mx = sorted[nS - 1];
     }
   PrintFormat("EMA920 SUMMARY: config=%s positions=%d win=%d loss=%d be=%d winrate=%.1f%% sumR=%.2f net=%.2f paperEq=%.2f spreadMedian=%.1f",
               cfg.configId, ST_n, ST_w, ST_l, ST_be, wr, ST_sumR, ST_net, G_paperEq, med);
   LogRow(LK_SUMMARY, IntegerToString(ST_n) + "," + IntegerToString(ST_w) + "," + IntegerToString(ST_l) + "," +
          IntegerToString(ST_be) + "," + DoubleToString(wr, 2) + "," + DoubleToString(ST_sumR, 4) + "," +
          DoubleToString(ST_net, 2) + "," + DoubleToString(G_paperEq, 2) + "," + IntegerToString(nS) + "," +
          DoubleToString(med, 2) + "," + DoubleToString(mn, 0) + "," + DoubleToString(mx, 0) + ",points");
   LogClose();
   Comment("");
  }

void OnTick()
  {
   datetime cur = iTime(_Symbol, _Period, 0);
   if(cur == 0 || cur == g_lastBarOpen) return;
   g_lastBarOpen = cur;
   OnNewBar();
  }

double OnTester()
  {
   return ST_sumR;
  }
//+------------------------------------------------------------------+
