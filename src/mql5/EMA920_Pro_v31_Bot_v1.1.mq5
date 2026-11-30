//+------------------------------------------------------------------+
//|                                     EMA920_Pro_v31_Bot_v1.1.mq5   |
//|  GD0-MQL5-002: EA v1.1 parity corrections R2 (M01-M04)            |
//|  Logic source of truth: baseline/pine/03_EMA_9_20_Cross_Pro_v3.1  |
//|  Scope: PAPER only, Strategy Tester only, M5. No real orders,     |
//|  no external notifications (compiled out, see GD0_* guards).      |
//|  Research aid only - not investment advice.                       |
//+------------------------------------------------------------------+
#property copyright "EMA920 v3.1 MT5 port - GD0 candidate"
#property version   "1.11"
#property description "EMA 9/20 Cross Pro v3.1 - PAPER only, Strategy Tester only, audit CSV"

//--- GD0 guards (compile-time). Do not change in GD0 ----------------
// Real order path. Keep this line commented out in GD0: undefined = real
// order code is compiled out. External notifications (Push/Email/Telegram)
// have no code at all in v1.1, so there is no flag for them.
// #define GD0_ALLOW_REAL_TRADING
#define GD0_REQUIRE_TESTER         1   // 1: refuse to run outside Strategy Tester
#define GD0_REQUIRE_M5             1   // 1: refuse any timeframe other than M5
#define GD0_EA_VERSION             "1.1.1-GD0"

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
   SRV_TZ_FIXED    = 1, // Fixed offset from InpServerGMT
   SRV_TZ_UNSET    = 2  // PO has not confirmed the broker server timezone
  };

//--- inputs ---------------------------------------------------------
// Preset A/B override every "config" input below. Inputs that are not
// part of configs/02_CONFIG_PRESETS.json (server time, log) still apply.
input group "0. Mode / preset"
input ENUM_PRESET   InpPreset     = PRESET_CUSTOM;       // Preset (A/B frozen from JSON)
input ENUM_BOT_MODE InpMode       = BOT_SIGNAL_PAPER;    // Mode (PAPER only)
input int           InpCalcBars   = 1500;                // Warmup window: bars required before processing (>= 1500)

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
input double InpQtyStepIn    = 0;     // Pine qtyStepIn (0 = use InpTVQtyStep = syminfo.mincontract)
input double InpFeePerLot    = 0;     // Pine feeReserve (USD/unit) - NOT SUPPORTED (must be 0)
input double InpExtraStopPx  = 0;     // Extra stop distance (price) - NOT SUPPORTED (must be 0)

input group "2b. TradingView spec (Pine META; no defaults - 0 = refuse to run)"
input double InpTVTickSize   = 0;     // syminfo.mintick (Pine META). 0 = NOT SET -> refuse
input double InpTVQtyStep    = 0;     // syminfo.mincontract (used when InpQtyStepIn = 0). 0 = NOT SET -> refuse
input double InpTVPointValue = 0;     // syminfo.pointvalue (Pine META). 0 = NOT SET -> refuse
input double InpTVFxRate     = 0;     // request.currency_rate(USD, syminfo.currency); 1.0 if currency = USD. 0 = NOT SET -> refuse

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
input ENUM_SERVER_TZ InpServerTZ = SRV_TZ_UNSET; // PO must confirm; unset refuses to run
input int            InpServerGMT = 99;          // Fixed UTC offset hours; 99 = not set

input group "9. P1 research flags (unsupported)"
input bool InpResearchOn = false; // Any P1 research flag ON - NOT SUPPORTED (must be false)

input group "10. Log & display"
input string InpRunId        = "";    // RUN_ID digits only, <= 16 chars (empty = auto yyyymmddhhmmss + seq)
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
string   g_runIdSource = "";

// run state (M02 warmup, M04 completeness)
bool     g_warmupReady = false;   // true once the full warmup window was processed
int      g_recvBars = 0;          // bars received by the last CopyRates
datetime g_firstRecvT = 0, g_lastRecvT = 0;
int      g_dataMissing = 0;       // window fell below calcBars after warmup
int      g_procResets = 0;        // last processed bar no longer in window (lineage lost)
int      g_procSkipped = 0;       // bars skipped between two processing steps
int      g_procN = 0;             // bars processed (includes warmup replay)
datetime g_firstProcT = 0, g_lastProcT = 0;
long     g_dataGaps = 0;          // consecutive-bar time gaps > one period (weekend closures expected)
long     g_maxGapSec = 0;
int      g_writeErr = 0;          // failed FileOpen / FileWriteString
string   g_fillKind = "";         // PaperLeg: how the last leg fill was produced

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
double   P_partQty = 0, P_runQty = 0, P_qtyTotal = 0, P_riskCash = 0;   // quantities in TradingView units (Pine qty)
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
// TradingView tick (Pine syminfo.mintick, from InpTVTickSize). Used for all rounding and slippage.
double TickSz()                     { return InpTVTickSize; }
// MT5 tick: diagnostics only (META), never used for rounding or size.
double MT5TickSz()
  {
   double t = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   return (t > 0) ? t : _Point;
  }
// Pine qtyStep = qtyStepIn > 0 ? qtyStepIn : syminfo.mincontract
double TVQtyStep()                  { return (cfg.qtyStepIn > 0) ? cfg.qtyStepIn : InpTVQtyStep; }
double EpsQ()                       { return MathMax(TVQtyStep() * 1e-6, 1e-10); }   // Pine epsQ
bool   IsDigits(string s)
  {
   int n = StringLen(s);
   if(n == 0) return false;
   for(int k = 0; k < n; k++)
     {
      ushort ch = StringGetCharacter(s, k);
      if(ch < '0' || ch > '9') return false;
     }
   return true;
  }
// Float-noise cleanup only (Pine has no digits rounding).
double Norm(double p)               { return NormalizeDouble(p, 8); }
double RoundTick(double p)          { double t = TickSz(); return Norm(MathRound(p / t) * t); }
double FloorTick(double p)          { double t = TickSz(); return Norm(MathFloor(p / t + 1e-8) * t); }
double CeilTick(double p)           { double t = TickSz(); return Norm(MathCeil(p / t - 1e-8) * t); }
double StopRound(double p, int d)   { return (d == 1) ? FloorTick(p) : CeilTick(p); }
double TargetRound(double p, int d) { return (d == 1) ? CeilTick(p) : FloorTick(p); }
double SlipPx()                     { return cfg.slipTicks * TickSz(); }
int DecimalPlacesForStep(double step)
  {
   if(step <= 0) return _Digits;
   double tolerance = MathMax(1e-18, MathAbs(step) * 1e-12);
   for(int dg = 0; dg <= 16; dg++)
     {
      double roundTrip = StringToDouble(DoubleToString(step, dg));
      if(MathAbs(step - roundTrip) <= tolerance) return dg;
     }
   return 16;
  }
int PriceLogDigits()
  {
   int dg = _Digits;
   if(InpTVTickSize > 0) dg = (int)MathMax(dg, DecimalPlacesForStep(InpTVTickSize));
   return (int)MathMin(dg, 16);
  }
// Display only: preserve both MT5 source precision and TV tick decimals. No strategy rounding is done here.
string P2S(double v)                { return (v == NA_PRICE) ? "NA" : DoubleToString(v, PriceLogDigits()); }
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
   if(InpServerTZ != SRV_TZ_NY_CLOSE) return 0; // ValidateConfig refuses an unset/unknown mode.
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
   g_recvBars = (got > 0) ? got : 0;
   // M02: nothing is processed until the full requested warmup window is present.
   if(got < cfg.calcBars) return false;
   if(r[0].time > r[got - 1].time) { Print("CopyRates order unexpected"); return false; }
   g_firstRecvT = r[0].time;
   g_lastRecvT = r[got - 1].time;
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
//| Sizing: TradingView model (Pine f_qty). MT5 spec is NOT used.     |
//+------------------------------------------------------------------+
// Pine riskCashNow = (compound ? strategy.equity : initial_capital) * riskPct / 100
// G_paperEq is kept in TradingView units (starts at initial capital).
double RiskBudget()
  {
   double base = cfg.compound ? G_paperEq : cfg.fixedCapital;
   return base * cfg.riskPct / 100.0;
  }
// Pine f_qty unit risk: (dist + slipPx + extraStopPx) * pointvalue / fxRate + feeReserve
// extraStopPx and feeReserve are validated to 0 in ValidateConfig.
double TVUnitRisk(double dist)
  {
   return (dist + SlipPx()) * InpTVPointValue / InpTVFxRate;
  }
// Pine f_qty: specOK and unitRisk > 0 and budget > 0 ? floor(budget / unitRisk / qtyStep) * qtyStep : 0
double CalcQtyTV(double budget, double dist)
  {
   double ur = TVUnitRisk(dist);
   if(!(ur > 0) || !(budget > 0)) return 0.0;
   double st = TVQtyStep();
   return MathFloor(budget / ur / st) * st;
  }
// Diagnostic only: would the MT5 broker spec accept this quantity unchanged?
// The simulated Pine quantity is never altered by this result.
string MT5SizeCheck(double qty)
  {
   double vmin = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double vmax = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   double vstp = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   if(vmin <= 0 || vstp <= 0) return "MT5_SPEC_MISSING";
   if(qty < vmin - 1e-9) return "BELOW_MT5_MIN";
   if(vmax > 0 && qty > vmax + 1e-9) return "ABOVE_MT5_MAX";
   double k = qty / vstp;
   if(MathAbs(k - MathRound(k)) > 1e-6) return "NOT_MT5_STEP_MULTIPLE";
   return "OK";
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
   // M04: never overwrite. FILE_WRITE truncates an existing file, so refuse instead.
   if(FileIsExist(nm, FILE_COMMON))
     {
      Print("GD0: file log da ton tai, khong ghi de: ", nm);
      g_writeErr++;
      return false;
     }
   int h = FileOpen(nm, FILE_WRITE | FILE_TXT | FILE_ANSI | FILE_COMMON);
   if(h == INVALID_HANDLE)
     {
      Print("Khong mo duoc file log: ", nm, " err=", GetLastError());
      g_writeErr++;
      return false;
     }
   g_fh[k] = h;
   if(FileWriteString(h, "config_id,run_id," + header + "\r\n") == 0) g_writeErr++;
   Print("GD0 log file: ", nm);
   return true;
  }
void LogRow(int k, string fields)
  {
   if(!g_logOn || g_fh[k] == INVALID_HANDLE) return;
   if(FileWriteString(g_fh[k], cfg.configId + "," + g_runId + "," + fields + "\r\n") == 0) g_writeErr++;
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
      if(d == 1) { if(target > 0 && to >= target) { fill = target; g_fillKind = "LIMIT_LEVEL"; return 1; } }
      else       { if(to >= stop) { fill = stop + slip; g_fillKind = "STOP_LEVEL_SLIP"; return -1; } }
     }
   else if(to < from)
     {
      if(d == 1) { if(to <= stop) { fill = stop - slip; g_fillKind = "STOP_LEVEL_SLIP"; return -1; } }
      else       { if(target > 0 && to <= target) { fill = target; g_fillKind = "LIMIT_LEVEL"; return 1; } }
     }
   return 0;
  }
int PaperLeg(int d, double stop, double target, int i, double &fill)
  {
   double o = gO[i], h = gH[i], l = gL[i];
   double slip = SlipPx();
   if(d == 1)
     {
      if(o <= stop) { fill = o - slip; g_fillKind = "STOP_GAP_OPEN_SLIP"; return -1; }
      if(target > 0 && o >= target) { fill = o; g_fillKind = "LIMIT_GAP_OPEN"; return 1; }
     }
   else
     {
      if(o >= stop) { fill = o + slip; g_fillKind = "STOP_GAP_OPEN_SLIP"; return -1; }
      if(target > 0 && o <= target) { fill = o; g_fillKind = "LIMIT_GAP_OPEN"; return 1; }
     }
   bool highFirst = (h - o) < (o - l);
   double p1 = highFirst ? h : l;
   double p2 = highFirst ? l : h;
   int r = SegHit(d, stop, target, o, p1, slip, fill);
   if(r != 0) return r;
   return SegHit(d, stop, target, p1, p2, slip, fill);
  }

// expected_level = the level the leg exited against (TP level for a TP exit, stop for a stop exit).
// fill_kind = how the simulated fill was produced (see PaperLeg). Actual exit price is `fill`.
void LogLeg(int i, string leg, string why, double fill, double legR, double level, string kind)
  {
   LogRow(LK_LEG, IntegerToString(P_key) + "," + leg + "," + IntegerToString(BarCloseUtcMs(gT[i])) + "," +
          why + "," + P2S(fill) + "," + D2S(legR, 4) + "," + P2S(level) + "," + kind);
  }

void PaperEvalBar(int i)
  {
   double fill = 0;
   if(P_partOpen)
     {
      g_fillKind = "";
      int r = PaperLeg(P_dir, P_sl, P_tp1, i, fill);
      if(r != 0)
        {
         P_partOpen = false;
         P_partFill = fill;
         P_partR = P_dir * (fill - P_entry) / P_risk;
         P_partWhy = (r == 1) ? "TP1" : "SL";
         if(r == 1) P_tp1Hit = true;
         LogLeg(i, "TP1", P_partWhy, fill, P_partR, (r == 1) ? P_tp1 : P_sl, g_fillKind);
        }
     }
   if(P_runOpen)
     {
      g_fillKind = "";
      int r = PaperLeg(P_dir, P_sl, P_runTP, i, fill);
      if(r != 0)
        {
         P_runOpen = false;
         P_runFill = fill;
         P_runR = P_dir * (fill - P_entry) / P_risk;
         P_runWhy = (r == 1) ? "TP2" : (P_tp1Hit ? "BE/Trail" : "SL");
         LogLeg(i, "RUN", P_runWhy, fill, P_runR, (r == 1) ? P_runTP : P_sl, g_fillKind);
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
   double tot = P_partQty + P_runQty;
   double posR = (tot > 0) ? (P_partQty * P_partR + P_runQty * P_runR) / tot : 0;
   double pnl = posR * P_riskCash;     // TradingView units (Pine: R x riskCash)
   G_paperEq += pnl;

   ST_n++;
   ST_sumR += posR;
   ST_net += pnl;
   if(pnl > 0) ST_w++;
   else if(pnl < 0) ST_l++;
   else ST_be++;

   // M03: a TP field holds a fill only when that leg really closed at its TP.
   // SL, BE/Trail and "no leg" give NA. The actual exit price of each leg is in LEG.
   string tp1Fill = (P_partWhy == "TP1") ? P2S(P_partFill) : "NA";
   string tp2Fill = (P_runWhy == "TP2") ? P2S(P_runFill) : "NA";
   string tp2Exp  = (P_runTP > 0) ? P2S(P_runTP) : "trail";
   // GD0 does not rebase targets on fill (simulated entry = expected entry), so post-fill == expected.
   LogRow(LK_POSITION, IntegerToString(P_key) + "," + IntegerToString(P_dir) + ",PAPER," +
          P2S(P_entry) + "," + P2S(P_sl0) + "," + P2S(P_sl) + "," +
          P2S(P_tp1) + "," + P2S(P_tp1) + "," + tp1Fill + "," +
          tp2Exp + "," + tp2Exp + "," + tp2Fill + "," +
          (P_tp1Hit ? "1" : "0") + "," + P_partWhy + "," + P_runWhy + "," +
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
   // Pine order: planned = round_to_mintick(close + d*slipPx); sl = f_stop; dist = d*(planned - sl)
   double planned = RoundTick(gC[i] + d * SlipPx());   // expected entry (close + slippage)
   double sl = StopRound(rawSL, d);
   double dist = d * (planned - sl);
   if(dist <= 0) return;

   // Pine: riskCashNow, then q = f_qty(riskCashNow, dist) when dist > 0
   double budget = RiskBudget();
   double qtyStep = TVQtyStep();
   double q = CalcQtyTV(budget, dist);
   // Pine gate: q >= qtyStep - epsQ and q > 0, otherwise no order
   if(!(q > 0) || q < qtyStep - EpsQ())
     {
      LogRow(LK_SIZE_REJECT, IntegerToString(BarCloseUtcMs(gT[i])) + "," + IntegerToString(d) + "," +
             D2S(q, 8) + "," + P2S(dist) + "," + D2S(budget, 2) + ",QTY_BELOW_STEP");
      G_lastEvent = "Tin hieu bi bo: khoi luong (TV) < qtyStep";
      return;
     }
   // Pine: units = int(round(q / qtyStep)); partUnits = int(floor(units * tp1Pct / 100)); pNoSplit
   int units = (int)MathRound(q / qtyStep);
   int partU = (int)MathFloor(units * cfg.tp1Pct / 100.0);
   if(cfg.tp1Pct > 0 && cfg.tp1Pct < 100 && partU == 0) partU = units;   // Pine pNoSplit fallback
   double partQty = partU * qtyStep;
   double runQty  = (units - partU) * qtyStep;
   string mt5Check = MT5SizeCheck(q);   // diagnostic only; q is never changed by the MT5 spec

   double zone = (d == 1) ? Above(i, planned + (cfg.tp1R + 0.25) * dist)
                          : Below(i, planned - (cfg.tp1R + 0.25) * dist);

   // Pine: upUsed/dnUsed := true when the order is placed
   if(d == 1) g_upUsed = true; else g_dnUsed = true;

   ResetPosition();
   P_in = true; P_real = false; P_dir = d; P_sigTime = gT[i];
   P_key = BarCloseUtcMs(gT[i]);
   P_sl0 = sl; P_sl = sl; P_zone = zone;
   P_partQty = partQty; P_runQty = runQty; P_qtyTotal = q;
   P_partR = 0; P_runR = 0; P_partWhy = "-"; P_runWhy = "-";

   double entry = planned;               // PAPER: simulated entry = expected entry (no fill rebase in GD0)
   P_entry = entry;
   P_risk = dist;                        // Pine pRisk = pDir*(pEntry - pSL0) with pEntry = planned
   P_tp1 = TargetRound(entry + d * cfg.tp1R * P_risk, d);
   P_runTP = (P_runQty > 0) ? Runner(entry, P_risk, zone, d) : 0.0;
   P_ext = entry;
   P_partOpen = (P_partQty > 0);
   P_runOpen = (P_runQty > 0);
   // Pine: pRiskCash = q * dist * pointvalue / pFX (TradingView units)
   P_riskCash = q * P_risk * InpTVPointValue / InpTVFxRate;

   DrawSignal(i, d);
   string side = (d == 1) ? "BUY" : "SELL";
   datetime closeServer = gT[i] + PeriodSeconds();
   string vn = TS(ServerToVN(closeServer));
   string tp2 = (P_runTP > 0) ? P2S(P_runTP) : "trail";
   G_lastSignal = side + " " + vn + " VN";
   G_lastEvent = side + " E " + P2S(P_entry) + " SL " + P2S(sl);

   LogRow(LK_SIGNAL, IntegerToString(P_key) + "," + TS(gT[i]) + "," + TS(closeServer) + "," + vn + "," +
          IntegerToString(d) + ",PAPER," + P2S(gC[i]) + "," + P2S(planned) + "," + P2S(P_entry) + "," + P2S(sl) + "," +
          P2S(P_tp1) + "," + tp2 + "," + P2S(P_risk) + "," + D2S(q, 8) + "," +
          D2S(P_partQty, 8) + "," + D2S(P_runQty, 8) + "," + D2S(budget, 2) + "," + D2S(P_riskCash, 2) + "," +
          D2S(TVUnitRisk(dist), 8) + "," + P2S(zone) + "," +
          Ind(gATR[i]) + "," + Ind(gEF[i]) + "," + Ind(gES[i]) + "," + IntegerToString(gSpr[i]) + "," + mt5Check);

   string msgLong = StringFormat("[EMA920 v1.1] %s %s M%d | Nen dong %s (VN) | Entry %s | SL %s | TP1 %s | TP2 %s | R=%s | Qty(TV) %s",
                                 side, _Symbol, PeriodSeconds() / 60, vn, P2S(P_entry), P2S(sl), P2S(P_tp1), tp2,
                                 P2S(P_risk), D2S(q, 8));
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

// M02: warmup evidence, written once when the first full window is replayed.
void LogWarmupMeta()
  {
   LogRow(LK_META, "warmup_requested_bars," + IntegerToString(cfg.calcBars));
   LogRow(LK_META, "warmup_received_bars," + IntegerToString(g_recvBars));
   LogRow(LK_META, "warmup_status," + ((g_n >= cfg.calcBars) ? "READY" : "NOT_READY"));
   LogRow(LK_META, "warmup_first_bar_server," + TS(g_firstRecvT));
   LogRow(LK_META, "warmup_first_bar_close_utc_ms," + IntegerToString(BarCloseUtcMs(g_firstRecvT)));
   LogRow(LK_META, "warmup_last_bar_server," + TS(g_lastRecvT));
   LogRow(LK_META, "warmup_last_bar_close_utc_ms," + IntegerToString(BarCloseUtcMs(g_lastRecvT)));
   LogRow(LK_META, "indicator_min_idx," + IntegerToString(MinIdx()));
   // Fraction of the initial SMA-seed difference still present at the last warmup bar.
   LogRow(LK_META, "ema_fast_seed_fraction_left," + DoubleToString(MathPow(1.0 - 2.0 / (cfg.fastLen + 1.0), g_n - 1), 12));
   LogRow(LK_META, "ema_slow_seed_fraction_left," + DoubleToString(MathPow(1.0 - 2.0 / (cfg.slowLen + 1.0), g_n - 1), 12));
   LogRow(LK_META, "ema_trend_seed_fraction_left," + DoubleToString(MathPow(1.0 - 2.0 / (cfg.trendLen + 1.0), g_n - 1), 12));
   LogRow(LK_META, "warmup_replay_mode,REPLAY_NO_ENTRY");
   LogRow(LK_META, "cross_state_replay_scope,AVAILABLE_WINDOW_ONLY");
   LogRow(LK_META, "cross_up_bar_server," + ((g_upTime == 0) ? "NA" : TS(g_upTime)));
   LogRow(LK_META, "cross_up_age_bars," + ((g_upTime == 0 || IndexOfTime(g_upTime) < 0) ? "NA" : IntegerToString(g_n - 1 - IndexOfTime(g_upTime))));
   LogRow(LK_META, "cross_up_prev_x," + IntegerToString(g_upPrevX));
   LogRow(LK_META, "cross_up_used," + (g_upUsed ? "1" : "0"));
   LogRow(LK_META, "cross_dn_bar_server," + ((g_dnTime == 0) ? "NA" : TS(g_dnTime)));
   LogRow(LK_META, "cross_dn_age_bars," + ((g_dnTime == 0 || IndexOfTime(g_dnTime) < 0) ? "NA" : IntegerToString(g_n - 1 - IndexOfTime(g_dnTime))));
   LogRow(LK_META, "cross_dn_prev_x," + IntegerToString(g_dnPrevX));
   LogRow(LK_META, "cross_dn_used," + (g_dnUsed ? "1" : "0"));
   LogRow(LK_META, "position_state_source,REPLAY_NO_ENTRY_INITIALIZED_FLAT");
   LogRow(LK_META, "equity_state_source,INITIAL_CAPITAL_NO_ENTRY_REPLAY");
   LogRow(LK_META, "start_state_position,FLAT");
   LogRow(LK_META, "start_state_equity_tv," + DoubleToString(G_paperEq, 2));
   LogRow(LK_META, "start_state_note,EA post-warmup state; Pine position/equity at this timestamp not reconstructed");
   LogRow(LK_META, "state_sync_status,UNVERIFIED");
   LogRow(LK_META, "parity_claim,UNVERIFIED");
  }

void OnNewBar()
  {
   if(!LoadData())
     {
      if(!g_firstRun) g_dataMissing++;   // window fell below calcBars after warmup
      return;
     }
   int c = g_n - 1;
   bool first = g_firstRun;
   int start;
   if(first)
     {
      // M02: replay the whole warmup window with entries disabled, so cross state,
      // PrevX and pivot-independent state come from loaded history, not the last bars only.
      start = 1;
     }
   else
     {
      int k = IndexOfTime(g_lastProcessed);
      if(k < 0) { g_procResets++; start = c; }   // lineage lost: last processed bar not in window
      else
        {
         int skipped = c - k - 1;
         if(skipped > 0) g_procSkipped += skipped;
         start = k + 1;
        }
     }
   for(int i = start; i <= c; i++)
     {
      if(i > 0)
        {
         long dt = (long)(gT[i] - gT[i - 1]);
         if(dt > PeriodSeconds()) { g_dataGaps++; if(dt > g_maxGapSec) g_maxGapSec = dt; }
        }
      if(g_firstProcT == 0) g_firstProcT = gT[i];
      g_lastProcT = gT[i];
      g_procN++;
      ProcessBar(i, (!first && i == c));
     }
   if(first) LogWarmupMeta(); // Capture rebuilt cross state, after no-entry replay.
   g_lastProcessed = gT[c];
   g_firstRun = false;
   g_warmupReady = true;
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
   if(InpServerTZ == SRV_TZ_UNSET) { Print("GD0: PO chua xac nhan mui gio server. Chon NY-close hoac Fixed sau khi co thong tin broker."); return false; }
   if(InpServerTZ != SRV_TZ_NY_CLOSE && InpServerTZ != SRV_TZ_FIXED) { Print("GD0: InpServerTZ khong hop le."); return false; }
   if(InpServerTZ == SRV_TZ_FIXED && (InpServerGMT < -12 || InpServerGMT > 14))
     { Print("GD0: InpServerGMT chua hop le (99 = chua nhap; gioi han UTC-12 den UTC+14)."); return false; }
   if(cfg.exitOnOpp) { Print("GD0: exitOnOpp chua ho tro (phai false)."); return false; }
   if(cfg.useADX) { Print("GD0: bo loc ADX chua ho tro (phai false)."); return false; }
   if(cfg.useHTF) { Print("GD0: HTF chua ho tro (phai false)."); return false; }
   if(cfg.researchOn) { Print("GD0: cac co nghien cuu P1 (tru Entry Extension) chua ho tro (phai OFF)."); return false; }
   if(cfg.feePerLot != 0) { Print("GD0: feeReserve chua ho tro (phai 0)."); return false; }
   if(cfg.extraStopPx != 0) { Print("GD0: extraStopPx chua ho tro (phai 0)."); return false; }
   // M01: TradingView spec must come from Pine META. 0 is not a valid default.
   if(!(InpTVTickSize > 0))   { Print("GD0: InpTVTickSize chua nhap (lay syminfo.mintick tu META Pine)."); return false; }
   if(!(TVQtyStep() > 0))     { Print("GD0: qtyStep TV chua nhap (InpTVQtyStep = syminfo.mincontract, hoac InpQtyStepIn > 0)."); return false; }
   if(!(InpTVPointValue > 0)) { Print("GD0: InpTVPointValue chua nhap (lay syminfo.pointvalue tu META Pine)."); return false; }
   if(!(InpTVFxRate > 0))     { Print("GD0: InpTVFxRate chua nhap (1.0 neu currency = USD, nguoc lai lay request.currency_rate)."); return false; }
   // M04: RUN_ID must be digits only (parity.py file pattern \d+).
   if(InpRunId != "" && (!IsDigits(InpRunId) || StringLen(InpRunId) > 16))
     { Print("GD0: InpRunId chi gom chu so, toi da 16 ky tu."); return false; }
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
// M04: RUN_ID is digits only (parity.py matches \d+). A RUN_ID is refused when any of its
// files already exists, because FILE_WRITE would truncate them. Auto ID = yyyymmddhhmmss + 2-digit seq.
bool RunIdFree(string runId)
  {
   for(int k = 0; k < LK_COUNT; k++)
     {
      string nm = StringFormat("EMA920_v11_%s_%s_%s.csv", cfg.configId, runId, g_kindNames[k]);
      if(FileIsExist(nm, FILE_COMMON)) return false;
     }
   return true;
  }
bool MakeRunId()
  {
   if(InpRunId != "")
     {
      g_runIdSource = "PO_INPUT";
      g_runId = InpRunId;
      return RunIdFree(g_runId);
     }
   MqlDateTime t;
   TimeToStruct(TimeLocal(), t);
   string base = StringFormat("%04d%02d%02d%02d%02d%02d", t.year, t.mon, t.day, t.hour, t.min, t.sec);
   for(int seq = 1; seq <= 99; seq++)
     {
      string cand = base + StringFormat("%02d", seq);
      if(RunIdFree(cand))
        {
         g_runId = cand;
         g_runIdSource = "AUTO_TIME_SEQ";
         return true;
        }
     }
   return false;
  }
void MetaS(string k, string v)         { LogRow(LK_META, k + "," + v); }
void MetaI(string k, long v)           { LogRow(LK_META, k + "," + IntegerToString(v)); }
void MetaD(string k, double v, int dg) { LogRow(LK_META, k + "," + DoubleToString(v, dg)); }
void MetaB(string k, bool v)           { LogRow(LK_META, k + "," + (v ? "1" : "0")); }
// Full configuration in META (M04: "META records full config").
void LogConfigMeta()
  {
   MetaI("fast_len", cfg.fastLen); MetaI("slow_len", cfg.slowLen); MetaI("sig_window", cfg.sigWindow);
   MetaB("need_beyond", cfg.needBeyond); MetaB("allow_long", cfg.allowLong); MetaB("allow_short", cfg.allowShort);
   MetaB("exit_on_opp", cfg.exitOnOpp);
   MetaD("qty_step_in", cfg.qtyStepIn, 8); MetaD("fee_per_lot", cfg.feePerLot, 8); MetaD("extra_stop_px", cfg.extraStopPx, 8);
   MetaI("swing_str", cfg.swingStr); MetaI("sl_lookback", cfg.slLookback); MetaD("sl_buf_atr", cfg.slBufATR, 4);
   MetaD("min_sl_atr", cfg.minSLATR, 4); MetaD("max_sl_atr", cfg.maxSLATR, 4); MetaI("atr_len", cfg.atrLen);
   MetaB("use_chop", cfg.useChop); MetaD("chop_max", cfg.chopMax, 2); MetaI("chop_len", cfg.chopLen);
   MetaB("use_whip", cfg.useWhip); MetaI("max_prev_x", cfg.maxPrevX); MetaI("whip_len", cfg.whipLen);
   MetaB("use_sep", cfg.useSep); MetaD("sep_min", cfg.sepMin, 4);
   MetaB("use_trend", cfg.useTrend); MetaI("trend_len", cfg.trendLen);
   MetaB("use_sess", cfg.useSess); MetaS("session_start", cfg.sessStart); MetaS("session_end", cfg.sessEnd);
   MetaI("session_utc_offset", cfg.sessUTC);
   MetaB("use_adx", cfg.useADX); MetaB("use_htf", cfg.useHTF); MetaB("research_on", cfg.researchOn);
   MetaB("use_room", cfg.useRoom); MetaD("min_room_r", cfg.minRoomR, 4);
   MetaI("piv_len", cfg.pivLen); MetaI("zone_age", cfg.zoneAge); MetaB("use_pdhl", cfg.usePDHL);
   MetaB("use_ext", cfg.useExt); MetaD("ext_max", cfg.extMax, 4);
   MetaD("tp1_r", cfg.tp1R, 4); MetaI("tp1_pct", cfg.tp1Pct); MetaD("be_off_r", cfg.beOffR, 4);
   MetaI("trail_mode", (long)cfg.trail); MetaI("trail_swing_n", cfg.trailSwN); MetaD("trail_atr_mult", cfg.trailATRm, 4);
   MetaI("run_mode", (long)cfg.runMode); MetaD("run_r", cfg.runR, 4);
   MetaD("risk_pct", cfg.riskPct, 4); MetaB("compound", cfg.compound); MetaD("fixed_capital", cfg.fixedCapital, 2);
   MetaI("slip_ticks", cfg.slipTicks);
   MetaI("calc_bars", cfg.calcBars); MetaI("warmup_min", WARMUP_MIN); MetaI("min_idx", MinIdx());
   MetaI("price_log_digits", PriceLogDigits());
  }

int OnInit()
  {
   g_logOn = InpLogCSV;
   for(int k = 0; k < LK_COUNT; k++) g_fh[k] = INVALID_HANDLE;

   if(InpPreset == PRESET_A) SetPresetA();
   else if(InpPreset == PRESET_B) SetPresetB();
   else SetCustomFromInputs();

   if(!ValidateConfig()) return INIT_PARAMETERS_INCORRECT;

   if(!MakeRunId())
     {
      Print("GD0: khong tao duoc RUN_ID (RUN_ID da ton tai file, hoac het 99 so thu tu). Tu choi chay, khong ghi de.");
      return INIT_FAILED;
     }
   G_paperEq = cfg.fixedCapital;

   bool ok = true;
   ok = ok && LogOpen(LK_META, "key,value");
   ok = ok && LogOpen(LK_BAR, "bar_open_server,bar_close_utc_ms,open,high,low,close,ema_fast,ema_slow,ema_trend,atr,chop,cross_up,cross_dn,prev_x,session_ok,spread_pts");
   ok = ok && LogOpen(LK_CANDIDATE, "signal_close_utc_ms,bar_open_server,dir,result,reasons,close,ema_fast,ema_slow,atr,chop,sep_atr,risk_atr,ext_atr,prev_x,spread_pts");
   ok = ok && LogOpen(LK_SIGNAL, "signal_close_utc_ms,bar_open_server,signal_close_server,signal_close_vn,dir,mode,signal_close_price,entry_expected,entry_sim,sl_initial,tp1_expected,tp2_expected,risk_px,qty_total_tv,qty_tp1_tv,qty_run_tv,budget_tv,risk_cash_tv,unit_risk_tv,zone_level,atr,ema_fast,ema_slow,spread_pts,mt5_size_check");
   ok = ok && LogOpen(LK_LEG, "signal_close_utc_ms,leg,event_bar_close_utc_ms,why,fill,leg_R,expected_level,fill_kind");
   ok = ok && LogOpen(LK_SLMOVE, "signal_close_utc_ms,event_bar_close_utc_ms,old_sl,new_sl,ext_extreme");
   ok = ok && LogOpen(LK_POSITION, "signal_close_utc_ms,dir,mode,entry_sim,sl_initial,sl_final,tp1_expected,tp1_post_fill,tp1_fill,tp2_expected,tp2_post_fill,tp2_fill,tp1_hit,part_why,run_why,exit_bar_close_utc_ms,R,pnl_tv,equity_tv");
   ok = ok && LogOpen(LK_SIZE_REJECT, "event_bar_close_utc_ms,dir,qty_tv,dist_px,budget_tv,reason");
   ok = ok && LogOpen(LK_SUMMARY, "positions,win,loss,be,winrate_pct,sumR,net_tv,equity_tv,spread_n,spread_median_pts,spread_min_pts,spread_max_pts,spread_unit,end_state,stop_reason,first_processed_bar_utc_ms,last_processed_bar_utc_ms,processed_bars,skipped_bars,process_resets,data_gap_bars,max_data_gap_sec,data_missing_events,write_errors,run_complete,incomplete_reason");
   if(!ok)
     {
      LogClose();
      Print("GD0: khong mo duoc day du file log. Khong chay (khong ghi de file cu).");
      return INIT_FAILED;
     }

   MetaS("ea_version", GD0_EA_VERSION);
   MetaS("run_id_source", g_runIdSource);
   MetaS("preset", cfg.presetName);
   MetaS("config_id", cfg.configId);
   MetaS("run_id", g_runId);
   MetaS("symbol", _Symbol);
   MetaS("period", EnumToString(_Period));
   MetaS("mode", "PAPER");
   MetaI("tester", IsTester() ? 1 : 0);
   MetaS("server_tz", EnumToString(InpServerTZ));
   MetaI("server_gmt_fixed", InpServerGMT);
   MetaI("real_trading_compiled", 0);
   MetaI("external_notify_compiled", 0);
   MetaS("start_server", TS(TimeCurrent()));
   // TradingView spec (Pine META, entered by PO). Used for every price and size calculation.
   MetaD("tv_tick_size", InpTVTickSize, 8);
   MetaD("tv_qty_step", TVQtyStep(), 8);
   MetaS("tv_qty_step_source", (cfg.qtyStepIn > 0) ? "INPUT_QTYSTEP" : "MINCONTRACT");
   MetaD("tv_point_value", InpTVPointValue, 8);
   MetaD("tv_fx_rate", InpTVFxRate, 8);
   MetaD("tv_slip_px", SlipPx(), 8);
   MetaD("tv_initial_capital", cfg.fixedCapital, 2);
   // MT5 broker spec (diagnostics only; never used for rounding or simulated size)
   MetaD("mt5_tick_size", MT5TickSz(), 8);
   MetaD("mt5_point", _Point, 8);
   MetaI("mt5_digits", _Digits);
   MetaD("mt5_volume_min", SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN), 8);
   MetaD("mt5_volume_max", SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX), 8);
   MetaD("mt5_volume_step", SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP), 8);
   MetaD("mt5_contract_size", SymbolInfoDouble(_Symbol, SYMBOL_TRADE_CONTRACT_SIZE), 2);
   LogConfigMeta();

   Print("EMA920 v1.1 GD0 khoi dong: preset=", cfg.presetName, " config_id=", cfg.configId, " run=", g_runId);
   return INIT_SUCCEEDED;
  }

string ReasonStr(const int reason)
  {
   switch(reason)
     {
      case REASON_PROGRAM:     return "PROGRAM";
      case REASON_REMOVE:      return "REMOVED";
      case REASON_RECOMPILE:   return "RECOMPILE";
      case REASON_CHARTCHANGE: return "CHART_CHANGE";
      case REASON_CHARTCLOSE:  return "CHART_CLOSE";
      case REASON_PARAMETERS:  return "PARAMETERS";
      case REASON_ACCOUNT:     return "ACCOUNT";
      case REASON_TEMPLATE:    return "TEMPLATE";
      case REASON_INITFAILED:  return "INIT_FAILED";
      case REASON_CLOSE:       return "TERMINAL_CLOSE";
     }
   return "OTHER_" + IntegerToString(reason);
  }
string UtcOrNA(datetime t) { return (t == 0) ? "NA" : IntegerToString(BarCloseUtcMs(t)); }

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
   // M04: a run is complete only when warmup was met, no data was missing, no bars were lost,
   // logs were open and no write failed. Otherwise it is marked incomplete with the reasons.
   string inc = "";
   if(!g_logOn) inc += "LOG_OFF|";
   if(!g_warmupReady) inc += "WARMUP_NOT_MET|";
   if(g_dataMissing > 0) inc += "DATA_MISSING|";
   if(g_procResets > 0 || g_procSkipped > 0) inc += "PROCESS_GAP|";
   if(g_writeErr > 0) inc += "WRITE_ERROR|";
   int runComplete = (inc == "") ? 1 : 0;
   if(inc == "") inc = "NONE";
   string endState = P_in ? "OPEN_AT_STOP" : "FLAT";
   PrintFormat("EMA920 SUMMARY: config=%s run=%s complete=%d positions=%d win=%d loss=%d be=%d winrate=%.1f%% sumR=%.2f net=%.2f equityTV=%.2f spreadMedian=%.1f",
               cfg.configId, g_runId, runComplete, ST_n, ST_w, ST_l, ST_be, wr, ST_sumR, ST_net, G_paperEq, med);
   LogRow(LK_SUMMARY, IntegerToString(ST_n) + "," + IntegerToString(ST_w) + "," + IntegerToString(ST_l) + "," +
          IntegerToString(ST_be) + "," + DoubleToString(wr, 2) + "," + DoubleToString(ST_sumR, 4) + "," +
          DoubleToString(ST_net, 2) + "," + DoubleToString(G_paperEq, 2) + "," + IntegerToString(nS) + "," +
          DoubleToString(med, 2) + "," + DoubleToString(mn, 0) + "," + DoubleToString(mx, 0) + ",points," +
          endState + "," + ReasonStr(reason) + "," + UtcOrNA(g_firstProcT) + "," + UtcOrNA(g_lastProcT) + "," +
          IntegerToString(g_procN) + "," + IntegerToString(g_procSkipped) + "," + IntegerToString(g_procResets) + "," +
          IntegerToString(g_dataGaps) + "," + IntegerToString(g_maxGapSec) + "," + IntegerToString(g_dataMissing) + "," +
          IntegerToString(g_writeErr) + "," + IntegerToString(runComplete) + "," + inc);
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
