//+------------------------------------------------------------------+
//|                                          EMA920_Pro_v31_Bot.mq5  |
//|  Port tu Pine "EMA 9/20 Cross Pro v3.1" voi cau hinh cua ban     |
//|  - Bao tin hieu: Push MT5 (mien phi), Telegram, Email, Alert      |
//|  - Che do PAPER: mo phong lenh ao giong TradingView (de doi chieu)|
//|  - Che do AUTO : vao lenh that, 2 position (TP1 + RUN), BE, R-Step|
//|  Nghien cuu ky thuat - khong phai loi khuyen dau tu.              |
//+------------------------------------------------------------------+
#property copyright "EMA920 v3.1 MT5 port"
#property version   "1.00"
#property description "EMA 9/20 Cross Pro v3.1 - signal bot + paper/auto trade"

#include <Trade\Trade.mqh>

#define NA_PRICE EMPTY_VALUE

//--- enums ----------------------------------------------------------
enum ENUM_BOT_MODE
  {
   BOT_SIGNAL_PAPER = 0, // Bao tin hieu + lenh ao (giong TradingView)
   BOT_AUTO_TRADE   = 1  // Tu dong vao lenh that (can tai khoan HEDGING)
  };
enum ENUM_TRAIL_MODE
  {
   TRAIL_RSTEP = 0, // R-Step
   TRAIL_SWING = 1, // Swing
   TRAIL_ATR   = 2, // ATR
   TRAIL_NONE  = 3  // Khong
  };
enum ENUM_RUNNER_MODE
  {
   RUNNER_NEXT_ZONE  = 0, // Vung can ke tiep
   RUNNER_FIXED_R    = 1, // R co dinh
   RUNNER_TRAIL_ONLY = 2  // Chi trailing
  };
enum ENUM_SERVER_TZ
  {
   SRV_TZ_NY_CLOSE = 0, // GMT+2 / GMT+3 theo DST My (da so broker)
   SRV_TZ_FIXED    = 1, // Co dinh theo InpServerGMT
   SRV_TZ_AUTO     = 2  // Tu dong (chi live; tester dung NY close)
  };

//--- inputs (mac dinh = cau hinh TradingView cua ban) ---------------
input group "0. Che do"
input ENUM_BOT_MODE InpMode     = BOT_SIGNAL_PAPER; // Che do chay
input ulong         InpMagic    = 920031;           // Magic number
input int           InpCalcBars = 1500;             // So nen tinh chi bao (warmup EMA200)
input int           InpMaxDevPts = 50;              // Do lech gia toi da khi vao lenh (points)

input group "1. EMA & tin hieu"
input int  InpFastLen    = 9;     // EMA nhanh
input int  InpSlowLen    = 20;    // EMA cham
input int  InpSigWindow  = 3;     // Cua so xac nhan sau diem cat (nen)
input bool InpNeedBeyond = false; // Nen xac nhan dong vuot 2 EMA, cung mau
input bool InpAllowLong  = true;  // Cho phep Buy
input bool InpAllowShort = true;  // Cho phep Sell

input group "2. Von & rui ro"
input double InpRiskPct      = 0.75; // Rui ro moi lenh (% von)
input bool   InpCompound     = true; // Tinh % tren equity hien tai (lai kep)
input double InpFixedCapital = 2500; // Von ban dau (paper trong tester / khi tat lai kep)
input int    InpSlipTicks    = 5;    // Slippage du kien (tick)
input double InpFeePerLot    = 0.0;  // Du phong phi 2 chieu (USD/lot)

input group "3. Stop Loss (dinh/day gan nhat)"
input int    InpSwingStr   = 2;    // Do manh swing (nen moi ben)
input int    InpSlLookback = 15;   // Tim swing trong toi da N nen
input double InpSlBufATR   = 0.10; // Buffer ngoai swing (x ATR)
input double InpMinSLATR   = 0.50; // SL toi thieu (x ATR)
input double InpMaxSLATR   = 2.50; // SL toi da (x ATR) - xa hon thi bo lenh
input int    InpAtrLen     = 14;   // Chu ky ATR (RMA nhu Pine)

input group "4. Loc sideway / nhieu"
input bool   InpUseChop   = true;    // Loc Choppiness
input double InpChopMax   = 55.0;    // Choppiness toi da
input int    InpChopLen   = 14;      // Chu ky Choppiness
input bool   InpUseWhip   = true;    // Loc whipsaw
input int    InpMaxPrevX  = 1;       // So lan cat truoc do toi da
input int    InpWhipLen   = 20;      // Trong N nen
input bool   InpUseSep    = true;    // Loc do mo 2 EMA
input double InpSepMin    = 0.05;    // Khoang cach 2 EMA toi thieu (x ATR)
input bool   InpUseTrend  = true;    // Thuan xu huong EMA dai
input int    InpTrendLen  = 200;     // Chu ky EMA xu huong
input bool   InpUseSess   = true;    // Chi trade trong phien
input string InpSessStart = "06:00"; // Phien bat dau (HH:MM)
input string InpSessEnd   = "23:30"; // Phien ket thuc (HH:MM, khong gom)
input int    InpSessUTC   = 7;       // Mui gio phien (UTC+7 = Viet Nam)
input ENUM_SERVER_TZ InpServerTZ = SRV_TZ_NY_CLOSE; // Mui gio server broker
input int    InpServerGMT = 2;       // GMT server (khi chon Co dinh)

input group "5. Vung can (S/R)"
input bool   InpUseRoom  = false; // Yeu cau du khoang trong toi vung can
input double InpMinRoomR = 0.8;   // Khoang trong toi thieu (x R)
input int    InpPivLen   = 10;    // Do manh pivot S/R (nen moi ben)
input int    InpZoneAge  = 150;   // Chi xet pivot trong N nen
input bool   InpUsePDHL  = true;  // Them High/Low ngay hom truoc

input group "6. Quan ly lenh"
input double           InpTP1R      = 1.0;              // TP1 (x R)
input int              InpTP1Pct    = 50;               // % khoi luong chot tai TP1
input double           InpBeOffR    = 0.05;             // Doi SL ve BE + (x R)
input ENUM_TRAIL_MODE  InpTrail     = TRAIL_RSTEP;      // Trailing sau TP1
input int              InpTrailSwN  = 5;                // Swing trailing: N nen
input double           InpTrailATRm = 2.0;              // ATR trailing: he so
input ENUM_RUNNER_MODE InpRunMode   = RUNNER_NEXT_ZONE; // TP phan con lai
input double           InpRunR      = 3.0;              // TP theo R (x R)

input group "7. Thong bao"
input bool   InpAlertPopup   = true;  // Alert popup tren MT5
input bool   InpPush         = true;  // Push ve app MT5 dien thoai (MetaQuotes ID)
input bool   InpEmail        = false; // Email (cau hinh trong MT5)
input bool   InpTelegram     = false; // Telegram
input string InpTgToken      = "";    // Telegram bot token
input string InpTgChatId     = "";    // Telegram chat id
input bool   InpNotifyManage = true;  // Bao ca TP1 / doi SL / dong lenh

input group "8. Log & hien thi"
input bool   InpLogCSV        = true;                 // Ghi log CSV (thu muc Common\Files)
input bool   InpLogCandidates = true;                 // Ghi moi nen ung vien (de doi chieu)
input string InpLogFile       = "EMA920_v31_log.csv"; // Ten file log
input bool   InpDrawArrows    = true;                 // Ve mui ten tin hieu
input bool   InpShowPanel     = true;                 // Bang trang thai tren chart

//--- globals --------------------------------------------------------
CTrade   g_trade;

int      g_n = 0;
datetime gT[];
double   gO[], gH[], gL[], gC[];
double   gEF[], gES[], gET[], gTR[], gATR[];

int      g_sessStartMin = 360, g_sessEndMin = 1410;

// cross state (giong upBar/upUsed/upPrevX cua Pine)
datetime g_upTime = 0, g_dnTime = 0;
int      g_upPrevX = 0, g_dnPrevX = 0;
bool     g_upUsed = true, g_dnUsed = true;

datetime g_lastBarOpen = 0;
datetime g_lastProcessed = 0;
bool     g_firstRun = true;

// position state
bool     P_in = false, P_real = false;
int      P_dir = 0;
datetime P_sigTime = 0;
double   P_entry = 0, P_sl0 = 0, P_sl = 0, P_risk = 0, P_tp1 = 0, P_runTP = 0, P_zone = NA_PRICE, P_ext = 0;
double   P_partLots = 0, P_runLots = 0, P_riskCash = 0;
bool     P_partOpen = false, P_runOpen = false, P_tp1Hit = false;
double   P_partR = 0, P_runR = 0, P_partPnl = 0, P_runPnl = 0;
ulong    P_tkPart = 0, P_tkRun = 0, P_idPart = 0, P_idRun = 0;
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
double Norm(double p)          { return NormalizeDouble(p, _Digits); }
double RoundTick(double p)     { double t = TickSz(); return Norm(MathRound(p / t) * t); }
double FloorTick(double p)     { double t = TickSz(); return Norm(MathFloor(p / t + 1e-8) * t); }
double CeilTick(double p)      { double t = TickSz(); return Norm(MathCeil(p / t - 1e-8) * t); }
double StopRound(double p, int d)   { return (d == 1) ? FloorTick(p) : CeilTick(p); }
double TargetRound(double p, int d) { return (d == 1) ? CeilTick(p) : FloorTick(p); }
double SlipPx()                { return InpSlipTicks * TickSz(); }
string P2S(double v)           { return (v == NA_PRICE) ? "NA" : DoubleToString(v, _Digits); }
string D2S(double v, int dg = 4) { return (v == NA_PRICE) ? "NA" : DoubleToString(v, dg); }
string TS(datetime t)          { return TimeToString(t, TIME_DATE | TIME_MINUTES); }

//--- time zone -------------------------------------------------------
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
bool IsUSDST(datetime t)
  {
   MqlDateTime s;
   TimeToStruct(t, s);
   datetime a = NthSunday(s.year, 3, 2) + 7 * 3600;
   datetime b = NthSunday(s.year, 11, 1) + 6 * 3600;
   return (t >= a && t < b);
  }
int ServerGMTOffsetSec(datetime t)
  {
   if(InpServerTZ == SRV_TZ_FIXED) return InpServerGMT * 3600;
   if(InpServerTZ == SRV_TZ_AUTO && !IsTester())
     {
      long diff = (long)(TimeTradeServer() - TimeGMT());
      return (int)(MathRound(diff / 1800.0) * 1800);
     }
   return IsUSDST(t) ? 3 * 3600 : 2 * 3600;
  }
datetime ServerToUTC(datetime t) { return t - ServerGMTOffsetSec(t); }
datetime ServerToVN(datetime t)  { return ServerToUTC(t) + 7 * 3600; }

int ParseHHMM(string s)
  {
   int p = StringFind(s, ":");
   if(p < 0) return -1;
   int h = (int)StringToInteger(StringSubstr(s, 0, p));
   int m = (int)StringToInteger(StringSubstr(s, p + 1));
   if(h < 0 || h > 24 || m < 0 || m > 59) return -1;
   return h * 60 + m;
  }
// Pine: time(timeframe.period, "0600-2330", tz) -> gio MO nen nam trong phien
bool InSession(datetime barOpenServer)
  {
   datetime loc = ServerToUTC(barOpenServer) + InpSessUTC * 3600;
   MqlDateTime s;
   TimeToStruct(loc, s);
   int m = s.hour * 60 + s.min;
   if(g_sessStartMin <= g_sessEndMin) return (m >= g_sessStartMin && m < g_sessEndMin);
   return (m >= g_sessStartMin || m < g_sessEndMin);
  }

//+------------------------------------------------------------------+
//| Indicators (Pine-compatible)                                      |
//+------------------------------------------------------------------+
// ta.ema: khoi tao bang SMA cua 'len' nen dau, sau do de quy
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
// ta.atr = ta.rma(ta.tr(true), len)  (Wilder) - KHAC iATR cua MT5 (SMA)
void CalcATR(int n)
  {
   ArrayResize(gTR, n);
   ArrayResize(gATR, n);
   int len = InpAtrLen;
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
   int m = InpTrendLen;
   m = MathMax(m, InpSlowLen + InpWhipLen + 2);
   m = MathMax(m, InpSlLookback + InpSwingStr + 5);
   m = MathMax(m, InpPivLen * 2 + InpZoneAge + 2);
   m = MathMax(m, InpAtrLen + InpChopLen + 2);
   m = MathMax(m, InpTrailSwN + 2);
   return m + 5;
  }

bool LoadData()
  {
   MqlRates r[];
   ArraySetAsSeries(r, false);
   int got = CopyRates(_Symbol, _Period, 1, InpCalcBars, r);   // chi nen DA DONG
   if(got < MinIdx() + 30) return false;
   if(r[0].time > r[got - 1].time) { Print("CopyRates order unexpected"); return false; }
   g_n = got;
   ArrayResize(gT, got); ArrayResize(gO, got); ArrayResize(gH, got);
   ArrayResize(gL, got); ArrayResize(gC, got);
   for(int i = 0; i < got; i++)
     {
      gT[i] = r[i].time; gO[i] = r[i].open; gH[i] = r[i].high;
      gL[i] = r[i].low;  gC[i] = r[i].close;
     }
   CalcEMA(gC, got, InpFastLen, gEF);
   CalcEMA(gC, got, InpSlowLen, gES);
   CalcEMA(gC, got, InpTrendLen, gET);
   CalcATR(got);
   return true;
  }

double Chop(int i)
  {
   int len = InpChopLen;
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
   for(int k = i - InpWhipLen + 1; k <= i; k++)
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

// Pine f_swingStopLong: swing low gan nhat (so sanh KHONG chat), min low tu nen hien tai -> swing
double SwingLowRaw(int i)
  {
   int idx = -1;
   for(int off = InpSwingStr; off <= InpSlLookback; off++)
     {
      bool piv = true;
      for(int j = 1; j <= InpSwingStr; j++)
        {
         if(gL[i - (off - j)] < gL[i - off] || gL[i - (off + j)] < gL[i - off]) { piv = false; break; }
        }
      if(piv) { idx = off; break; }
     }
   int upto = (idx < 0) ? InpSlLookback : idx;
   double m = gL[i];
   for(int k = 1; k <= upto; k++) m = MathMin(m, gL[i - k]);
   return m;
  }
double SwingHighRaw(int i)
  {
   int idx = -1;
   for(int off = InpSwingStr; off <= InpSlLookback; off++)
     {
      bool piv = true;
      for(int j = 1; j <= InpSwingStr; j++)
        {
         if(gH[i - (off - j)] > gH[i - off] || gH[i - (off + j)] > gH[i - off]) { piv = false; break; }
        }
      if(piv) { idx = off; break; }
     }
   int upto = (idx < 0) ? InpSlLookback : idx;
   double m = gH[i];
   for(int k = 1; k <= upto; k++) m = MathMax(m, gH[i - k]);
   return m;
  }

// ta.pivothigh/pivotlow(pivLen, pivLen). Luu y: cach xu ly gia BANG NHAU can doi chieu voi TradingView.
bool IsPivHigh(int p)
  {
   if(p - InpPivLen < 0 || p + InpPivLen >= g_n) return false;
   for(int k = 1; k <= InpPivLen; k++)
      if(gH[p - k] > gH[p] || gH[p + k] > gH[p]) return false;
   return true;
  }
bool IsPivLow(int p)
  {
   if(p - InpPivLen < 0 || p + InpPivLen >= g_n) return false;
   for(int k = 1; k <= InpPivLen; k++)
      if(gL[p - k] < gL[p] || gL[p + k] < gL[p]) return false;
   return true;
  }

// PDH/PDL = nen D1 truoc ngay chua nen i (theo gio server broker)
double PrevDayHL(int i, bool wantHigh)
  {
   int d = iBarShift(_Symbol, PERIOD_D1, gT[i], false);
   if(d < 0) return NA_PRICE;
   double v = wantHigh ? iHigh(_Symbol, PERIOD_D1, d + 1) : iLow(_Symbol, PERIOD_D1, d + 1);
   return (v > 0) ? v : NA_PRICE;
  }

// Pine f_above: muc S/R gan nhat phia tren px (pivot high + pivot low + PDH/PDL)
double Above(int i, double px)
  {
   double best = NA_PRICE;
   int from = MathMax(InpPivLen, i - InpZoneAge);
   for(int p = from; p <= i - InpPivLen; p++)
     {
      if(IsPivHigh(p) && gH[p] > px) best = (best == NA_PRICE) ? gH[p] : MathMin(best, gH[p]);
      if(IsPivLow(p)  && gL[p] > px) best = (best == NA_PRICE) ? gL[p] : MathMin(best, gL[p]);
     }
   if(InpUsePDHL)
     {
      double ph = PrevDayHL(i, true), pl = PrevDayHL(i, false);
      if(ph != NA_PRICE && ph > px) best = (best == NA_PRICE) ? ph : MathMin(best, ph);
      if(pl != NA_PRICE && pl > px) best = (best == NA_PRICE) ? pl : MathMin(best, pl);
     }
   return best;
  }
double Below(int i, double px)
  {
   double best = NA_PRICE;
   int from = MathMax(InpPivLen, i - InpZoneAge);
   for(int p = from; p <= i - InpPivLen; p++)
     {
      if(IsPivHigh(p) && gH[p] < px) best = (best == NA_PRICE) ? gH[p] : MathMax(best, gH[p]);
      if(IsPivLow(p)  && gL[p] < px) best = (best == NA_PRICE) ? gL[p] : MathMax(best, gL[p]);
     }
   if(InpUsePDHL)
     {
      double ph = PrevDayHL(i, true), pl = PrevDayHL(i, false);
      if(ph != NA_PRICE && ph < px) best = (best == NA_PRICE) ? ph : MathMax(best, ph);
      if(pl != NA_PRICE && pl < px) best = (best == NA_PRICE) ? pl : MathMax(best, pl);
     }
   return best;
  }

double LowestLow(int i, int len)   { double m = gL[i]; for(int k = 1; k < len; k++) m = MathMin(m, gL[i - k]); return m; }
double HighestHigh(int i, int len) { double m = gH[i]; for(int k = 1; k < len; k++) m = MathMax(m, gH[i - k]); return m; }

// Pine f_runner
double Runner(double entry, double risk, double zone, int d)
  {
   if(InpRunMode == RUNNER_TRAIL_ONLY) return 0.0;
   double fixedTP = entry + d * InpRunR * risk;
   bool zoneOK = (zone != NA_PRICE) && (d * (zone - entry) > (InpTP1R + 0.25) * risk);
   double chosen = (InpRunMode == RUNNER_FIXED_R || !zoneOK) ? fixedTP : zone;
   return TargetRound(chosen, d);
  }

//+------------------------------------------------------------------+
//| Sizing                                                            |
//+------------------------------------------------------------------+
double VolStep() { double s = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP); return (s > 0) ? s : 0.01; }
double LossPerLot(int d, double entry, double stopPx)
  {
   double pr = 0.0;
   ENUM_ORDER_TYPE ot = (d == 1) ? ORDER_TYPE_BUY : ORDER_TYPE_SELL;
   if(!OrderCalcProfit(ot, _Symbol, 1.0, entry, stopPx, pr)) return -1.0;
   return MathAbs(pr);
  }
double RiskBudget(bool real)
  {
   double base = InpFixedCapital;
   if(InpCompound) base = (real || !IsTester()) ? AccountInfoDouble(ACCOUNT_EQUITY) : G_paperEq;
   return base * InpRiskPct / 100.0;
  }
double CalcLots(int d, double entry, double dist, double budget)
  {
   double lpl = LossPerLot(d, entry, entry - d * (dist + SlipPx()));
   if(lpl <= 0) return 0.0;
   lpl += InpFeePerLot;
   double step = VolStep();
   double lots = MathFloor(budget / lpl / step + 1e-9) * step;
   double vmax = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   if(vmax > 0 && lots > vmax) lots = MathFloor(vmax / step) * step;
   return NormalizeDouble(lots, 8);
  }
bool TradingAllowed()
  {
   return (bool)TerminalInfoInteger(TERMINAL_TRADE_ALLOWED) && (bool)MQLInfoInteger(MQL_TRADE_ALLOWED);
  }

//+------------------------------------------------------------------+
//| Notifications & log                                               |
//+------------------------------------------------------------------+
string UrlEncode(string s)
  {
   uchar b[];
   int n = StringToCharArray(s, b, 0, WHOLE_ARRAY, CP_UTF8);
   string out = "";
   for(int k = 0; k < n - 1; k++)
     {
      uchar ch = b[k];
      if((ch >= 'A' && ch <= 'Z') || (ch >= 'a' && ch <= 'z') || (ch >= '0' && ch <= '9') ||
         ch == '-' || ch == '_' || ch == '.' || ch == '~')
         out += CharToString(ch);
      else
         out += StringFormat("%%%02X", (int)ch);
     }
   return out;
  }
bool SendTelegram(string msg)
  {
   if(InpTgToken == "" || InpTgChatId == "") return false;
   string url = "https://api.telegram.org/bot" + InpTgToken + "/sendMessage";
   string body = "chat_id=" + InpTgChatId + "&text=" + UrlEncode(msg);
   uchar ub[];
   int len = StringToCharArray(body, ub, 0, WHOLE_ARRAY, CP_UTF8);
   if(len < 1) return false;
   char data[];
   ArrayResize(data, len - 1);                       // bo ky tu ket thuc chuoi
   for(int k = 0; k < len - 1; k++) data[k] = (char)ub[k];
   char result[];
   string resHeaders;
   string headers = "Content-Type: application/x-www-form-urlencoded\r\n";
   ResetLastError();
   int code = WebRequest("POST", url, headers, 5000, data, result, resHeaders);
   if(code == -1)
     {
      Print("Telegram loi ", GetLastError(),
            " - them https://api.telegram.org vao Tools > Options > Expert Advisors > Allow WebRequest");
      return false;
     }
   if(code != 200)
     {
      int rn = ArraySize(result);
      uchar rb[];
      ArrayResize(rb, rn);
      for(int k = 0; k < rn; k++) rb[k] = (uchar)result[k];
      Print("Telegram HTTP ", code, ": ", CharArrayToString(rb, 0, WHOLE_ARRAY, CP_UTF8));
     }
   return (code == 200);
  }
void Notify(string msgLong, string msgShort)
  {
   Print(msgLong);
   if(IsTester()) return;
   if(InpAlertPopup) Alert(msgLong);
   if(InpPush && !SendNotification(StringSubstr(msgShort, 0, 255)))
      Print("Push loi ", GetLastError(), " - kiem tra MetaQuotes ID trong Tools > Options > Notifications");
   if(InpEmail) SendMail("EMA920 v3.1", msgLong);
   if(InpTelegram) SendTelegram(msgLong);
  }
void LogRow(string kind, string fields)
  {
   if(!InpLogCSV) return;
   int h = FileOpen(InpLogFile, FILE_READ | FILE_WRITE | FILE_TXT | FILE_ANSI | FILE_COMMON | FILE_SHARE_READ | FILE_SHARE_WRITE);
   if(h == INVALID_HANDLE) return;
   FileSeek(h, 0, SEEK_END);
   FileWriteString(h, kind + "," + fields + "\r\n");
   FileClose(h);
  }
void LogHeaders()
  {
   LogRow("META", _Symbol + "," + EnumToString(_Period) + ",tick=" + DoubleToString(TickSz(), 8) +
          ",contract=" + DoubleToString(SymbolInfoDouble(_Symbol, SYMBOL_TRADE_CONTRACT_SIZE), 2) +
          ",mode=" + EnumToString(InpMode) + ",risk=" + DoubleToString(InpRiskPct, 2) +
          ",tz=" + EnumToString(InpServerTZ) + ",start=" + TS(TimeCurrent()));
   LogRow("HDR_CANDIDATE", "bar_open_server,bar_open_vn,dir,result,reasons,close,atr,chop,sep_atr,risk_atr,prevX");
   LogRow("HDR_SIGNAL", "bar_open_server,bar_close_vn,dir,mode,signal_close,entry,sl,tp1,tp2,risk_px,lots,part_lots,run_lots,risk_cash,zone,atr");
   LogRow("HDR_LEG", "bar_open_server,leg,why,fill,leg_R,pnl");
   LogRow("HDR_SLMOVE", "bar_open_server,old_sl,new_sl,ext");
   LogRow("HDR_POSITION", "signal_bar_server,exit_bar_server,dir,mode,entry,sl0,sl_final,tp1,tp2,tp1_hit,R,pnl,equity_paper");
   LogRow("HDR_SIZE_REJECT", "bar_open_server,dir,lots,dist,budget");
  }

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
//| Real orders                                                       |
//+------------------------------------------------------------------+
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
      if((ulong)PositionGetInteger(POSITION_MAGIC) != InpMagic) continue;
      ulong id = (ulong)PositionGetInteger(POSITION_IDENTIFIER);
      bool match = (posId != 0) ? (id == posId) : (PositionGetString(POSITION_COMMENT) == cmt && tk != P_tkPart);
      if(match)
        {
         ticket = tk;
         posId  = id;
         openPx = PositionGetDouble(POSITION_PRICE_OPEN);
         return true;
        }
     }
   Print("Khong tim thay position vua mo: ", cmt);
   return false;
  }

void LegHistory(ulong posId, int &reason, double &px, double &pnl)
  {
   reason = -1; px = 0; pnl = 0;
   if(posId == 0 || !HistorySelectByPosition((long)posId)) return;
   int nd = HistoryDealsTotal();
   for(int k = 0; k < nd; k++)
     {
      ulong dt = HistoryDealGetTicket(k);
      if(dt == 0) continue;
      pnl += HistoryDealGetDouble(dt, DEAL_PROFIT) + HistoryDealGetDouble(dt, DEAL_COMMISSION) + HistoryDealGetDouble(dt, DEAL_SWAP);
      long en = HistoryDealGetInteger(dt, DEAL_ENTRY);
      if(en == DEAL_ENTRY_OUT || en == DEAL_ENTRY_OUT_BY)
        {
         reason = (int)HistoryDealGetInteger(dt, DEAL_REASON);
         px = HistoryDealGetDouble(dt, DEAL_PRICE);
        }
     }
  }

void CloseAllLegs()
  {
   if(P_partOpen && P_tkPart > 0 && PositionSelectByTicket(P_tkPart)) g_trade.PositionClose(P_tkPart);
   if(P_runOpen && P_tkRun > 0 && PositionSelectByTicket(P_tkRun)) g_trade.PositionClose(P_tkRun);
  }

// Pine dat lai stop cho moi leg con mo tai luc dong nen
void ApplyRealStop()
  {
   double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   double minDist = (double)SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL) * _Point;
   ulong tks[2];
   tks[0] = P_partOpen ? P_tkPart : 0;
   tks[1] = P_runOpen ? P_tkRun : 0;
   for(int k = 0; k < 2; k++)
     {
      ulong tk = tks[k];
      if(tk == 0 || !PositionSelectByTicket(tk)) continue;
      double tp = PositionGetDouble(POSITION_TP);
      double px = (P_dir == 1) ? bid : ask;
      bool breached = (P_dir == 1) ? (px <= P_sl) : (px >= P_sl);
      if(breached) { g_trade.PositionClose(tk); continue; }   // stop moi da bi xuyen -> thoat nhu lenh stop
      if(MathAbs(px - P_sl) < minDist) { Print("SL moi qua gan gia (stops level) - thu lai nen sau"); continue; }
      if(!g_trade.PositionModify(tk, P_sl, tp)) Print("Sua SL loi: ", g_trade.ResultRetcodeDescription());
     }
  }

//+------------------------------------------------------------------+
//| Paper fills - mo phong broker emulator TradingView                |
//| Gia di: open -> (dinh/day gan open hon truoc) -> cuc con lai       |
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

void LogLeg(int i, string leg, string why, double fill, double legR, double pnl)
  {
   LogRow("LEG", TS(gT[i]) + "," + leg + "," + why + "," + P2S(fill) + "," + D2S(legR, 4) + "," + D2S(pnl, 2));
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
         P_partR = P_dir * (fill - P_entry) / P_risk;
         P_partWhy = (r == 1) ? "TP1" : "SL";
         if(r == 1) P_tp1Hit = true;
         LogLeg(i, "TP1", P_partWhy, fill, P_partR, 0);
         if(r == 1 && InpNotifyManage)
            Notify(StringFormat("[EMA920] %s %s: TP1 khop %s - SL se doi ve BE sau khi nen dong",
                                (P_dir == 1) ? "LONG" : "SHORT", _Symbol, P2S(fill)),
                   StringFormat("%s TP1 hit %s", _Symbol, P2S(fill)));
        }
     }
   if(P_runOpen)
     {
      int r = PaperLeg(P_dir, P_sl, P_runTP, i, fill);
      if(r != 0)
        {
         P_runOpen = false;
         P_runR = P_dir * (fill - P_entry) / P_risk;
         P_runWhy = (r == 1) ? "TP2" : (P_tp1Hit ? "BE/Trail" : "SL");
         LogLeg(i, "RUN", P_runWhy, fill, P_runR, 0);
        }
     }
  }

void SyncRealLegs(int i)
  {
   if(P_partOpen && !PositionSelectByTicket(P_tkPart))
     {
      int reason = -1; double px = 0, pnl = 0;
      LegHistory(P_idPart, reason, px, pnl);
      P_partOpen = false;
      P_partPnl = pnl;
      P_partWhy = (reason == DEAL_REASON_TP) ? "TP1" : ((reason == DEAL_REASON_SL) ? "SL" : "OTHER");
      if(reason == DEAL_REASON_TP) P_tp1Hit = true;
      P_partR = (P_risk > 0 && px > 0) ? P_dir * (px - P_entry) / P_risk : 0;
      LogLeg(i, "TP1", P_partWhy, px, P_partR, pnl);
      if(reason == DEAL_REASON_TP && InpNotifyManage)
         Notify(StringFormat("[EMA920] %s TP1 khop %s, PnL %.2f", _Symbol, P2S(px), pnl),
                StringFormat("%s TP1 hit %s", _Symbol, P2S(px)));
     }
   if(P_runOpen && !PositionSelectByTicket(P_tkRun))
     {
      int reason = -1; double px = 0, pnl = 0;
      LegHistory(P_idRun, reason, px, pnl);
      P_runOpen = false;
      P_runPnl = pnl;
      P_runWhy = (reason == DEAL_REASON_TP) ? "TP2" : ((reason == DEAL_REASON_SL) ? (P_tp1Hit ? "BE/Trail" : "SL") : "OTHER");
      P_runR = (P_risk > 0 && px > 0) ? P_dir * (px - P_entry) / P_risk : 0;
      LogLeg(i, "RUN", P_runWhy, px, P_runR, pnl);
     }
  }

//+------------------------------------------------------------------+
//| Position lifecycle                                                |
//+------------------------------------------------------------------+
void ResetPosition()
  {
   P_in = false; P_real = false; P_dir = 0; P_sigTime = 0;
   P_partOpen = false; P_runOpen = false; P_tp1Hit = false;
   P_tkPart = 0; P_tkRun = 0; P_idPart = 0; P_idRun = 0;
   P_zone = NA_PRICE;
  }

void FinalizePosition(int i)
  {
   double tot = P_partLots + P_runLots;
   double posR = 0, pnl = 0;
   if(!P_real)
     {
      posR = (tot > 0) ? (P_partLots * P_partR + P_runLots * P_runR) / tot : 0;
      pnl = posR * P_riskCash;
      G_paperEq += pnl;
     }
   else
     {
      pnl = P_partPnl + P_runPnl;
      posR = (P_riskCash > 0) ? pnl / P_riskCash : 0;
     }
   ST_n++;
   ST_sumR += posR;
   ST_net += pnl;
   if(pnl > 0) ST_w++;
   else if(pnl < 0) ST_l++;
   else ST_be++;

   LogRow("POSITION", TS(P_sigTime) + "," + TS(gT[i]) + "," + IntegerToString(P_dir) + "," + (P_real ? "REAL" : "PAPER") + "," +
          P2S(P_entry) + "," + P2S(P_sl0) + "," + P2S(P_sl) + "," + P2S(P_tp1) + "," + P2S(P_runTP) + "," +
          (P_tp1Hit ? "1" : "0") + "," + D2S(posR, 4) + "," + D2S(pnl, 2) + "," + D2S(G_paperEq, 2));

   G_lastEvent = StringFormat("Dong %s %+.2fR (%s/%s)", (P_dir == 1) ? "LONG" : "SHORT", posR, P_partWhy, P_runWhy);
   if(InpNotifyManage)
      Notify(StringFormat("[EMA920] %s %s DONG LENH: %+.2fR | PnL %.2f | TP1:%s RUN:%s",
                          _Symbol, (P_dir == 1) ? "LONG" : "SHORT", posR, pnl, P_partWhy, P_runWhy),
             StringFormat("%s closed %+.2fR", _Symbol, posR));
   ResetPosition();
  }

void ManagePosition(int i)
  {
   int d = P_dir;
   P_ext = (d == 1) ? MathMax(P_ext, gH[i]) : MathMin(P_ext, gL[i]);
   if(InpTP1Pct == 0 && !P_tp1Hit) P_tp1Hit = (d == 1) ? (gH[i] >= P_tp1) : (gL[i] <= P_tp1);
   if(!P_tp1Hit) return;

   double nsl = P_sl;
   double be = P_entry + d * InpBeOffR * P_risk;
   nsl = (d == 1) ? MathMax(nsl, be) : MathMin(nsl, be);
   if(InpTrail == TRAIL_RSTEP)
     {
      int k = (int)MathFloor(d * (P_ext - P_entry) / P_risk);
      if(k >= 2)
        {
         double st = P_entry + d * (k - 1) * P_risk;
         nsl = (d == 1) ? MathMax(nsl, st) : MathMin(nsl, st);
        }
     }
   else if(InpTrail == TRAIL_SWING)
     {
      double sw = (d == 1) ? LowestLow(i, InpTrailSwN) - InpSlBufATR * gATR[i]
                           : HighestHigh(i, InpTrailSwN) + InpSlBufATR * gATR[i];
      nsl = (d == 1) ? MathMax(nsl, sw) : MathMin(nsl, sw);
     }
   else if(InpTrail == TRAIL_ATR)
     {
      double at = P_ext - d * InpTrailATRm * gATR[i];
      nsl = (d == 1) ? MathMax(nsl, at) : MathMin(nsl, at);
     }
   double rounded = StopRound(nsl, d);
   double newSL = (d == 1) ? MathMax(P_sl, rounded) : MathMin(P_sl, rounded);
   if(MathAbs(newSL - P_sl) > TickSz() * 0.5)
     {
      double old = P_sl;
      P_sl = newSL;
      LogRow("SLMOVE", TS(gT[i]) + "," + P2S(old) + "," + P2S(newSL) + "," + P2S(P_ext));
      if(P_real) ApplyRealStop();
      G_lastEvent = "SL " + P2S(old) + " -> " + P2S(newSL);
      if(InpNotifyManage)
         Notify(StringFormat("[EMA920] %s %s doi SL: %s -> %s", _Symbol, (d == 1) ? "LONG" : "SHORT", P2S(old), P2S(newSL)),
                StringFormat("%s SL %s->%s", _Symbol, P2S(old), P2S(newSL)));
     }
  }

void Enter(int i, int d, double rawSL)
  {
   double planned = RoundTick(gC[i] + d * SlipPx());
   double sl = StopRound(rawSL, d);
   double dist = d * (planned - sl);
   if(dist <= 0) return;

   bool wantReal = (InpMode == BOT_AUTO_TRADE) && TradingAllowed();
   double budget = RiskBudget(wantReal);
   double lots = CalcLots(d, planned, dist, budget);
   double step = VolStep();
   double vmin = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   if(lots <= 0 || lots < MathMax(step, vmin) - 1e-9)
     {
      LogRow("SIZE_REJECT", TS(gT[i]) + "," + IntegerToString(d) + "," + D2S(lots, 2) + "," + P2S(dist) + "," + D2S(budget, 2));
      G_lastEvent = "Tin hieu bi bo: khoi luong < lot toi thieu";
      return;
     }
   int units = (int)MathRound(lots / step);
   int partU = (int)MathFloor(units * InpTP1Pct / 100.0);
   if(InpTP1Pct > 0 && InpTP1Pct < 100 && partU == 0) partU = units;   // Pine pNoSplit
   double partLots = NormalizeDouble(partU * step, 8);
   double runLots  = NormalizeDouble((units - partU) * step, 8);
   if(runLots > 0 && runLots < vmin - 1e-9)  { partLots += runLots; runLots = 0; }
   if(partLots > 0 && partLots < vmin - 1e-9) { runLots += partLots; partLots = 0; }

   double zone = (d == 1) ? Above(i, planned + (InpTP1R + 0.25) * dist)
                          : Below(i, planned - (InpTP1R + 0.25) * dist);

   // Pine: upUsed/dnUsed := true khi dat lenh
   if(d == 1) g_upUsed = true; else g_dnUsed = true;

   ResetPosition();
   P_in = true; P_real = wantReal; P_dir = d; P_sigTime = gT[i];
   P_sl0 = sl; P_sl = sl; P_zone = zone;
   P_partLots = partLots; P_runLots = runLots;
   P_partR = 0; P_runR = 0; P_partPnl = 0; P_runPnl = 0; P_partWhy = "-"; P_runWhy = "-";

   double entry = planned;
   if(P_real)
     {
      double px1 = 0, px2 = 0;
      bool o1 = (partLots > 0) ? OpenLeg(d, partLots, sl, "EMA920 TP1", P_tkPart, P_idPart, px1) : false;
      bool o2 = (runLots > 0)  ? OpenLeg(d, runLots,  sl, "EMA920 RUN", P_tkRun,  P_idRun,  px2) : false;
      if(!o1) P_partLots = 0;
      if(!o2) P_runLots = 0;
      if(!o1 && !o2)
        {
         Notify("[EMA920] LOI: khong vao duoc lenh " + _Symbol + " - xem tab Experts", _Symbol + " order FAILED");
         ResetPosition();
         return;
        }
      entry = (P_partLots * px1 + P_runLots * px2) / (P_partLots + P_runLots);
     }
   P_entry = entry;
   P_risk = d * (entry - sl);
   if(P_risk <= 0)
     {
      if(P_real) CloseAllLegs();
      Notify("[EMA920] Gia khop da vuot SL - huy lenh " + _Symbol, _Symbol + " fill beyond SL, closed");
      ResetPosition();
      return;
     }
   P_tp1 = TargetRound(entry + d * InpTP1R * P_risk, d);
   P_runTP = (P_runLots > 0) ? Runner(entry, P_risk, zone, d) : 0.0;
   P_ext = entry;
   P_partOpen = (P_partLots > 0);
   P_runOpen = (P_runLots > 0);
   double lpl = LossPerLot(d, entry, sl);
   P_riskCash = (lpl > 0) ? lpl * (P_partLots + P_runLots) : budget;

   if(P_real)
     {
      if(P_partOpen && !g_trade.PositionModify(P_tkPart, sl, P_tp1)) Print("Dat TP1 loi: ", g_trade.ResultRetcodeDescription());
      if(P_runOpen  && !g_trade.PositionModify(P_tkRun,  sl, P_runTP)) Print("Dat TP2 loi: ", g_trade.ResultRetcodeDescription());
     }

   DrawSignal(i, d);
   string side = (d == 1) ? "BUY" : "SELL";
   string vn = TS(ServerToVN(gT[i] + PeriodSeconds()));
   string tp2 = (P_runTP > 0) ? P2S(P_runTP) : "trail";
   G_lastSignal = side + " " + vn + " VN";
   G_lastEvent = side + " E " + P2S(P_entry) + " SL " + P2S(sl);

   LogRow("SIGNAL", TS(gT[i]) + "," + vn + "," + IntegerToString(d) + "," + (P_real ? "REAL" : "PAPER") + "," +
          P2S(gC[i]) + "," + P2S(P_entry) + "," + P2S(sl) + "," + P2S(P_tp1) + "," + P2S(P_runTP) + "," +
          P2S(P_risk) + "," + D2S(P_partLots + P_runLots, 2) + "," + D2S(P_partLots, 2) + "," + D2S(P_runLots, 2) + "," +
          D2S(P_riskCash, 2) + "," + P2S(zone) + "," + P2S(gATR[i]));

   string msgLong = StringFormat("[EMA920 v3.1] %s %s M%d | Nen dong %s (VN) | Entry %s | SL %s | TP1 %s | TP2 %s | R=%s | Lot %s (TP1 %s / RUN %s) | Risk $%.2f | %s",
                                 side, _Symbol, PeriodSeconds() / 60, vn, P2S(P_entry), P2S(sl), P2S(P_tp1), tp2,
                                 P2S(P_risk), D2S(P_partLots + P_runLots, 2), D2S(P_partLots, 2), D2S(P_runLots, 2),
                                 P_riskCash, P_real ? "AUTO TRADE" : "SIGNAL - vao lenh tay");
   string msgShort = StringFormat("%s %s %s | E %s SL %s TP1 %s TP2 %s | Lot %s",
                                  side, _Symbol, vn, P2S(P_entry), P2S(sl), P2S(P_tp1), tp2, D2S(P_partLots + P_runLots, 2));
   Notify(msgLong, msgShort);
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
   return ((i - k) <= InpSigWindow && gEF[i] > gES[i]);
  }
bool DnWin(int i)
  {
   if(g_dnUsed || g_dnTime == 0) return false;
   int k = IndexOfTime(g_dnTime);
   if(k < 0) return false;
   return ((i - k) <= InpSigWindow && gEF[i] < gES[i]);
  }

//+------------------------------------------------------------------+
//| One closed bar - same order as Pine                               |
//+------------------------------------------------------------------+
void ProcessBar(int i, bool allowEntry)
  {
   UpdateCrossAt(i);

   // 1) ghi nhan leg da dong -> 2) dong vi the -> 3) quan ly SL
   if(P_in && gT[i] > P_sigTime)
     {
      if(P_real) SyncRealLegs(i);
      else PaperEvalBar(i);
      if(!P_partOpen && !P_runOpen) FinalizePosition(i);
      else ManagePosition(i);
     }

   if(i < MinIdx()) return;

   // 4) tin hieu
   double atr = gATR[i];
   double cl = gC[i];
   double swLow  = SwingLowRaw(i) - InpSlBufATR * atr;
   double swHigh = SwingHighRaw(i) + InpSlBufATR * atr;
   double riskL = MathMax(cl - swLow, InpMinSLATR * atr);
   double riskS = MathMax(swHigh - cl, InpMinSLATR * atr);
   double slL = cl - riskL, slS = cl + riskS;
   bool slOKL = (riskL > 0 && riskL <= InpMaxSLATR * atr);
   bool slOKS = (riskS > 0 && riskS <= InpMaxSLATR * atr);

   double chop = Chop(i);
   bool chopOK = !InpUseChop || chop <= InpChopMax;
   bool sessOK = !InpUseSess || InSession(gT[i]);
   double diff = gEF[i] - gES[i], diff1 = gEF[i - 1] - gES[i - 1];
   bool sepL = !InpUseSep || (diff >= InpSepMin * atr && diff > diff1);
   bool sepS = !InpUseSep || (-diff >= InpSepMin * atr && diff < diff1);
   bool whipL = !InpUseWhip || g_upPrevX <= InpMaxPrevX;
   bool whipS = !InpUseWhip || g_dnPrevX <= InpMaxPrevX;
   bool trendL = !InpUseTrend || cl > gET[i];
   bool trendS = !InpUseTrend || cl < gET[i];
   bool candleL = !InpNeedBeyond || (cl > gEF[i] && cl > gES[i] && cl > gO[i]);
   bool candleS = !InpNeedBeyond || (cl < gEF[i] && cl < gES[i] && cl < gO[i]);
   bool roomOKL = true, roomOKS = true;
   if(InpUseRoom)
     {
      double res = Above(i, cl), sup = Below(i, cl);
      roomOKL = (res == NA_PRICE) || (res - cl) >= InpMinRoomR * riskL;
      roomOKS = (sup == NA_PRICE) || (cl - sup) >= InpMinRoomR * riskS;
     }

   bool baseL = InpAllowLong && UpWin(i) && candleL;
   bool baseS = InpAllowShort && DnWin(i) && candleS;
   bool longSig  = baseL && chopOK && sessOK && sepL && whipL && trendL && slOKL && roomOKL;
   bool shortSig = baseS && chopOK && sessOK && sepS && whipS && trendS && slOKS && roomOKS;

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
      LogRow("CANDIDATE", TS(gT[i]) + "," + TS(ServerToVN(gT[i])) + "," + IntegerToString(cd) + "," +
             (pass ? "PASS" : "REJECT") + "," + (rs == "" ? "NONE" : rs) + "," + P2S(cl) + "," + P2S(atr) + "," +
             D2S(chop, 2) + "," + D2S(atr > 0 ? MathAbs(diff) / atr : 0.0, 4) + "," +
             D2S(atr > 0 ? ((cd == 1) ? riskL : riskS) / atr : 0.0, 4) + "," +
             IntegerToString((cd == 1) ? g_upPrevX : g_dnPrevX));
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
   if(first) start = MathMax(1, c - (InpSigWindow + 2));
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
      pos = StringFormat("%s %s | E %s SL %s TP1 %s TP2 %s%s", P_real ? "REAL" : "PAPER", (P_dir == 1) ? "LONG" : "SHORT",
                         P2S(P_entry), P2S(P_sl), P2S(P_tp1), (P_runTP > 0) ? P2S(P_runTP) : "trail", P_tp1Hit ? " | TP1 DONE" : "");
   double wr = (ST_n > 0) ? 100.0 * ST_w / ST_n : 0;
   Comment("EMA920 v3.1 | ", EnumToString(InpMode), "\n",
           "Tin hieu cuoi: ", G_lastSignal, "\n",
           "Vi the: ", pos, "\n",
           "Su kien: ", G_lastEvent, "\n",
           StringFormat("Thong ke: %d lenh | Win %d (%.1f%%) | Tong %.2fR | Net %.2f", ST_n, ST_w, wr, ST_sumR, ST_net));
  }

//+------------------------------------------------------------------+
//| Events                                                            |
//+------------------------------------------------------------------+
int OnInit()
  {
   g_sessStartMin = ParseHHMM(InpSessStart);
   g_sessEndMin = ParseHHMM(InpSessEnd);
   if(g_sessStartMin < 0 || g_sessEndMin < 0) { Print("Sai dinh dang phien HH:MM"); return INIT_PARAMETERS_INCORRECT; }
   if(InpFastLen < 1 || InpSlowLen < 2 || InpTP1Pct < 0 || InpTP1Pct > 100 || InpAtrLen < 1 || InpChopLen < 2)
      return INIT_PARAMETERS_INCORRECT;
   if(InpCalcBars < MinIdx() + 300)
     {
      Print("InpCalcBars qua nho, can >= ", MinIdx() + 300);
      return INIT_PARAMETERS_INCORRECT;
     }
   if(InpMode == BOT_AUTO_TRADE &&
      AccountInfoInteger(ACCOUNT_MARGIN_MODE) != ACCOUNT_MARGIN_MODE_RETAIL_HEDGING)
     {
      Alert("EMA920: che do AUTO TRADE can tai khoan HEDGING (2 position TP1 + RUN).");
      return INIT_FAILED;
     }
   if(_Period != PERIOD_M5) Print("Canh bao: chien luoc duoc kiem chung tren M5, chart hien tai la ", EnumToString(_Period));

   g_trade.SetExpertMagicNumber(InpMagic);
   g_trade.SetDeviationInPoints((ulong)InpMaxDevPts);
   g_trade.SetTypeFillingBySymbol(_Symbol);

   G_paperEq = InpFixedCapital;
   if(InpLogCSV && IsTester()) FileDelete(InpLogFile, FILE_COMMON);
   LogHeaders();

   if(!IsTester())
     {
      int orphan = 0;
      for(int k = PositionsTotal() - 1; k >= 0; k--)
        {
         ulong tk = PositionGetTicket(k);
         if(tk > 0 && PositionGetString(POSITION_SYMBOL) == _Symbol && (ulong)PositionGetInteger(POSITION_MAGIC) == InpMagic) orphan++;
        }
      if(orphan > 0)
         Notify(StringFormat("[EMA920] Khoi dong lai voi %d position cu - EA KHONG quan ly cac lenh nay, hay xu ly tay.", orphan),
                _Symbol + " EA restarted with old positions");
      Notify("[EMA920 v3.1] Bot da chay tren " + _Symbol + " " + EnumToString(_Period) + " - che do " + EnumToString(InpMode),
             "EMA920 bot started " + _Symbol);
     }
   return INIT_SUCCEEDED;
  }

void OnDeinit(const int reason)
  {
   double wr = (ST_n > 0) ? 100.0 * ST_w / ST_n : 0;
   PrintFormat("EMA920 SUMMARY: positions=%d win=%d loss=%d be=%d winrate=%.1f%% sumR=%.2f net=%.2f paperEq=%.2f",
               ST_n, ST_w, ST_l, ST_be, wr, ST_sumR, ST_net, G_paperEq);
   LogRow("SUMMARY", StringFormat("%d,%d,%d,%d,%.2f,%.4f,%.2f,%.2f", ST_n, ST_w, ST_l, ST_be, wr, ST_sumR, ST_net, G_paperEq));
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
