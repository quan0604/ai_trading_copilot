# Báo cáo bàn giao — GD0-MQL5-002 (Parity Corrections R2, EA v1.1)

- **Task ID:** GD0-MQL5-002 (P0), phản hồi REQUEST CHANGES trên PR #2 (review HEAD `c0c2d3c6f162cf2c0d0562cd6c2c3d96f4ee9ebe`).
- **Status:** READY FOR REVIEW. Code M01–M04 đã xử lý và compile 0 lỗi trên hai bản MetaEditor. **Parity vẫn CHƯA được chứng minh**: mọi điểm đối chiếu với TradingView còn UNVERIFIED, cần dữ liệu PO.
- **Workspace:** worktree `gd0-mql5-parity`, branch `feature/gd0-mql5-parity`.
- **Environment:** Windows 11; MetaEditor 5.0.0.6230 và 5.0.0.6320. Chỉ compile. Không đăng nhập, không chạy terminal, không chạy Strategy Tester.
- **Git remote:** `origin` = `https://github.com/quan0604/ai_trading_copilot.git` (PUBLIC, theo GD0-DEC-001).
- **Branch / HEAD:** `feature/gd0-mql5-parity`. Base là `c0c2d3c6f162cf2c0d0562cd6c2c3d96f4ee9ebe`. SHA của commit này được ghi trong báo cáo chat, không ghi trong file này (một commit không chứa được SHA của chính nó).
- **Broker MT5:** PENDING (GD0-DEC-001). Không chọn broker.
- **Ràng buộc giữ nguyên:** PAPER-only, Strategy Tester-only, M5-only. Không bật Auto-fix. Không force push, không merge.

## 1. Kết quả tổng hợp

| Hạng mục | Kết quả | Bằng chứng |
|---|---|---|
| M01 — Đặc tả TradingView tách khỏi MT5, sizing theo Pine `f_qty` | PASS (code). Chờ PO nhập giá trị TradingView thật | Mục 3.1 |
| M02 — Warmup, bằng chứng bar, gap, trạng thái khởi đầu | PASS (code). Chưa có số liệu | Mục 3.2 |
| M03 — Ngữ nghĩa SL/TP: `tp*_fill` chỉ khi leg đóng tại TP | PASS (code) | Mục 3.3 |
| M04 — RUN_ID duy nhất, không ghi đè, META/SUMMARY đầy đủ, run_complete | PASS (code) | Mục 3.4 |
| Compile trên MetaEditor 6230 và 6320 | PASS: 0 errors, 0 warnings, cả hai | Mục 2 |
| Contract `docs/contracts/mt5_audit_v11.md` nhất quán với code | PASS (đọc đối chiếu thủ công) | Mục 5 |
| Schema gửi Data Agent | **CHƯA GỬI được**: không có session Data Agent cho GD0 trong danh sách session. Nội dung nằm ở mục 6 để chuyển tay | Mục 6 |
| 14-point checklist | Cập nhật: MATCH 8, MISMATCH 0, UNVERIFIED 6 (không đổi số lượng, nhưng có ghi chú mới) | Mục 4 |
| Baseline SHA-256 không đổi | PASS: khớp 3/3 `baseline/SHA256SUMS.txt` | Mục 7 |
| Parity với TradingView | **CHƯA CHỨNG MINH** | Mục 8 |

## 2. Compile (đã làm sạch đường dẫn)

Thực hiện trên **bản sao** trong thư mục tạm (không ghi `.ex5` vào worktree hay baseline). Lệnh: `MetaEditor64.exe /compile:"<file>" /log:"<file log>"`. Mã thoát của MetaEditor vẫn là 1 khi thành công. Đọc dòng `Result:`.

| Bản MetaEditor | File | Kết quả log |
|---|---|---|
| 5.0.0.6230 (`MetaTrader 5`) | EA v1.1.1-GD0 | `Result: 0 errors, 0 warnings` |
| 5.0.0.6320 (`Eightcap Global MT5 Terminal`) | EA v1.1.1-GD0 | `Result: 0 errors, 0 warnings` |

- SHA-256 của bản compile (cả hai bản dùng cùng nguồn): `56e0fe7ce7e74f8769c8fbdece6873ea61883cc5a13fd842d06fcd51be03a780`, 65 937 byte, ASCII thuần.
- Không có `Trade.mqh` trong build (mã lệnh thật vẫn compile-out).
- Log compile gốc nằm ngoài repo và chứa đường dẫn cá nhân, nên không commit. Chỉ giữ dòng `Result:` ở đây.

## 3. Xử lý M01–M04

### 3.1 M01 — Đặc tả TradingView và sizing theo Pine

**Đã làm:**
- Thêm nhóm input `2b. TradingView spec`: `InpTVTickSize` (= `syminfo.mintick`), `InpTVQtyStep` (= `syminfo.mincontract`, dùng khi `InpQtyStepIn = 0`), `InpTVPointValue` (= `syminfo.pointvalue`), `InpTVFxRate` (= `request.currency_rate(USD, syminfo.currency)`, 1.0 khi currency là USD).
- **Không có giá trị mặc định hợp lệ.** Cả bốn input = 0 thì `ValidateConfig` từ chối chạy. Giá trị phải lấy từ META của Pine trên chart TradingView của PO.
- Làm tròn giá, làm tròn SL và TP dùng tick TradingView (`TickSz()` = `InpTVTickSize`). Trượt giá = `slipTicks × tick TV`.
- `CalcQtyTV` tái lập đúng `f_qty`: `unitRisk = (dist + slipPx) × pointvalue / fxRate`, `q = floor(budget / unitRisk / qtyStep) × qtyStep`. Với `extraStopPx = 0` và `feeReserve = 0` (đã bắt buộc trong `ValidateConfig`).
- Gate của Pine được tái lập: `q >= qtyStep − epsQ` và `q > 0`, ngược lại không vào lệnh (`SIZE_REJECT`, lý do `QTY_BELOW_STEP`).
- Chia TP1/RUN và nhánh `pNoSplit` tái lập theo Pine (`units`, `partUnits = floor(units × tp1Pct/100)`, fallback khi `partUnits = 0`).
- `riskCashNow` = `(compound ? equity_tv : initial_capital) × riskPct/100`. Vốn paper `G_paperEq` nay tính theo đơn vị TradingView.
- `pRiskCash = q × dist × pointvalue / fxRate`. PnL và vốn paper đều theo đơn vị TradingView.
- Thông số MT5 (`SYMBOL_VOLUME_MIN/MAX/STEP`, `OrderCalcProfit`) **không còn** tham gia sizing. Chỉ ghi `mt5_size_check` vào SIGNAL để chẩn đoán. Kết quả này không bao giờ đổi `qty`.
- META ghi **cả hai bộ thông số**: `tv_*` (đầu vào PO) và `mt5_*` (chẩn đoán).

**Quyết định cần Tech Lead xác nhận:**
- FX: EA không đọc được `request.currency_rate` của TradingView. PO phải nhập `InpTVFxRate` từ META Pine. Với currency khác USD mà PO để 0 thì EA từ chối chạy. Đây là một điểm có thể gây lệch nếu PO nhập sai.

**Chưa tái lập (ghi nhận, không sửa trong task này):**
- Pine tính lại TP và rủi ro **sau khi khớp** theo giá khớp thực tế (`FILL` rebase). EA không có nguồn giá khớp độc lập, nên entry mô phỏng = entry dự kiến và không rebase. Đây là điểm UNVERIFIED và là một blocker cho parity khi giá khớp thực tế khác giá dự kiến.
- Kiểu `float` của Pine so với `double` của MQL5. Không thêm epsilon vào `floor`, để giữ đúng công thức của Pine.

### 3.2 M02 — Warmup và bằng chứng dữ liệu

**Đã làm:**
- `LoadData` **không xử lý** cho đến khi `CopyRates` trả về đủ `calc_bars` nến. Điều kiện cũ `got < MinIdx + 30` đã bỏ.
- Lượt xử lý đầu tiên **replay toàn bộ cửa sổ** với entry bị tắt (`warmup_replay_mode = REPLAY_NO_ENTRY`). Lỗi cũ: cửa sổ bắt đầu từ `c − (sigWindow+2)`, nên trạng thái cắt, PrevX và `g_upUsed/g_dnUsed` chỉ được xây từ vài nến cuối.
- META ghi: số nến yêu cầu và nhận được, nến đầu và nến cuối (server và UTC ms), `indicator_min_idx`, phần sai số seed còn lại của EMA fast/slow/trend tại nến cuối, trạng thái khởi đầu (`FLAT`, vốn TV), và `parity_claim = UNVERIFIED`.
- SUMMARY ghi: `processed_bars`, `skipped_bars` (nến bị bỏ giữa hai lần xử lý), `process_resets` (mất dấu nến xử lý cuối), `data_gap_bars` và `max_data_gap_sec` (khoảng cách thời gian lớn hơn một chu kỳ), `data_missing_events` (cửa sổ thụt dưới `calc_bars` sau warmup).

**Về rolling window:** cửa sổ có độ dài cố định, nên độ trễ của mỗi nến so với đầu cửa sổ là hằng số. Sai số seed của EMA ở nến `i` phụ thuộc vào độ trễ này, không phụ thuộc thời điểm chạy. Với EMA200 và 1500 nến, phần seed còn lại là `(1 − 2/201)^1499 ≈ 3×10⁻⁷`. Đây là **cận**, không phải bằng chứng parity. Sai số thực so với lịch sử đầy đủ của Pine chưa đo được.

**Ghi nhận cho Tech Lead:**
- Điều kiện sẵn sàng của Pine là `bar_index > max(trendLen, slLookback+swingStr+5)`. EA dùng `MinIdx()`, có thêm đệm `+5` và tính theo chỉ số trong cửa sổ. Hai điều kiện không tương đương tuyệt đối. Tôi **không đổi** logic này trong R2 (không đổi logic ngoài M01–M04). Ghi vào backlog.
- Trạng thái khởi đầu của EA (FLAT, vốn ban đầu) **không phải** trạng thái Pine tại thời điểm cửa sổ bắt đầu. Đối chiếu chỉ hợp lệ khi Pine cũng ở trạng thái FLAT với đúng vốn ban đầu tại thời điểm đó.

### 3.3 M03 — Ngữ nghĩa SL/TP

**Đã làm:**
- `tp1_fill` có giá **chỉ khi** `part_why = TP1`. `tp2_fill` có giá **chỉ khi** `run_why = TP2`. Các trường hợp khác (SL, BE/Trail, không có leg TP1 do `tp1_pct = 0`, không có mục tiêu RUN) là `NA`.
- Giá thoát thực tế của từng leg nằm ở LEG (`fill`). POSITION không lặp lại giá thoát.
- LEG có thêm `expected_level` (mức TP khi thoát TP, mức stop khi thoát stop) và `fill_kind` (`LIMIT_LEVEL`, `LIMIT_GAP_OPEN`, `STOP_LEVEL_SLIP`, `STOP_GAP_OPEN_SLIP`).
- POSITION tách ba nhóm: mục tiêu dự kiến (`tp*_expected`), mục tiêu sau khớp (`tp*_post_fill`), và giá khớp TP (`tp*_fill`). Trong GD0, `post_fill = expected` vì không rebase.
- `tp1_hit` là giá đã chạm mức TP1, có thể bằng 1 khi không có leg TP1 (`tp1_pct = 0`). Khi đó `tp1_fill = NA`.

**Quyết định cần Tech Lead xác nhận:**
- Khi giá mở cửa đã vượt qua mức TP (gap), EA khớp leg tại giá mở cửa (`LIMIT_GAP_OPEN`) và ghi `tp1_fill`/`tp2_fill` = giá đó, vì leg đã đóng ở lệnh TP. Nếu Tech Lead muốn tách riêng (chỉ khớp đúng mức TP mới được tính là "fill at TP"), cần đổi quy tắc trong `FinalizePosition`. Hiện chưa đổi.

**Vẫn UNVERIFIED:**
- Thứ tự TP1 và SL/TP2 trong cùng một nến so với TradingView (`use_bar_magnifier = false`).
- Mô hình trượt của stop trong TradingView.

### 3.4 M04 — Run identity và tính đầy đủ

**Đã làm:**
- `RUN_ID` **chỉ gồm chữ số** (khớp `\d+` trong `parity.py`). Tự động: `yyyymmddhhmmss` (giờ máy lúc `OnInit`) + 2 chữ số thứ tự `01`–`99`. PO có thể nhập `InpRunId` (chỉ chữ số, tối đa 16 ký tự). `run_id_source` ghi `AUTO_TIME_SEQ` hoặc `PO_INPUT`.
- **Không ghi đè.** `LogOpen` kiểm tra `FileIsExist` trước khi mở. Nếu bất kỳ file nào của RUN_ID đã có thì `OnInit` trả về `INIT_FAILED`. Nếu không mở được đủ file thì EA cũng không chạy.
- META ghi đầy đủ cấu hình (khoảng 65 key: nhóm preset, tv_*, mt5_*, warmup), `start_server`, `start_state_*`.
- SUMMARY ghi `end_state` (`FLAT`/`OPEN_AT_STOP`), `stop_reason` (lý do gỡ EA), khoảng dữ liệu thực tế (`first/last_processed_bar_utc_ms`), `write_errors`, `run_complete` (1/0), `incomplete_reason`.
- `run_complete = 0` khi: log tắt (`LOG_OFF`), warmup chưa đạt (`WARMUP_NOT_MET`), thiếu dữ liệu (`DATA_MISSING`), mất nến (`PROCESS_GAP`), hoặc ghi file lỗi (`WRITE_ERROR`).

**Giới hạn:**
- Kiểm tra trùng chỉ có hiệu lực trong `Common\Files` của agent đang chạy. Với nhiều agent (hoặc tester chạy ở thư mục khác), không kiểm tra được chéo. UNVERIFIED.
- Tên và vị trí file trong Strategy Tester chưa kiểm chứng (đã ghi từ GD0-MQL5-001).

## 4. Checklist 14 điểm (cập nhật)

Nhãn giữ như GD0-MQL5-001: **MATCH** = logic khớp khi đọc code hai bên; **MISMATCH** = lệch đã chứng minh; **UNVERIFIED** = chưa có bằng chứng số hoặc còn phụ thuộc môi trường. **Vẫn chưa có điểm nào được xác nhận bằng số liệu.**

| # | Hạng mục | Nhãn | Thay đổi trong R2 | Ghi chú |
|---|---|---|---|---|
| 1 | ATR | MATCH | Không | Chờ số liệu cột `atr` |
| 2 | EMA seed, warmup | MATCH | **M02**: gate theo `calc_bars`, replay cửa sổ, META bằng chứng seed | Đã sửa lỗi gate `MinIdx+30`. Chưa có số liệu |
| 3 | Choppiness | MATCH | Không | Chờ số liệu cột `chop` |
| 4 | Phiên và múi giờ | UNVERIFIED | Không | Quy tắc NY-close và giờ mơ hồ cuối DST vẫn UNVERIFIED |
| 5 | Whipsaw | MATCH | Không | Trạng thái cắt được xây từ toàn bộ cửa sổ (M02) |
| 6 | Cửa sổ xác nhận | MATCH | **M02**: trạng thái khởi đầu từ replay | Chờ số liệu |
| 7 | Swing SL | MATCH | Không | |
| 8 | Pivot S/R | UNVERIFIED | Không | Hành vi khi giá bằng nhau vẫn chưa kiểm chứng |
| 9 | PDH/PDL | UNVERIFIED | Không | Ranh giới ngày D1 của broker so với feed TradingView |
| 10 | Khớp lệnh và trượt | UNVERIFIED | **M01**: trượt theo tick TV; **M03**: `fill_kind` ghi lại cách khớp | Mô hình trượt TV chưa kiểm |
| 11 | Hai leg | UNVERIFIED | **M03**: `expected_level`, `fill_kind` | Thứ tự trong nến chưa kiểm |
| 12 | Dời SL | MATCH | Không | Thời điểm TP1 khớp và dời SL cùng nến chưa kiểm |
| 13 | Entry Extension | MATCH | Không | |
| 14 | Feed | UNVERIFIED | Không | Không giải quyết được trong EA. Blocker cho mọi tuyên bố parity |

**Tổng: MATCH 8 (điểm 1, 2, 3, 5, 6, 7, 12, 13), MISMATCH 0, UNVERIFIED 6 (điểm 4, 8, 9, 10, 11, 14).**

**Điểm sizing (mục 6.1 của GD0-MQL5-001)** đã được xử lý bằng M01. Không phải điểm checklist nên không tính vào 14. Trạng thái: code xong, **UNVERIFIED** cho đến khi PO nhập giá trị TradingView thật và đối chiếu được.

## 5. Contract `docs/contracts/mt5_audit_v11.md`

Đã cập nhật lên phiên bản **1.1**. Các thay đổi chính:
- RUN_ID chỉ chữ số, quy tắc không ghi đè, `run_id_source`.
- META: key cũ đổi tên, key mới cho `tv_*`, `mt5_*`, warmup, trạng thái khởi đầu, cấu hình đầy đủ.
- SIGNAL, LEG, POSITION, SIZE_REJECT, SUMMARY: header mới (xem mục 6).
- Đơn vị: `qty_*_tv`, `budget_tv`, `risk_cash_tv`, `pnl_tv`, `equity_tv` theo TradingView, không phải USD/lot.
- Quy tắc `tp*_fill`, `run_complete`, bất biến 7–11.

## 6. Schema gửi Data Agent (chưa gửi được)

**Trạng thái:** không tìm thấy session Data Agent của GD0 trong danh sách session của tôi. Nội dung dưới đây cần chuyển tay cho Data Agent (hoặc Tech Lead) để cập nhật `tools/parity.py` trên nhánh `feature/gd0-data-parity`.

Tóm tắt:
- **Hợp đồng:** `docs/contracts/mt5_audit_v11.md` phiên bản 1.1 (trên nhánh này). Mọi KIND đều đổi header theo mục 5.4–5.9 của contract.
- **Tên file và RUN_ID:** pattern không đổi (`EMA920_v11_<CONFIG_ID>_<RUN_ID>_<KIND>.csv`, RUN_ID `\d+`). Dữ liệu 1.0 **không** tương thích.
- **Header cần cập nhật trong parser:** `SIGNAL`, `LEG`, `POSITION`, `SIZE_REJECT`, `SUMMARY` (đổi tên cột và thêm cột, xem contract). `META` đổi nhiều key.
- **Ý nghĩa `tp1_fill`/`tp2_fill`:** chỉ có giá khi leg khớp đúng TP. Parser phải coi `NA` là hợp lệ và không suy ra khớp TP từ giá thoát.
- **Giá thoát từng leg** nằm ở `LEG.fill`, không lặp ở POSITION.
- **Đơn vị:** `qty_*_tv`, tiền theo TradingView. Parser không được quy đổi sang USD hay lot.
- **Cờ đầy đủ:** `run_complete` và `incomplete_reason`. Parser phải loại run có `run_complete = 0` khỏi đối chiếu, hoặc đánh dấu rõ.
- **Chưa đổi:** BAR và CANDIDATE không đổi header.

## 7. Baseline và chữ ký

| File | SHA-256 | Khớp `SHA256SUMS.txt` |
|---|---|---|
| `baseline/pine/03_EMA_9_20_Cross_Pro_v3.1.pine` | `c8401236b913d483e2679917b2c3154f10a85f600cc77deed1d4dce11922f6f4` | Có |
| `baseline/mql5/04_EMA920_Pro_v31_Bot_v1.0.mq5` | `55612334122e982e21f741cd071c7ccbbb5f9994b79ff90eb064031bd43bba07` | Có |
| `configs/02_CONFIG_PRESETS.json` | `146face21a1d5c827f07035846c5e2a7ff1fe9cbae7c838fd7a76c73cd640f5e` | Có |

Không có file baseline nào bị sửa.

## 8. Changelog GD0-MQL5-002

Ghi trong file này, không sửa `CHANGELOG.md` dùng chung (theo task).

| Ngày | File | Hành động | SHA-256 trước | SHA-256 sau | Lý do |
|---|---|---|---|---|---|
| 2026-11-30 | `src/mql5/EMA920_Pro_v31_Bot_v1.1.mq5` | Sửa | `99405ecf75ba4f939f322725e17bbb3f3867b44809e6a692f234ee1812776851` | `56e0fe7ce7e74f8769c8fbdece6873ea61883cc5a13fd842d06fcd51be03a780` | M01–M04. Version `1.1.1-GD0` |
| 2026-11-30 | `docs/contracts/mt5_audit_v11.md` | Sửa | `bd7ad06c68cbfe8cc1c1bb3ae9dddbdac366c43deb62a083a0cf3f05bb165e66` | `efcc9342df317c41a705251c3a6589342844df4b2fd18330d81384ea0db86f8e` | Contract 1.1 |
| 2026-11-30 | `docs/reviews/GD0-MQL5-002_handover.md` | Thêm | — | (xem git) | Báo cáo bàn giao này |

**Thay đổi logic so với R1 (ngoài đổi cách ghi):**
1. Sizing: `CalcLots`/`LossPerLot`/`VolStep`/`LotStep` bị xóa. Thay bằng `CalcQtyTV`/`TVUnitRisk`/`RiskBudget` theo Pine. Đây là **thay đổi có chủ đích** (M01).
2. Warmup: gate theo `calc_bars`, lượt đầu replay cửa sổ với entry tắt (M02).
3. Ghi `tp*_fill` chỉ khi TP khớp; LEG thêm `expected_level`, `fill_kind` (M03).
4. RUN_ID mới; refuse nếu file tồn tại; META/SUMMARY đầy đủ (M04).

**Không đổi:** tín hiệu, bộ lọc, chỉ báo, ATR, EMA, pivot, PDH/PDL, sửa SL (`ManagePosition`), `PaperLeg` heuristic (chỉ thêm ghi `fill_kind`), guard GD0, preset A/B, baseline.

## 9. Checklist review (đối chiếu yêu cầu Tech Lead)

| Tiêu chí | Kết quả |
|---|---|
| M01 xử lý hoặc có blocker rõ | PASS (code). Blocker: PO phải nhập giá trị TradingView thật |
| M02 xử lý hoặc có blocker rõ | PASS (code). Blocker: chưa có dữ liệu để kiểm rolling-window và EMA seed |
| M03 xử lý hoặc có blocker rõ | PASS (code). Quyết định gap-fill cần Tech Lead |
| M04 xử lý hoặc có blocker rõ | PASS (code). Giới hạn kiểm tra trùng giữa các agent |
| Compile 0 lỗi | PASS (6230 và 6320) |
| Contract nhất quán với code | PASS (đọc đối chiếu thủ công; chưa có script tự động) |
| Baseline SHA-256 không đổi | PASS (3/3) |
| Schema gửi Data Agent | **Chưa gửi được** (không có session). Có nội dung tại mục 6 |
| Không force push, không merge, không Auto-fix, không chọn broker | PASS |

## 10. Rủi ro, blocker và việc chưa làm

- **Blocker cho parity:** (a) PO chưa nhập `InpTV*` từ META Pine thật, nên EA chưa chạy được; (b) broker PENDING (feed, PDH/PDL, giờ server); (c) EA không có nguồn giá khớp độc lập để tái lập FILL rebase của Pine.
- **Chưa kiểm:** mọi số liệu so với TradingView. Không có trường hợp nào được coi là parity đã chứng minh.
- **Chưa làm trong task này:** cập nhật `tools/parity.py` và test của nó (thuộc task đối chiếu, nhánh GD0-DATA-001); script kiểm tra contract tự động; gửi schema tới Data Agent (không có session).
- **Git:** file thay đổi `src/mql5/EMA920_Pro_v31_Bot_v1.1.mq5`, `docs/contracts/mt5_audit_v11.md`; file mới `docs/reviews/GD0-MQL5-002_handover.md`. Baseline không đổi. `CHANGELOG.md` không đổi. Không có `.ex5` nào trong repo.

## 11. Hướng dẫn PO (chạy trên máy PO)

Không chạy backtest dài hạn (01–10/2026 là Giai đoạn 1). Bước 5 chỉ là chạy thử ngắn.

1. Mở Pine v3.1 trên chart TradingView của PO. Ghi lại dòng `META` của Pine: `mintick`, `pointvalue`, `mincontract`, `qtyStep`, `currency`, và giá trị `fxRate` (1.0 nếu currency là USD).
2. Sao chép `src/mql5/EMA920_Pro_v31_Bot_v1.1.mq5` vào `MQL5\Experts\`. **Không** commit file `.ex5`.
3. Mở MetaEditor, compile (F7). Kết quả phải là `0 errors`. Gửi lại dòng `Result:` và bản MetaEditor (Help → About).
4. Mở Strategy Tester. Expert = `EMA920_Pro_v31_Bot_v1.1`; Symbol = mã của broker PO (PENDING); Period = M5; Deposit = 2500.
5. Tab Inputs: đặt `InpPreset = A`. Điền `InpTVTickSize`, `InpTVQtyStep`, `InpTVPointValue`, `InpTVFxRate` từ bước 1. Để `InpRunId` trống (EA tự sinh). **Nếu bỏ trống bất kỳ giá trị TV nào, EA sẽ không chạy và báo lý do trong Experts.**
6. Chạy thử ngắn (khoảng thời gian do Tech Lead chỉ định). Kiểm tra dòng `GD0 log file:` để lấy tên file. Kiểm tra `EMA920 SUMMARY` có `run_complete=1`.
7. Lặp lại với `InpPreset = B` trong lần chạy riêng.
8. Gửi lại cho Tech Lead: (a) dòng `Result:` của compile, (b) tên file CSV của mỗi lần chạy, (c) dòng `EMA920 SUMMARY` từ tab Experts, (d) các giá trị `InpTV*` đã nhập. Không gửi file CSV lên repository công khai.
9. Khi có dữ liệu TradingView, báo lại để đối chiếu theo `CONFIG_ID` và `signal_close_utc_ms`.

## 12. Đề xuất bước tiếp theo

1. Tech Lead nghiệm thu code M01–M04 và quyết định gap-fill (mục 3.3).
2. Chuyển schema mục 6 cho Data Agent. Data Agent cập nhật `parity.py` và test trên nhánh GD0-DATA-001.
3. PO chạy mục 11 (compile, nhập TV, chạy thử ngắn).
4. Tech Lead quyết định: (a) điều kiện sẵn sàng của Pine so với `MinIdx`, (b) cách xử lý D1 của broker (điểm 9), (c) mô hình FILL rebase.
