# Hợp đồng nhật ký kiểm toán MT5 — EA v1.1

- Phiên bản schema: **1.1** (GD0-MQL5-002). Ghi chú làm rõ GD0-MQL5-003 không đổi header CSV hoặc tên cột; file sinh bởi bản 1.0 không đọc được bằng schema 1.1.
- Áp dụng cho: `src/mql5/EMA920_Pro_v31_Bot_v1.1.mq5`, `GD0_EA_VERSION` = `1.1.1-GD0` (chế độ PAPER, Strategy Tester, M5).
- Nguồn logic: `baseline/pine/03_EMA_9_20_Cross_Pro_v3.1.pine` (đóng băng).
- Trạng thái đối chiếu: **UNVERIFIED** cho đến khi có dữ liệu thật (xem handover GD0-MQL5-002).

## 1. Tên file và RUN_ID

```
EMA920_v11_<CONFIG_ID>_<RUN_ID>_<KIND>.csv
```

- `CONFIG_ID`: `V31-A-20261127`, `V31-B-20261130` hoặc `CUSTOM`.
- `RUN_ID`: **chỉ gồm chữ số** (khớp `\d+`), tối đa 16 ký tự.
  - Tự động (`run_id_source` = `AUTO_TIME_SEQ`): `yyyymmddhhmmss` (giờ máy lúc `OnInit`) + 2 chữ số thứ tự `01`–`99`. Nếu đã có file trùng thì tăng thứ tự.
  - PO nhập (`run_id_source` = `PO_INPUT`): input `InpRunId`, chỉ chữ số.
- **Không ghi đè.** Trước khi mở file, EA kiểm tra mọi `KIND` của `CONFIG_ID` + `RUN_ID`. Nếu có file cũ, EA không chạy (`INIT_FAILED`). Lý do: `FILE_WRITE` cắt file cũ.
- Phạm vi kiểm tra trùng: thư mục `Common\Files` của agent đang chạy. Nhiều agent có thư mục riêng nên không kiểm tra được chéo (UNVERIFIED).
- `KIND`: `META`, `BAR`, `CANDIDATE`, `SIGNAL`, `LEG`, `SLMOVE`, `POSITION`, `SIZE_REJECT`, `SUMMARY`.
- Nơi ghi: `FILE_COMMON`. Trong Strategy Tester, vị trí do agent quyết định; xem handover (chưa kiểm chứng).

Không trộn A/B hay nhiều lần chạy trong cùng một file.

## 2. Định dạng chung

| Thuộc tính | Quy định |
|---|---|
| Mã hóa | ASCII thuần. |
| Dòng kết thúc | CRLF (`\r\n`). Dòng cuối có CRLF. |
| Ngăn cách | dấu phẩy `,`. Không có dấu phẩy trong giá trị. Danh sách dùng `\|`. |
| Dòng đầu | Header. Không có dòng trống. |
| Hai cột đầu | Mọi dòng (mọi KIND) bắt đầu bằng `config_id,run_id`. |
| Giá trị thiếu | Chuỗi `NA`. Không để trống. |
| Số thập phân | Dấu chấm. Không có dấu phân tách hàng nghìn. |

## 3. Quy tắc thời gian

| Trường | Kiểu | Ý nghĩa |
|---|---|---|
| `*_server` / `bar_open_server` | `YYYY.MM.DD HH:MM` | Giờ server broker (hiển thị). Không dùng để khớp với Pine. |
| `*_utc_ms` | số nguyên, mili giây Unix UTC | **Khóa đối chiếu chính.** `ServerToUTC(open) + PeriodSeconds()` nhân 1000 (= Pine `time_close`). |
| `signal_close_vn` | `YYYY.MM.DD HH:MM` | Giờ Việt Nam (UTC+7), chỉ để đọc. |

- Mọi bản ghi liên quan đến một tín hiệu dùng `signal_close_utc_ms` làm khóa liên kết.
- Quy đổi server → UTC: `GMT+2` mùa đông, `GMT+3` khi DST Mỹ có hiệu lực (quy tắc NY-close). Giờ mơ hồ khi kết thúc DST mùa thu: UNVERIFIED.
- `SRV_TZ_FIXED`: dùng offset cố định `InpServerGMT`.
- `SRV_TZ_UNSET` là sentinel an toàn; `InpServerGMT=99` là sentinel fixed-offset. EA từ chối khởi chạy khi timezone chưa được PO xác nhận.

## 4. Đơn vị

| Đại lượng | Đơn vị |
|---|---|
| Giá (`open`, `close`, `entry_*`, `sl_*`, `tp*`, `zone_level`, `fill`, `*_px`) | đơn vị giá của symbol. `P2S` chỉ định dạng chuỗi với `max(_Digits, số chữ số thập phân cần cho InpTVTickSize)`, tối đa 16; không làm tròn giá trong chiến lược. Các hàm làm tròn chiến lược vẫn dùng tick TradingView như trước. |
| `ema_*`, `atr`, `unit_risk_tv`(cùng đơn vị tiền TV) | đơn vị giá, 6 chữ số. |
| `sep_atr`, `risk_atr`, `ext_atr` | bội số ATR (không đơn vị). |
| `chop` | điểm 0–100. |
| `spread_pts` | **points** MT5 (`MqlRates.spread`). |
| `qty_*_tv` | số lượng theo Pine (`qty`), bước `tv_qty_step`. **Không phải lot MT5.** |
| `budget_tv`, `risk_cash_tv`, `pnl_tv`, `equity_tv` | tiền TradingView = `syminfo.currency`. Không phải USD trừ khi currency là USD. Là tiền paper, không phải tiền thật. |
| `R`, `leg_R`, `sumR` | bội số R (4 chữ số). |
| `winrate_pct` | phần trăm (2 chữ số). |
| `mt5_*` | thông số broker MT5, chỉ chẩn đoán. Không dùng để tính giá hay khối lượng. |

## 5. Các KIND và schema

Mọi dòng có tiền tố `config_id,run_id,`. Các cột dưới đây nằm sau tiền tố.

### 5.1 META (cặp khóa–giá trị)

Header: `key,value`. Mỗi dòng đúng hai trường.

| Nhóm | Key | Ghi chú |
|---|---|---|
| Định danh | `ea_version`, `run_id_source`, `preset`, `config_id`, `run_id`, `symbol`, `period`, `mode`, `tester`, `start_server` | `mode` = PAPER. `tester` = 1/0. |
| Cờ compile | `real_trading_compiled`, `external_notify_compiled` | luôn 0 trong GD0. |
| Server time | `server_tz`, `server_gmt_fixed` | |
| TradingView spec (PO nhập từ META Pine) | `tv_tick_size`, `tv_qty_step`, `tv_qty_step_source`, `tv_point_value`, `tv_fx_rate`, `tv_slip_px`, `tv_initial_capital` | `tv_qty_step_source` = `INPUT_QTYSTEP` hoặc `MINCONTRACT`. `tv_fx_rate` = 1.0 khi currency USD. |
| MT5 spec (chẩn đoán) | `mt5_tick_size`, `mt5_point`, `mt5_digits`, `mt5_volume_min`, `mt5_volume_max`, `mt5_volume_step`, `mt5_contract_size` | Không dùng để tính giá hay khối lượng. |
| Cấu hình đầy đủ | `fast_len`, `slow_len`, `sig_window`, `need_beyond`, `allow_long`, `allow_short`, `exit_on_opp`, `qty_step_in`, `fee_per_lot`, `extra_stop_px`, `swing_str`, `sl_lookback`, `sl_buf_atr`, `min_sl_atr`, `max_sl_atr`, `atr_len`, `use_chop`, `chop_max`, `chop_len`, `use_whip`, `max_prev_x`, `whip_len`, `use_sep`, `sep_min`, `use_trend`, `trend_len`, `use_sess`, `session_start`, `session_end`, `session_utc_offset`, `use_adx`, `use_htf`, `research_on`, `use_room`, `min_room_r`, `piv_len`, `zone_age`, `use_pdhl`, `use_ext`, `ext_max`, `tp1_r`, `tp1_pct`, `be_off_r`, `trail_mode`, `trail_swing_n`, `trail_atr_mult`, `run_mode`, `run_r`, `risk_pct`, `compound`, `fixed_capital`, `slip_ticks`, `calc_bars`, `warmup_min`, `min_idx`, `price_log_digits` | Đủ tham số để tái lập run. `trail_mode`, `run_mode` là số enum. `price_log_digits` chỉ mô tả định dạng P2S, không đổi phép tính. |
| Warmup/trạng thái (M02/MQL5-003) | `warmup_requested_bars`, `warmup_received_bars`, `warmup_status`, `warmup_first_bar_server`, `warmup_first_bar_close_utc_ms`, `warmup_last_bar_server`, `warmup_last_bar_close_utc_ms`, `indicator_min_idx`, `ema_fast_seed_fraction_left`, `ema_slow_seed_fraction_left`, `ema_trend_seed_fraction_left`, `warmup_replay_mode`, `cross_state_replay_scope`, `cross_up_bar_server`, `cross_up_age_bars`, `cross_up_prev_x`, `cross_up_used`, `cross_dn_bar_server`, `cross_dn_age_bars`, `cross_dn_prev_x`, `cross_dn_used`, `position_state_source`, `equity_state_source`, `start_state_position`, `start_state_equity_tv`, `start_state_note`, `state_sync_status`, `parity_claim` | Xem mục 6.1. `warmup_replay_mode` = `REPLAY_NO_ENTRY`; `cross_state_replay_scope` = `AVAILABLE_WINDOW_ONLY`; `state_sync_status` và `parity_claim` = `UNVERIFIED`. |

META warmup chỉ được ghi sau khi đã nạp đủ cửa sổ và replay xong. Nếu run không đạt warmup, không có các key này. SUMMARY ghi `run_complete` = 0.

### 5.2 BAR (một dòng cho mỗi nến đã đóng từ `MinIdx`)

Header:
```
bar_open_server,bar_close_utc_ms,open,high,low,close,ema_fast,ema_slow,ema_trend,atr,chop,cross_up,cross_dn,prev_x,session_ok,spread_pts
```

- Không đổi so với 1.0.
- Lượt replay warmup đầu run cũng ghi BAR (từ `MinIdx`), nhưng không có vị thế và không có SIGNAL.

### 5.3 CANDIDATE (một dòng cho mỗi nến có `baseL` hoặc `baseS`, khi chưa có vị thế)

Header:
```
signal_close_utc_ms,bar_open_server,dir,result,reasons,close,ema_fast,ema_slow,atr,chop,sep_atr,risk_atr,ext_atr,prev_x,spread_pts
```

- Không đổi so với 1.0.
- `reasons`: `NONE` hoặc các mã nối bằng `|`: `CHOP`, `SESSION`, `SEPARATION`, `WHIPSAW`, `EMA_TREND`, `ATR_SL`, `ROOM`, `EXTENSION`.

### 5.4 SIGNAL (một dòng cho mỗi tín hiệu vào lệnh)

Header (mới ở 1.1):
```
signal_close_utc_ms,bar_open_server,signal_close_server,signal_close_vn,dir,mode,signal_close_price,entry_expected,entry_sim,sl_initial,tp1_expected,tp2_expected,risk_px,qty_total_tv,qty_tp1_tv,qty_run_tv,budget_tv,risk_cash_tv,unit_risk_tv,zone_level,atr,ema_fast,ema_slow,spread_pts,mt5_size_check
```

- `entry_expected` = `round_to_tick(close + d * slip_ticks * tv_tick_size)`, khớp Pine `planned`.
- `entry_sim` = giá vào lệnh mô phỏng PAPER. Trong GD0 bằng `entry_expected`.
- `sl_initial` = `f_stop(swing ± buffer, d)`.
- `budget_tv` = `riskCashNow` = `(compound ? equity_tv : initial capital) * risk_pct / 100`.
- `qty_total_tv` = `q` = `f_qty(budget_tv, dist)`. `qty_tp1_tv` = phần TP1, `qty_run_tv` = phần RUN. Hai phần cộng lại bằng `qty_total_tv`.
- `unit_risk_tv` = `(dist + slip) * tv_point_value / tv_fx_rate` (Pine `unitRisk`, không có phí).
- `risk_cash_tv` = `q * dist * tv_point_value / tv_fx_rate` (Pine `pRiskCash`).
- `tp2_expected` = `trail` nếu không có mục tiêu RUN cố định.
- `mt5_size_check` (chẩn đoán, **không đổi `qty`**): `OK`, `BELOW_MT5_MIN`, `ABOVE_MT5_MAX`, `NOT_MT5_STEP_MULTIPLE`, `MT5_SPEC_MISSING`.

### 5.5 LEG (một dòng khi một leg đóng)

Header (mới ở 1.1):
```
signal_close_utc_ms,leg,event_bar_close_utc_ms,why,fill,leg_R,expected_level,fill_kind
```

- `leg`: `TP1` hoặc `RUN`.
- `why`: leg TP1 → `TP1` hoặc `SL`. Leg RUN → `TP2`, `SL` hoặc `BE/Trail`.
- `fill`: **giá thoát thực tế** (mô phỏng PAPER, UNVERIFIED). Đây là nơi duy nhất giữ giá thoát thực tế của từng leg.
- `expected_level`: mức đã dự kiến cho lần thoát. Với TP: mức TP. Với SL/BE/Trail: mức stop tại thời điểm khớp.
- `fill_kind`: cách tạo giá khớp mô phỏng:
  - `LIMIT_LEVEL`: chạm mức TP trong nến.
  - `LIMIT_GAP_OPEN`: mở cửa vượt qua mức TP, khớp tại giá mở cửa.
  - `STOP_LEVEL_SLIP`: chạm stop trong nến, khớp tại stop cộng slip bất lợi.
  - `STOP_GAP_OPEN_SLIP`: mở cửa vượt qua stop, khớp tại giá mở cửa cộng slip bất lợi.

### 5.6 SLMOVE (một dòng khi SL được dời)

Header:
```
signal_close_utc_ms,event_bar_close_utc_ms,old_sl,new_sl,ext_extreme
```

- Không đổi so với 1.0.

### 5.7 POSITION (một dòng khi vị thế đóng hoàn toàn)

Header (mới ở 1.1):
```
signal_close_utc_ms,dir,mode,entry_sim,sl_initial,sl_final,tp1_expected,tp1_post_fill,tp1_fill,tp2_expected,tp2_post_fill,tp2_fill,tp1_hit,part_why,run_why,exit_bar_close_utc_ms,R,pnl_tv,equity_tv
```

- **Mục tiêu dự kiến** (`tp1_expected`, `tp2_expected`): mục tiêu đã tính khi vào lệnh. `tp2_expected` = `trail` nếu không có.
- **Mục tiêu sau khi khớp** (`tp1_post_fill`, `tp2_post_fill`): mục tiêu còn hiệu lực sau khi khớp. Trong GD0 không dời mục tiêu khi khớp (entry mô phỏng = dự kiến) nên bằng `expected`. Pine có dời mục tiêu theo giá khớp thực tế. Đây là điểm đối chiếu (UNVERIFIED).
- **Giá khớp TP** (`tp1_fill`, `tp2_fill`):
  - `tp1_fill` có giá chỉ khi `part_why` = `TP1`. Mọi trường hợp khác là `NA` (SL, không có leg TP1, hoặc `tp1_pct` = 0).
  - `tp2_fill` có giá chỉ khi `run_why` = `TP2`. Mọi trường hợp khác là `NA` (SL, BE/Trail, hoặc không có mục tiêu RUN).
- `tp1_hit` = 1 khi giá đã chạm mức TP1, kể cả khi `tp1_pct` = 0 (khi đó không có leg TP1 nên `tp1_fill` = `NA`).
- `part_why`, `run_why`: lý do đóng từng leg.
- Giá thoát thực tế của từng leg **không** lặp lại ở POSITION. Xem `LEG.fill`.
- `R` = tổng R có trọng số theo số lượng. `pnl_tv` và `equity_tv` tính theo đơn vị TradingView.

### 5.8 SIZE_REJECT

Header (mới ở 1.1):
```
event_bar_close_utc_ms,dir,qty_tv,dist_px,budget_tv,reason
```

- `reason` = `QTY_BELOW_STEP`: `q` không đạt `q >= qtyStep - epsQ` hoặc `q <= 0`. Đây là điều kiện Pine dùng để bỏ lệnh.

### 5.9 SUMMARY (một dòng, ghi khi `OnDeinit`)

Header (mới ở 1.1):
```
positions,win,loss,be,winrate_pct,sumR,net_tv,equity_tv,spread_n,spread_median_pts,spread_min_pts,spread_max_pts,spread_unit,end_state,stop_reason,first_processed_bar_utc_ms,last_processed_bar_utc_ms,processed_bars,skipped_bars,process_resets,data_gap_bars,max_data_gap_sec,data_missing_events,write_errors,run_complete,incomplete_reason
```

- `spread_*` tính trên mọi nến đã xử lý, đơn vị `points`.
- `winrate_pct` là tỷ lệ **theo vị thế**.
- `end_state`: `FLAT` hoặc `OPEN_AT_STOP`.
- `stop_reason`: lý do gỡ EA (`PROGRAM`, `REMOVED`, `RECOMPILE`, `CHART_CHANGE`, `CHART_CLOSE`, `PARAMETERS`, `ACCOUNT`, `TEMPLATE`, `INIT_FAILED`, `TERMINAL_CLOSE`).
- `first_processed_bar_utc_ms`, `last_processed_bar_utc_ms`: khoảng dữ liệu thực tế đã xử lý. `NA` nếu chưa xử lý nến nào.
- `processed_bars`: số nến đã xử lý, **bao gồm** lượt replay warmup.
- `skipped_bars`: số nến bị bỏ qua giữa hai lần xử lý (ví dụ do mất nến). Phải bằng 0 để run hoàn chỉnh.
- `process_resets`: số lần mất dấu nến xử lý cuối trong cửa sổ. Phải bằng 0.
- `data_gap_bars`, `max_data_gap_sec`: số khoảng cách thời gian giữa hai nến liên tiếp lớn hơn một chu kỳ. Cuối tuần và nghỉ lễ là bình thường, nên đây chỉ là thông tin (UNVERIFIED với nguyên nhân).
- `data_missing_events`: số lần cửa sổ dữ liệu giảm dưới `calc_bars` sau khi đã warmup.
- `write_errors`: số lần `FileOpen`/`FileWriteString` thất bại. Phải bằng 0.
- `run_complete`: 1 khi và chỉ khi `incomplete_reason` = `NONE`.
- `incomplete_reason`: `NONE` hoặc các mã nối bằng `|`: `LOG_OFF`, `WARMUP_NOT_MET`, `DATA_MISSING`, `PROCESS_GAP`, `WRITE_ERROR`.

## 6. Quy tắc dữ liệu thiếu và warmup

### 6.1 Warmup (M02)

- EA **không xử lý** cho đến khi `CopyRates` trả về đủ `calc_bars` nến (`>= 1500`). Đây là `warmup_requested_bars`.
- Khi đủ, lượt xử lý đầu tiên **replay toàn bộ cửa sổ** với entry bị tắt. Mục đích là để trạng thái cắt, PrevX và SL swing được xây từ lịch sử nạp vào, không chỉ từ vài nến cuối (lỗi của 1.0).
- Lượt replay ghi BAR từ `MinIdx`, nhưng không ghi SIGNAL và không mở vị thế.
- `ema_*_seed_fraction_left` = `(1 - 2/(len+1))^(n-1)`: phần sai số do seed SMA còn lại ở nến cuối cửa sổ. Đây là **cận**, không phải số đo parity.
- META ghi sau khi replay xong. Cross gần nhất trong cửa sổ được ghi bằng bar server, tuổi, `PrevX` và `used`; các giá trị này chỉ tái lập từ `CopyRates` hiện có (`cross_state_replay_scope=AVAILABLE_WINDOW_ONLY`).
- `start_state_position=FLAT` vì lượt replay tắt entry; `start_state_equity_tv` bằng vốn ban đầu vì không có PnL được replay. Đây là trạng thái EA sau warmup, **không phải** trạng thái Pine tại cùng timestamp. EA không thể suy ra vị thế mở hoặc equity đã thay đổi của Pine từ indicator warmup.
- EMA/ATR được khởi tạo từ cửa sổ MT5 nhận được. Số bar warmup và phần dư seed EMA được log, nhưng không chứng minh rằng Pine và MT5 bắt đầu từ cùng bar hoặc cùng feed. Indicator readiness parity vẫn **UNVERIFIED**.
- `MinIdx` và công thức hiện tại được giữ nguyên. Đối chiếu điều kiện ready của Pine (`bar_index > max(trendLen, slLookback + swingStr + 5)`) với `MinIdx` của EA vẫn **UNVERIFIED**.

### 6.1.1 Đồng bộ trạng thái Pine/EA

Để có phép so sánh trạng thái hợp lệ, cần cùng symbol/feed, cùng OHLC, cùng múi giờ server, cùng thời điểm bắt đầu, cùng preset và vốn khởi đầu. Phương pháp khả thi về nguyên tắc là replay cả hai từ cùng một anchor trước cửa sổ đối chiếu, để indicator, cross, vị thế PAPER và equity đi qua cùng các nến đã đóng.

EA hiện tại **không thực hiện** replay giao dịch từ anchor chung: nó chỉ lấy `calc_bars` nến gần nhất và replay `REPLAY_NO_ENTRY`. Vì vậy chưa thể đồng bộ position/equity Pine ở một thời điểm sau đó. Không được coi `FLAT` và vốn ban đầu trong META là trạng thái Pine. Đây là blocker cho parity trạng thái đầu kỳ.

Điều tra tiếp theo cần dữ liệu PO: Pine `AUDIT2`/trades bao phủ trước anchor; MT5 OHLC/tick history cùng phạm vi; đối chiếu nến trước. Sau khi xác nhận cùng feed và anchor, Tech Lead quyết định có giao một chế độ PAPER warmup replay có entry bị ẩn khỏi log đối chiếu hay một cơ chế khôi phục trạng thái. Không thay Pine/preset, không thay `MinIdx`, và không triển khai cách phục hồi fill rebase trong bước này.

### 6.1.2 Định dạng giá trong log (GD0-MQL5-003)

- `P2S` dùng `max(_Digits, số chữ số thập phân tối thiểu để biểu diễn InpTVTickSize)`, tối đa 16 chữ số. Quy tắc này áp dụng cho OHLC, entry, SL, TP và các trường giá khác gọi `P2S`.
- `P2S` chỉ định dạng double thành chuỗi. Nó không gọi `RoundTick`, `StopRound` hoặc `TargetRound`; mọi phép làm tròn chiến lược giữ nguyên.
- Header CSV không đổi. `price_log_digits` ghi độ chính xác định dạng đang dùng trong META.
- Tick không phải lũy thừa của 10 vẫn được biểu diễn bằng số chữ số thập phân tối thiểu (ví dụ tick 0.25 cần 2 chữ số).

### 6.1.3 Múi giờ server chưa xác nhận

- Preset A/B không chứa múi giờ broker. `InpServerTZ=SRV_TZ_UNSET` và `InpServerGMT=99` khiến EA từ chối khởi chạy, để không âm thầm dùng NY-close hoặc offset giả.
- PO chọn `SRV_TZ_NY_CLOSE` hoặc `SRV_TZ_FIXED` chỉ sau khi biết quy tắc của broker. Nếu chọn FIXED, nhập offset UTC thực tế trong `InpServerGMT`.

### 6.2 Các tình huống khác

| Tình huống | Ghi |
|---|---|
| ATR không hợp lệ (`<= 0`) | `atr`, `risk_atr`, `ext_atr`: `NA`. Với Entry Extension bật, nến bị `REJECT` với `EXTENSION`. |
| EMA trend chưa đủ dữ liệu | `ema_trend`: `NA`. Không xảy ra khi `calc_bars >= 1500`. |
| Không có D1 cho PDH/PDL | Mức không được thêm vào vùng cản. Không ghi giá trị giả. |
| Leg chưa đóng khi POSITION ghi | Không xảy ra trong GD0: POSITION chỉ ghi khi cả hai leg đã đóng. |
| Mục tiêu RUN không có | `tp2_expected` = `trail`, `tp2_fill` = `NA`. |
| Warmup chưa đủ hoặc cửa sổ bị thu hẹp | Không ghi SIGNAL. SUMMARY `run_complete` = 0 với lý do tương ứng. |
| Mất nến xử lý | `skipped_bars` > 0 hoặc `process_resets` > 0. SUMMARY `run_complete` = 0. |
| Ghi file thất bại | `write_errors` > 0. SUMMARY `run_complete` = 0. Nếu không mở được file khi khởi động, EA không chạy. |

## 7. Bất biến cần kiểm tra

1. Mọi dòng của một file có cùng số trường với header (tính cả hai cột đầu).
2. Mọi dòng có `config_id` đúng bằng tên file và `run_id` đúng bằng tên file.
3. Không có dấu phẩy trong trường giá trị (danh sách dùng `|`).
4. `signal_close_utc_ms` của `SIGNAL` khớp với `LEG`, `SLMOVE`, `POSITION`.
5. Không có dòng `POSITION` mà không có `SIGNAL` tương ứng.
6. `spread_pts` là số nguyên không âm.
7. `tp1_fill` khác `NA` chỉ khi `part_why` = `TP1`. `tp2_fill` khác `NA` chỉ khi `run_why` = `TP2`.
8. `qty_total_tv` = `qty_tp1_tv` + `qty_run_tv` (sai số float nhỏ).
9. `run_complete` = 1 khi và chỉ khi `incomplete_reason` = `NONE`.
10. `RUN_ID` chỉ gồm chữ số.
11. META mỗi dòng đúng hai trường `key,value`.

Script kiểm tra (`tools/parity.py`) nằm trên nhánh `feature/gd0-data-parity` (GD0-DATA-001). Script đó phải được cập nhật theo schema 1.1 trước khi đối chiếu dữ liệu 1.1 (xem mục 8).

## 8. Thay đổi so với 1.0 (gửi Data Agent)

| KIND | Thay đổi |
|---|---|
| META | `tick_size` → `mt5_tick_size`; `point` → `mt5_point`; `digits` → `mt5_digits`; `volume_step` → `mt5_volume_step`; `contract_size` → `mt5_contract_size`; `lot_step_used` → `tv_qty_step`; `entry_extension_on/max` → `use_ext/ext_max`. Thêm: `run_id_source`, các key `tv_*`, `mt5_volume_min/max`, key warmup, `start_state_*`, `parity_claim`, toàn bộ cấu hình. |
| SIGNAL | `lots_total/tp1/run` → `qty_total_tv/qty_tp1_tv/qty_run_tv`; `risk_cash` → `risk_cash_tv`; thêm `budget_tv`, `unit_risk_tv`, `mt5_size_check`. |
| LEG | Thêm `expected_level`, `fill_kind`. `fill` là giá thoát thực tế. |
| POSITION | Thêm `tp1_post_fill`, `tp2_post_fill`. `tp1_fill`/`tp2_fill` chỉ có giá khi TP khớp (xem 5.7). `pnl_usd` → `pnl_tv`; `equity_paper` → `equity_tv`. |
| SIZE_REJECT | `lots` → `qty_tv`; `budget_usd` → `budget_tv`; thêm `reason`. |
| SUMMARY | `net_usd` → `net_tv`; `paper_equity` → `equity_tv`; thêm `end_state`, `stop_reason`, khoảng dữ liệu, bộ đếm mất nến, `write_errors`, `run_complete`, `incomplete_reason`. |

Lưu ý với dữ liệu 1.0:
- `tp1_fill`/`tp2_fill` của 1.0 ghi giá khớp bất kể lý do thoát, nên **không dùng được** để đánh giá khớp TP.
- Sizing 1.0 dùng MT5 spec và `equity_paper` theo USD. Dữ liệu 1.0 **không đối chiếu được** với Pine.
