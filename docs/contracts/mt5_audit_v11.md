# Hợp đồng nhật ký kiểm toán MT5 — EA v1.1 (GD0-MQL5-001)

- Phiên bản hợp đồng: 1.0 (GD0)
- Áp dụng cho: `src/mql5/EMA920_Pro_v31_Bot_v1.1.mq5` (chế độ PAPER, Strategy Tester, M5)
- Nguồn logic: `baseline/pine/03_EMA_9_20_Cross_Pro_v3.1.pine` (đóng băng)

## 1. Tên file

```
EMA920_v11_<CONFIG_ID>_<RUN_ID>_<KIND>.csv
```

- `CONFIG_ID`: `V31-A-20261127`, `V31-B-20261130` hoặc `CUSTOM`.
- `RUN_ID`: số nguyên, là `TimeLocal()` (giây Unix) tại `OnInit`. Mỗi lần chạy tạo một bộ file mới.
- `KIND`: `META`, `BAR`, `CANDIDATE`, `SIGNAL`, `LEG`, `SLMOVE`, `POSITION`, `SIZE_REJECT`, `SUMMARY`.
- Nơi ghi: `FILE_COMMON` (thư mục Common\Files của môi trường chạy). Trong Strategy Tester, vị trí thực tế do agent của tester quyết định; xem mục 8 của handover (chưa kiểm chứng).

Không trộn A/B hay nhiều lần chạy trong cùng một file: tên file đã mang `CONFIG_ID` và `RUN_ID`.

## 2. Định dạng chung

| Thuộc tính | Quy định |
|---|---|
| Mã hóa | ASCII thuần (không dấu tiếng Việt trong dữ liệu). Source EA cũng ASCII. |
| Dòng kết thúc | CRLF (`\r\n`). Dòng cuối có CRLF. |
| Ngăn cách | dấu phẩy `,`. Không có dấu phẩy trong giá trị. Lý do nhiều giá trị dùng `|`. |
| Dòng đầu | Header. Không có dòng trống. |
| Hai cột đầu | Mọi dòng (mọi KIND) đều bắt đầu bằng `config_id,run_id`. |
| Giá trị thiếu | Chuỗi `NA`. Không để trống. |
| Số thập phân | Dấu chấm. Không có dấu phân tách hàng nghìn. |

## 3. Quy tắc thời gian

| Trường | Kiểu | Ý nghĩa |
|---|---|---|
| `*_server` / `bar_open_server` | `YYYY.MM.DD HH:MM` | Giờ server broker (hiển thị, để điều tra DST). Không dùng để khớp với Pine. |
| `*_utc_ms` | số nguyên, mili giây Unix UTC | **Khóa đối chiếu chính.** Tính bằng `ServerToUTC(open) + PeriodSeconds()` rồi nhân 1000 (= Pine `time_close`). |
| `signal_close_vn` | `YYYY.MM.DD HH:MM` | Giờ Việt Nam (UTC+7), chỉ để đọc. |

- Mọi bản ghi liên quan đến một tín hiệu dùng **`signal_close_utc_ms`** làm khóa liên kết (`link key`). Vì EA chỉ có tối đa một vị thế tại một thời điểm, khóa này là duy nhất trong một run.
- Quy đổi server → UTC: `GMT+2` mùa đông, `GMT+3` khi DST Mỹ đang có hiệu lực (quy tắc NY-close). DST được tính trên `server - 3h`. Giờ mơ hồ khi kết thúc DST mùa thu **chưa được kiểm chứng** (UNVERIFIED).
- Khi chọn `SRV_TZ_FIXED`, offset cố định `InpServerGMT` được dùng cho mọi nến.

## 4. Đơn vị

| Đại lượng | Đơn vị |
|---|---|
| Giá (`open`, `close`, `entry_*`, `sl_*`, `tp*`, `zone_level`, `fill`, `*_px`) | đơn vị giá của symbol (XAUUSD: USD/oz), làm tròn theo `_Digits` |
| `ema_*`, `atr`, `sep_atr`, `risk_atr`, `ext_atr` | đơn vị giá (6 chữ số thập phân); `sep_atr`, `risk_atr`, `ext_atr` là bội số của ATR (không đơn vị) |
| `chop` | điểm 0–100 (6 chữ số) |
| `spread_pts` | **points** (`MqlRates.spread`, nhân với `_Point`) |
| `spread_median_pts`, `spread_min_pts`, `spread_max_pts` | points, `spread_unit` = `points` |
| `lots_*` | lot (làm tròn theo bước khối lượng dùng) |
| `risk_cash`, `pnl_usd`, `paper_equity`, `budget_usd` | USD (đơn vị tiền paper, không phải tiền thật) |
| `R`, `leg_R`, `sumR` | bội số R (không đơn vị), 4 chữ số |
| `winrate_pct` | phần trăm, 2 chữ số |

## 5. Các KIND và schema

Mọi dòng có tiền tố `config_id,run_id,`. Các cột dưới đây nằm sau tiền tố.

### 5.1 META (cặp khóa–giá trị)

Header: `key,value`. Mỗi dòng là một cặp `key,value`.

| key | Ví dụ | Ghi chú |
|---|---|---|
| ea_version | 1.1.0-GD0 | |
| preset | A / B / Custom | |
| config_id | V31-A-20261127 | |
| run_id | 1764493200 | |
| symbol, period | XAUUSD, PERIOD_M5 | symbol không bị EA ép; PO phải dùng XAUUSD |
| tick_size, point, digits | | |
| volume_step, lot_step_used | | `lot_step_used` = bước thực dùng (có thể là `InpQtyStepIn`) |
| contract_size | | |
| mode | PAPER | |
| tester | 1 / 0 | |
| server_tz, server_gmt_fixed | | |
| session_start, session_end, session_utc_offset | 06:00, 23:30, 7 | |
| risk_pct, compound, fixed_capital, slip_ticks | | |
| calc_bars, warmup_min, min_idx | | `warmup_min` = 1500 |
| entry_extension_on, entry_extension_max | | |
| real_trading_compiled | 0 | luôn 0 trong GD0 |
| external_notify_compiled | 0 | luôn 0 trong GD0 |
| start_server | | |

### 5.2 BAR (một dòng cho mỗi nến đã đóng được xử lý từ `MinIdx`)

Header:
```
bar_open_server,bar_close_utc_ms,open,high,low,close,ema_fast,ema_slow,ema_trend,atr,chop,cross_up,cross_dn,prev_x,session_ok,spread_pts
```

- `cross_up`, `cross_dn`: 1/0 — cắt lên/xuống tại nến này.
- `prev_x`: `PrevX(i)` tại nến này (số cắt trong `whipLen` nến, trừ cắt hiện tại).
- `session_ok`: 1/0 theo `InSession`.

### 5.3 CANDIDATE (một dòng cho mỗi nến có `baseL` hoặc `baseS`, khi chưa có vị thế)

Header:
```
signal_close_utc_ms,bar_open_server,dir,result,reasons,close,ema_fast,ema_slow,atr,chop,sep_atr,risk_atr,ext_atr,prev_x,spread_pts
```

- `dir`: 1 (long) / -1 (short).
- `result`: `PASS` hoặc `REJECT`.
- `reasons`: `NONE` nếu không có lý do; nếu không thì các mã nối bằng `|`, ví dụ `CHOP|EXTENSION|`. Mã hợp lệ: `CHOP`, `SESSION`, `SEPARATION`, `WHIPSAW`, `EMA_TREND`, `ATR_SL`, `ROOM`, `EXTENSION`.
- `ext_atr` = `abs(close - EMA fast)/ATR`; `NA` khi ATR không hợp lệ (`ATR <= 0`).
- `prev_x` = `prevX` đã chụp tại nến cắt (khác với `BAR.prev_x`, là giá trị tại nến hiện tại).

### 5.4 SIGNAL (một dòng cho mỗi tín hiệu được vào lệnh)

Header:
```
signal_close_utc_ms,bar_open_server,signal_close_server,signal_close_vn,dir,mode,signal_close_price,entry_expected,entry_sim,sl_initial,tp1_expected,tp2_expected,risk_px,lots_total,lots_tp1,lots_run,risk_cash,zone_level,atr,ema_fast,ema_slow,spread_pts
```

- `entry_expected` = close + `slip_ticks` (làm tròn tick), là giá dự kiến.
- `entry_sim` = giá vào lệnh mô phỏng PAPER (trong GD0 bằng `entry_expected`).
- `tp2_expected` = `trail` nếu không có mục tiêu runner cố định.
- `signal_close_utc_ms` là **link key**.

### 5.5 LEG (một dòng khi một leg đóng)

Header:
```
signal_close_utc_ms,leg,event_bar_close_utc_ms,why,fill,leg_R
```

- `leg`: `TP1` hoặc `RUN`.
- `why`: `TP1`, `SL` (leg TP1); `TP2`, `SL`, `BE/Trail` (leg RUN).
- `fill`: giá khớp mô phỏng (PAPER heuristic, UNVERIFIED).

### 5.6 SLMOVE (một dòng khi SL được dời)

Header:
```
signal_close_utc_ms,event_bar_close_utc_ms,old_sl,new_sl,ext_extreme
```

- `ext_extreme`: đỉnh/đáy bất lợi nhất đã đạt (`P_ext`) tại thời điểm dời.

### 5.7 POSITION (một dòng khi vị thế đóng hoàn toàn)

Header:
```
signal_close_utc_ms,dir,mode,entry_sim,sl_initial,sl_final,tp1_expected,tp1_fill,tp2_expected,tp2_fill,tp1_hit,part_why,run_why,exit_bar_close_utc_ms,R,pnl_usd,equity_paper
```

- `tp1_expected`, `tp2_expected`: mục tiêu đã dự kiến khi vào lệnh.
- `tp1_fill`, `tp2_fill`: giá khớp thực tế mô phỏng; `NA` nếu leg đó không khớp TP.
- `tp1_hit`: 1/0.
- `R` = tổng R có trọng số theo khối lượng.

### 5.8 SIZE_REJECT

Header:
```
event_bar_close_utc_ms,dir,lots,dist_px,budget_usd
```

Ghi khi khối lượng tính được nhỏ hơn bước/lot tối thiểu.

### 5.9 SUMMARY (một dòng, ghi khi `OnDeinit`)

Header:
```
positions,win,loss,be,winrate_pct,sumR,net_usd,paper_equity,spread_n,spread_median_pts,spread_min_pts,spread_max_pts,spread_unit
```

- `spread_*` tính trên mọi nến đã xử lý (từ `BAR`), đơn vị `points`.
- `winrate_pct` là tỷ lệ **theo vị thế**, không phải theo leg.

## 6. Quy tắc thiếu dữ liệu

| Tình huống | Ghi |
|---|---|
| ATR không hợp lệ (`<= 0`) | `atr`, `risk_atr`, `ext_atr`: `NA`. Với Entry Extension bật, nến bị `REJECT` với `EXTENSION`. |
| EMA trend chưa đủ dữ liệu | `ema_trend`: `NA` (trong thực tế không xảy ra khi `calc_bars >= 1500`). |
| Không có `D1` cho PDH/PDL | Mức không được thêm vào vùng cản (giống v1.0). Không ghi giá trị giả. |
| Giá khớp không có (leg chưa đóng) | `fill` = `NA`, `tp*_fill` = `NA`. |
| Dòng không có khóa | Không được ghi. Mỗi dòng ràng buộc với `config_id` và `run_id`. |

## 7. Bất biến cần kiểm tra

1. Mọi dòng của một file có cùng số trường với header.
2. Mọi dòng có `config_id` đúng bằng tên file.
3. Không có dấu phẩy trong trường giá trị (`reasons` dùng `|`).
4. `signal_close_utc_ms` của `SIGNAL` khớp với `LEG`, `SLMOVE`, `POSITION`.
5. Không có dòng `POSITION` mà không có `SIGNAL` tương ứng.
6. `spread_pts` là số nguyên không âm.

Script kiểm tra (`tools/parity.py`) chưa được viết trong task này; đây là việc của task đối chiếu sau.
