# Báo cáo bàn giao — GD0-MQL5-001 (EA v1.1 Strategy Parity)

- **Task ID:** GD0-MQL5-001
- **Status:** READY FOR REVIEW (phần code và build). **Parity chưa được chứng minh**: 0/14 điểm có số liệu đối chiếu; 6/14 điểm còn UNVERIFIED (xem mục 4).
- **Workspace:** worktree `gd0-mql5-parity` (thư mục worktree của repo, không phải thư mục gốc `main`).
- **Environment:** Windows 11; MetaEditor 5.0.0.6230 và 5.0.0.6320 (hai bản đã cài). Chỉ compile, không đăng nhập, không chạy terminal, không chạy Strategy Tester.
- **Git remote:** `origin` = `https://github.com/quan0604/ai_trading_copilot.git` (PUBLIC, theo GD0-DEC-001).
- **Branch:** `feature/gd0-mql5-parity`, base `4765926ff2b42bf54473a3d1406a2b969ca8b582` (baseline GD0-INIT-003). SHA commit và PR được ghi trong báo cáo chat, không ghi trong file này (một commit không chứa được SHA của chính nó).
- **Broker MT5:** PENDING (GD0-DEC-001). Không chọn broker.

## 1. Kết quả tổng hợp

| Hạng mục | Kết quả | Bằng chứng |
|---|---|---|
| EA v1.1 viết xong | PASS | `src/mql5/EMA920_Pro_v31_Bot_v1.1.mq5`, 1255 dòng, 52 563 byte, ASCII thuần |
| Compile 4 tổ hợp (2 bản MetaEditor × v1.1 và baseline v1.0) | PASS: 0 lỗi, 0 cảnh báo | Mục 2 |
| Không có khả năng lệnh thật trong GD0 | PASS | Không có `Trade.mqh` trong log compile v1.1; mọi mã lệnh thật nằm trong `#ifdef GD0_ALLOW_REAL_TRADING` (không định nghĩa) |
| Không có Push/Email/Telegram/WebRequest | PASS | Không còn mã gọi các API này; `Note()` chỉ `Print` |
| Baseline không đổi | PASS | SHA-256 khớp `baseline/SHA256SUMS.txt` (3/3) sau khi compile |
| Preset khớp JSON (mọi trường) | PASS theo đối chiếu thủ công | Mục 5. Chưa có script tự động kiểm tra. |
| CONFIG_ID đầy đủ | PASS (cấu trúc) | Mọi dòng của mọi file bắt đầu bằng `config_id,run_id` (`LogRow`) |
| Timestamp UTC chính xác | UNVERIFIED | Quy tắc DST giả định server GMT+2/+3 (NY-close). Chưa biết đúng với broker. Giờ mơ hồ khi kết thúc DST chưa xử lý. |
| Entry Extension khớp Pine | MATCH theo đọc code | Mục 4, điểm 13 |
| 14/14 điểm checklist | ĐÃ ĐÁNH GIÁ 14/14; MATCH 8, MISMATCH 0, UNVERIFIED 6 | Mục 4 |
| Parity với TradingView | **CHƯA CHỨNG MINH** | Cần dữ liệu thử nghiệm PO (mục 7) |

## 2. Môi trường compile và log (đã làm sạch đường dẫn)

Thực hiện trên **bản sao** trong thư mục tạm (không ghi `.ex5` vào worktree hay baseline). Lệnh: `MetaEditor64.exe /compile:"<file>" /log:"<file log>"`. Đăng nhập: không. Giao dịch: không.

| Bản MetaEditor | File | Kết quả log | Include `Trade.mqh` |
|---|---|---|---|
| 5.0.0.6230 (`MetaTrader 5`) | EA v1.1 | `Result: 0 errors, 0 warnings` | Không (đúng, mã thật đã tắt) |
| 5.0.0.6230 | baseline v1.0 | `Result: 0 errors, 0 warnings` | `<terminal-hash-6230>\MQL5\Include\Trade\Trade.mqh` |
| 5.0.0.6320 (`Eightcap Global MT5 Terminal`) | EA v1.1 | `Result: 0 errors, 0 warnings` | Không |
| 5.0.0.6320 | baseline v1.0 | `Result: 0 errors, 0 warnings` | `<terminal-hash-6320>\MQL5\Include\Trade\Trade.mqh` |

Ghi chú về compile:
- Thư viện chuẩn được MetaEditor đọc từ thư mục dữ liệu của terminal (`%APPDATA%\MetaQuotes\Terminal\<hash>\MQL5\Include`), không phải từ thư mục cài đặt. Thư mục cài đặt không có `MQL5\Include`. Đây là lý do `Trade.mqh` không tìm thấy ở vị trí cài đặt trong bước khảo sát.
- **Mã thoát của MetaEditor không đáng tin**: các lần compile thành công vẫn trả mã 1. Nên đọc dòng `Result:` trong log.
- Một build sạch không chứng minh tương thích broker (theo yêu cầu task).
- Các thư mục terminal khác trong `%APPDATA%\MetaQuotes\Terminal\` (có `origin.txt` trỏ tới thư mục dự án khác) không được đụng tới.

## 3. Changelog GD0-MQL5-001

Chỉ ghi trong file này. `CHANGELOG.md` dùng chung **không** được sửa (theo task).

### Thêm
- `src/mql5/EMA920_Pro_v31_Bot_v1.1.mq5` — EA v1.1 (SHA-256 `99405ecf75ba4f939f322725e17bbb3f3867b44809e6a692f234ee1812776851`, 1255 dòng; trước đó chưa có).
- `docs/contracts/mt5_audit_v11.md` — hợp đồng schema nhật ký.
- `docs/reviews/GD0-MQL5-001_handover.md` — file này.

### Đổi so với v1.0 (`baseline/mql5/04_EMA920_Pro_v31_Bot_v1.0.mq5`, không sửa)
1. **Preset:** input `Preset` (Custom / A / B). A và B là struct `SCfg` cố định trong code. Custom đọc từ input. Mặc định Custom = giá trị của Preset A.
2. **Entry Extension:** `abs(close − EMA fast)/ATR ≤ InpExtMax`, bật bởi `InpUseExt`. Nến ATR không hợp lệ bị loại khi bật (khớp Pine `na <= x` là false). Lý do `EXTENSION` được ghi vào CANDIDATE. Áp dụng cho cả long và short.
3. **Múi giờ DST:** `IsUSDST` được tính trên `server − 3h` thay vì `server`. v1.0 tính trên giờ server nên sai trong khoảng ±3 giờ quanh các mốc chuyển DST.
4. **Cap 80 sự kiện pivot** (`PIV_EVENT_CAP`): thêm vào `ScanLevel`, theo thứ tự Pine (high trước low trên cùng bar xác nhận, quét từ mới đến cũ). v1.0 không có cap. Với pivLen 10 và zoneAge 150, cap có thể không bao giờ kích hoạt (chưa đo).
5. **Warmup:** `InpCalcBars >= 1500` bắt buộc trong `ValidateConfig` (v1.0 chỉ kiểm tra `>= MinIdx+300`).
6. **Guard GD0:**
   - Chỉ PAPER (`BOT_AUTO_TRADE` bị từ chối khi khởi động).
   - Chỉ Strategy Tester (`GD0_REQUIRE_TESTER`).
   - Chỉ M5 (`GD0_REQUIRE_M5`).
   - Các tính năng chưa hỗ trợ (ExitOnOpp, ADX, HTF, các cờ nghiên cứu P1, FeeReserve ≠ 0, ExtraStopPx ≠ 0) phải tắt, nếu bật thì từ chối khởi động.
7. **Mã lệnh thật** (OpenLeg, CloseAllLegs, SyncRealLegs, CTrade, `#include <Trade\Trade.mqh>`) được bọc `#ifdef GD0_ALLOW_REAL_TRADING`. Macro này không định nghĩa, nên không được biên dịch. Code v1.0 đã đóng băng không bị xóa.
8. **Thông báo ngoài:** bỏ hoàn toàn Push, Email, Telegram, token Telegram và chat ID (không còn input, không còn code WebRequest). Chỉ còn `Print`.
9. **Nhật ký kiểm toán:** thay một file CSV bằng 9 file theo KIND, tên có `CONFIG_ID` và `RUN_ID` (xem `docs/contracts/mt5_audit_v11.md`). Mỗi dòng có `config_id,run_id`. Khóa liên kết `signal_close_utc_ms`. Thêm spread (points), ATR/EMA/OHLC cho mọi nến xử lý, lý do CANDIDATE, `TP*_expected` và `TP*_fill`. SUMMARY có median/min/max spread.
10. **Input bị bỏ:** `InpMagic`, `InpMaxDevPts` (chỉ dùng cho lệnh thật), `InpPush`, `InpEmail`, `InpTelegram`, `InpTgToken`, `InpTgChatId`, `InpNotifyManage`, `InpAlertPopup`, `InpLogFile`, `SRV_TZ_AUTO` (chỉ có ở live, bỏ trong GD0). Thêm: `InpPreset`, `InpQtyStepIn`, `InpExitOnOpp`, `InpUseADX`, `InpUseHTF`, `InpExtraStopPx`, `InpFeePerLot` (giữ), `InpUseExt`, `InpExtMax`, `InpResearchOn`.
11. **Ghi `Print` tên file log** khi mở để PO tìm được file (`GD0 log file: ...`).

Không đổi: logic tín hiệu, sizing (`CalcLots`), mô phỏng khớp PAPER (`PaperLeg`, `SegHit`), quản lý SL (`ManagePosition`), tính sóng swing, Choppiness, ATR (RMA), EMA (SMA seed), whipsaw, session (ngoài DST).

## 4. Checklist 14 điểm (mục 6 của `docs/requirements/01_BOI_CANH_DU_AN.md`)

Nhãn: **MATCH** = logic khớp khi đọc code hai bên; **MISMATCH** = lệch đã chứng minh; **UNVERIFIED** = chưa có bằng chứng số hoặc còn phụ thuộc môi trường. **Chưa có điểm nào được xác nhận bằng số liệu.**

| # | Hạng mục | Pine (tham chiếu) | EA v1.1 (tham chiếu) | Nhãn | Thay đổi | Bằng chứng / cách kiểm |
|---|---|---|---|---|---|---|
| 1 | ATR | L141 `ta.atr(atrLen)` (RMA của TR) | `CalcATR` (RMA, seed SMA) | MATCH | Không | Đọc code. Kiểm số: so cột `atr` của BAR với Pine (chưa làm). |
| 2 | EMA seed, warmup | L138–140 `ta.ema` (seed SMA) | `CalcEMA` (seed SMA); `ValidateConfig` ép `InpCalcBars >= 1500` | MATCH | Có ép warmup | Đọc code. Ước lượng: với EMA200, hệ số `(1−2/201)^1500 ≈ e^−15`, sai số seed gần như bằng 0. Kiểm số: chưa làm. |
| 3 | Choppiness | L144–146: `chopRange = highest(high)−lowest(low)`, `chopSum = sum(ta.tr(true))`, `100*log10(sum/range)/log10(len)`, range=0 → 100 | `Chop(i)` giống hệt | MATCH | Không | Đọc code. Kiểm số: cột `chop` của BAR. |
| 4 | Phiên và múi giờ | L279 `time(tf, sessStr, sessTZ)` trên giờ mở nến; `0600-0000` = đến nửa đêm | `InSession` trên `ServerToUTC(open) + sessUTC*3600`; `ServerGMTOffsetSec` dùng `IsUSDST(server−3h)` | UNVERIFIED | DST: tính trên `server−3h` | Phần logic phiên khớp. Còn UNVERIFIED vì: (a) quy tắc NY-close cho server broker chưa được xác nhận, (b) giờ mơ hồ cuối DST (một giờ server xuất hiện hai lần) được tính nhầm là DST, (c) broker chưa chọn (PENDING). |
| 5 | Whipsaw | L163–164: `xInWin = sum(anyCross, whipLen)`, `prevX = xInWin − (anyCross?1:0)`, chụp tại nến cắt (L174, L178) | `PrevX(i)`, `UpdateCrossAt` | MATCH | Không | Đọc code. |
| 6 | Cửa sổ xác nhận | L181–182 `bar_index − upBar <= sigWindow`; `upUsed := true` khi đặt lệnh (L814) | `UpWin`, `DnWin`, `Enter` đặt `g_upUsed` | MATCH | Không | Đọc code. |
| 7 | Swing SL | L232–273: so sánh không chặt, lấy pivot đầu tiên, min low từ nến hiện tại | `SwingLowRaw`, `SwingHighRaw` (không chặt) | MATCH | Không | Đọc code. |
| 8 | Pivot S/R | L185–213: `ta.pivothigh/low(10,10)`, cap 80 sự kiện, tuổi tính từ tâm pivot, high đẩy trước low | `IsPivHigh/Low` (không chặt); `ScanLevel` có cap 80 (mới) | UNVERIFIED | Thêm cap 80 | Cap: khớp theo đọc code. **Hành vi khi giá bằng nhau chưa kiểm chứng** (cả hai bên cùng coi bằng nhau là pivot; chưa biết `ta.pivothigh` của TradingView xử lý ra sao). |
| 9 | PDH/PDL | L149 `request.security("D", high[1])` | `PrevDayHL` qua `iBarShift(PERIOD_D1)` (ngày D1 của broker) | UNVERIFIED | Không | Nguy cơ lệch: ranh giới ngày D1 của broker (theo giờ server) có thể khác ranh giới của feed TradingView. Cần dữ liệu để kiểm. |
| 10 | Khớp lệnh | `slippage=5`, `process_orders_on_close=true` (L26–28) | Giá vào dự kiến `close + 5 tick`; `PaperLeg` cho stop có trượt `±slip` khi gap | UNVERIFIED | Không | Giá vào khớp thiết kế. Chưa kiểm: mô hình trượt của stop trong TradingView; nguồn giá (TradingView vs broker). |
| 11 | Hai leg | Hai bracket OCA (L845, L849) | Hai leg PAPER độc lập; thứ tự trong nến theo heuristic (`highFirst = (h−o) < (o−l)`) | UNVERIFIED | Không | Có thể lệch khi TP và SL cùng nằm trong một nến. TradingView đặt `use_bar_magnifier=false` (JSON). Chưa kiểm. |
| 12 | Dời SL | L589–610: chỉ sau khi TP1 khớp, BE/R-Step/Swing/ATR | `ManagePosition` giống logic | MATCH | Không | Đọc code. Ghi chú: thời điểm TP1 khớp và thời điểm dời SL trong cùng nến chưa kiểm với TradingView. |
| 13 | Entry Extension | L339–340 `rExt = abs(close−emaF)/atr`, `rExtOK = not rUseExt or rExt <= rExtMax`; L624–625 áp vào `rGateL/S` | `extAtr`, `extOK` trong `ProcessBar`, đưa vào `longSig/shortSig`, lý do `EXTENSION` | MATCH | **Thêm mới** | Đọc code. ATR không hợp lệ → loại khi bật (khớp Pine). Chưa có số. |
| 14 | Feed | TradingView (OANDA hoặc feed khác) | Broker của PO (PENDING) | UNVERIFIED | Không | Không thể giải quyết trong EA. Là chặn cho bất kỳ tuyên bố parity nào. |

**Tổng: MATCH 8 (điểm 1, 2, 3, 5, 6, 7, 12, 13), MISMATCH 0, UNVERIFIED 6 (điểm 4, 8, 9, 10, 11, 14).**

## 5. Ánh xạ preset (`configs/02_CONFIG_PRESETS.json`, đóng băng)

Cột "Trạng thái" nói về việc EA xử lý trường đó: **Có** = thực thi; **No-op** = giá trị làm trường không có tác dụng và EA chấp nhận; **Từ chối** = nếu bật thì EA từ chối khởi động; **Không dùng** = metadata không ảnh hưởng logic.

| Trường JSON | A | B | Trường EA (`SCfg`) | Trạng thái |
|---|---|---|---|---|
| `symbol` | XAUUSD | XAUUSD | (META `symbol`) | Không được EA ép; PO phải chọn đúng XAUUSD |
| `timeframe` | M5 | M5 | `GD0_REQUIRE_M5` | Có (từ chối khác M5) |
| `initial_capital_usd` | 2500 | 2500 | `fixedCapital` | Có |
| `pyramiding` | 0 | 0 | (thiết kế: một vị thế) | Có (không có code pyramid) |
| `process_orders_on_close` | true | true | xử lý theo nến đóng | Có |
| `slippage_ticks` | 5 | 5 | `slipTicks` | Có |
| `commission` | 0 | 0 | (không có mô hình hoa hồng) | No-op (0) |
| `calc_on_every_tick` | true | true | EA chỉ xử lý nến đã đóng | Khác: UNVERIFIED (TradingView có tính trong nến, lệnh vẫn khớp tại đóng nến) |
| `use_bar_magnifier` | false | false | (mô phỏng heuristic trong `PaperLeg`) | Khác: UNVERIFIED |
| `config_id` | V31-A-20261127 | V31-B-20261130 | `configId` | Có |
| `signal.fastLen` | 9 | 9 | `fastLen` | Có |
| `signal.slowLen` | 20 | 20 | `slowLen` | Có |
| `signal.sigWindow` | 3 | 3 | `sigWindow` | Có |
| `signal.needBeyond` | false | false | `needBeyond` | Có |
| `signal.allowLong` | true | true | `allowLong` | Có |
| `signal.allowShort` | true | true | `allowShort` | Có |
| `signal.exitOnOpp` | false | false | `exitOnOpp` | **Từ chối nếu true** (chưa hỗ trợ), false = No-op |
| `risk.riskPct` | 0.75 | **0.8** | `riskPct` | Có |
| `risk.compound` | true | true | `compound` | Có |
| `risk.qtyStepIn` | 0 | 0 | `qtyStepIn` | Có. 0 = bước volume của symbol. Pine dùng `syminfo.mincontract` khi 0: chưa so sánh. |
| `risk.modelSlipTicks` | 5 | 5 | `slipTicks` | Có (cùng trường với `slippage_ticks`) |
| `risk.feeReserve` | 0 | 0 | `feePerLot` | **Từ chối nếu ≠ 0**; 0 = No-op |
| `risk.extraStopPx` | 0 | 0 | `extraStopPx` | **Từ chối nếu ≠ 0**; 0 = No-op |
| `stop_loss.swingStr` | 2 | 2 | `swingStr` | Có |
| `stop_loss.slLookback` | 15 | **20** | `slLookback` | Có |
| `stop_loss.slBufATR` | 0.10 | 0.10 | `slBufATR` | Có |
| `stop_loss.minSLATR` | 0.5 | 0.5 | `minSLATR` | Có |
| `stop_loss.maxSLATR` | 2.5 | 2.5 | `maxSLATR` | Có |
| `stop_loss.atrLen` | 14 | 14 | `atrLen` | Có |
| `filters.useADX` | false | false | `useADX` | **Từ chối nếu true** (chưa hỗ trợ) |
| `filters.adxMin`, `adxLen` | 20, 14 | 20, 14 | (không có) | Không dùng (vì ADX tắt) |
| `filters.useChop` | true | true | `useChop` | Có |
| `filters.chopMax` | 55 | 55 | `chopMax` | Có |
| `filters.chopLen` | 14 | 14 | `chopLen` | Có |
| `filters.useWhip` | true | true | `useWhip` | Có |
| `filters.maxPrevX` | 1 | 1 | `maxPrevX` | Có |
| `filters.whipLen` | 20 | 20 | `whipLen` | Có |
| `filters.useSep` | true | true | `useSep` | Có |
| `filters.sepMin` | 0.05 | 0.05 | `sepMin` | Có |
| `filters.useTrend` | true | **false** | `useTrend` | Có |
| `filters.trendLen` | 200 | 200 | `trendLen` | Có |
| `filters.useHTF` | false | false | `useHTF` | **Từ chối nếu true** |
| `filters.htfTF`, `htfLen` | 240, 50 | 240, 50 | (không có) | Không dùng (HTF tắt) |
| `filters.useSess` | true | true | `useSess` | Có |
| `filters.sessStr` | 0600-2330 | **0600-0000** | `sessStart`/`sessEnd` = 06:00/23:30 (A), 06:00/00:00 (B) | Có. `00:00` coi là cuối ngày. |
| `filters.sessTZ` | Asia/Ho_Chi_Minh | Asia/Ho_Chi_Minh | `sessUTC = 7` | Có (Việt Nam không có DST; coi là UTC+7 cố định) |
| `sr.useRoom` | false | false | `useRoom` | Có |
| `sr.minRoomR` | 0.8 | 0.8 | `minRoomR` | Có |
| `sr.pivLen` | 10 | 10 | `pivLen` | Có |
| `sr.zoneAge` | 150 | 150 | `zoneAge` | Có |
| `sr.usePDHL` | true | true | `usePDHL` | Có (xem điểm 9) |
| `management.tp1R` | 1.0 | 1.0 | `tp1R` | Có |
| `management.tp1Pct` | 50 | 50 | `tp1Pct` | Có |
| `management.beOffR` | 0.05 | 0.05 | `beOffR` | Có |
| `management.trailMode` | R-Step | R-Step | `TRAIL_RSTEP` | Có |
| `management.trailSwN` | 5 | 5 | `trailSwN` | Có |
| `management.trailATRm` | 2.0 | 2.0 | `trailATRm` | Có |
| `management.runMode` | "Vùng cản kế tiếp" | như A | `RUNNER_NEXT_ZONE` | Có (ánh xạ theo nghĩa "vùng cản kế tiếp") |
| `management.runR` | 3.0 | 3.0 | `runR` | Có |
| `p1_research.rStructure` | OFF | OFF | `researchOn` | **Từ chối nếu bật** (gộp các cờ P1) |
| `p1_research.rSlopeMode` | OFF | OFF | `researchOn` | như trên |
| `p1_research.rUseTrendSlope` | false | false | `researchOn` | như trên |
| `p1_research.rUseExt` | false | **true** | `useExt` | Có |
| `p1_research.rExtMax` | 0.75 | 0.75 | `extMax` | Có |
| `p1_research.rUseMom` | false | false | `researchOn` | như trên |
| `p1_research.rUseDI` | false | false | `researchOn` | như trên |
| `p1_research.rReMode` | OFF | OFF | `researchOn` | như trên |
| Metadata: `captured`, `tradingview_result`, `diff_vs_A`, `_note` | | | (không có) | Không dùng |

Ghi chú:
- `researchOn` gộp sáu cờ P1 chưa hỗ trợ thành một cờ. Mọi cờ đều OFF trong A và B nên không có xung đột.
- Giá trị mặc định của Custom = Preset A. Mặc định Pine (ví dụ `riskPct` 0.5, `needBeyond` true, `sessStr` 1400-2330) **khác** preset. PO phải nạp preset vào TradingView khi đối chiếu.

## 6. Ghi chú đối chiếu và xung đột gửi Leader

Các điểm dưới đây không phải là 14 điểm, nhưng có thể làm lệch kết quả. Chưa sửa logic cho bất kỳ điểm nào.

1. **Sizing:** Pine `f_qty` dùng `syminfo.mincontract` (khi `qtyStepIn = 0`) và `strategy.equity` (khi compound). EA dùng `SYMBOL_VOLUME_STEP` và `G_paperEq` (vốn cộng dồn PnL đã chốt). Đây là nguồn lệch tiềm năng lớn nhất ngoài feed.
2. **Thứ tự sự kiện trong nến:** TradingView khớp leg trong nến theo thứ tự nội bộ; EA dùng heuristic. Khi TP1 khớp và SL dời cùng nến, kết quả có thể khác (điểm 11–12).
3. **Gate `ready`:** Pine `ready = bar_index > max(trendLen, slLookback+swingStr+5)` tính theo chỉ số nến trên chart; EA dùng `MinIdx() = 177` trên 1500 nến. Dự kiến không ảnh hưởng, chưa kiểm.
4. **`calc_on_every_tick`:** TradingView có thể đánh giá tín hiệu trong nến. EA chỉ xử lý nến đã đóng. Kết quả lệnh dự kiến giống nhau vì `process_orders_on_close`, nhưng chưa kiểm.
5. **Pine dùng `request.security` cho PDH/PDL và `time()` cho phiên** — hai nguồn thời gian khác nhau (feed vs server). Xem điểm 4 và 9.
6. **Xung đột cần Leader xác nhận:** (a) `runMode` của JSON ("Vùng cản kế tiếp") được hiểu là `RUNNER_NEXT_ZONE`; (b) `sessTZ` "Asia/Ho_Chi_Minh" được hiểu là UTC+7 cố định; (c) `feeReserve` và `extraStopPx` bằng 0 nên không cần mô hình hóa — nếu Leader muốn mô hình hóa thì cần định nghĩa rõ.
7. **Preset B chưa có kết quả TradingView** (`tradingview_result`: "CHƯA CÓ"). Không có số để so sánh với B.
8. **Tên file trong Strategy Tester:** EA dùng `FILE_COMMON`. Nơi lưu thực tế trong agent của Strategy Tester chưa kiểm chứng. EA in `GD0 log file: <tên>` vào tab Experts/Journal; PO dùng dòng này để tìm file.

## 7. Hướng dẫn PO (chạy trên máy PO)

Không chạy backtest dài hạn (01–10/2026 là Giai đoạn 1). Bước 6 chỉ là **chạy thử ngắn** để kiểm tra EA ghi file; cửa sổ thời gian cần Tech Lead quyết định.

1. Mở thư mục dữ liệu của MT5 (File → Open Data Folder). Sao chép `src/mql5/EMA920_Pro_v31_Bot_v1.1.mq5` vào `MQL5\Experts\`. **Không** commit file `.ex5`.
2. Mở file trong MetaEditor, nhấn F7 (Compile). Kết quả phải là `0 errors`. Gửi lại file log compile (`Toolbox → Errors` hoặc log của MetaEditor) và tên bản MetaEditor (Help → About).
3. Mở Strategy Tester (Ctrl+R). Chọn: Expert = `EMA920_Pro_v31_Bot_v1.1`; Symbol = mã XAUUSD của broker PO; Period = M5; Model = "Every tick based on real ticks" (cần dữ liệu tick); Deposit = 2500 USD. Broker là PENDING, nên bước này có thể chưa làm được.
4. Tab Inputs: đặt `Preset = A` (chạy riêng). Không đổi input khác.
5. Chạy một lần. Mở tab Experts/Journal, tìm dòng `GD0 log file:` để lấy đường dẫn file CSV. Ghi lại đường dẫn tương đối.
6. Chạy thử ngắn (một tuần do Tech Lead chỉ định), xác nhận có đủ 9 file cho preset A (kể cả khi không có lệnh nào: `META`, `BAR`, `SUMMARY` luôn có).
7. Lặp lại bước 4–6 với `Preset = B` trong một lần chạy riêng. Không gộp A và B vào một file.
8. Gửi lại cho Tech Lead: (a) file log compile, (b) danh sách file CSV của mỗi lần chạy (tên file), (c) dòng `EMA920 SUMMARY` từ tab Experts. Không gửi file CSV lên repository công khai; file dữ liệu giao dịch đi vào `reports/` hoặc `data/` (đã loại khỏi Git).
9. Khi có dữ liệu TradingView (ảnh Strategy Tester và danh sách lệnh của Preset A và B), báo lại để đối chiếu theo `CONFIG_ID` và `signal_close_utc_ms`.

## 8. Acceptance criteria

| Tiêu chí | Kết quả |
|---|---|
| Entry Extension khớp Pine | PASS theo đọc code (điểm 13); chưa có số |
| Preset khớp JSON | PASS theo đối chiếu thủ công (mục 5) |
| CONFIG_ID đầy đủ | PASS (cấu trúc) |
| Timestamp UTC chính xác | UNVERIFIED (điểm 4, giờ mơ hồ, broker PENDING) |
| 14/14 kết quả | PASS về số lượng (14/14 đã đánh giá); MATCH 8, UNVERIFIED 6, MISMATCH 0 |
| Không có khả năng lệnh thật | PASS (compile-out; không có `Trade.mqh` trong build) |
| Baseline không đổi | PASS (SHA-256 khớp 3/3) |
| Compile 0 lỗi hoặc ghi chú blocker | PASS (4 tổ hợp, 0 errors, 0 warnings) |
| Commit SHA và Draft PR | Thực hiện ở bước cuối (xem báo cáo chat) |

## 9. Rủi ro, blocker và trạng thái Git

- **Blocker cho parity:** broker PENDING (điểm 14, PDH/PDL, múi giờ). Không chọn broker.
- **Chưa kiểm:** mọi số liệu so với TradingView. Không có trường hợp nào được coi là parity đã chứng minh.
- **Không làm trong task này:** `tools/parity.py` và test của nó (thuộc task đối chiếu); compile file `.ex5` trong worktree (không commit).
- **Git:** file mới `src/mql5/EMA920_Pro_v31_Bot_v1.1.mq5`, `docs/contracts/mt5_audit_v11.md`, `docs/reviews/GD0-MQL5-001_handover.md`. Baseline không đổi. `CHANGELOG.md` không đổi.
- **Đường dẫn trong file này:** dùng `<terminal-hash>` thay cho đường dẫn cá nhân (theo AGENTS mục 5).

## 10. Đề xuất bước tiếp theo

1. Tech Lead nghiệm thu code và checklist (READY FOR REVIEW).
2. PO chạy hướng dẫn mục 7 (compile và chạy thử ngắn).
3. Tech Lead quyết định: (a) sửa `ScanLevel` nếu kiểm chứng được điểm bằng nhau, (b) thống nhất sizing (điểm 1 của mục 6), (c) cách xử lý D1 của broker (điểm 9).
4. Khi có broker (PO quyết định), viết `tools/parity.py` với test theo `docs/contracts/mt5_audit_v11.md`.
