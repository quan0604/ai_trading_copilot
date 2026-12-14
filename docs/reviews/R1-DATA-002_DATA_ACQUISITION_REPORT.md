# R1-DATA-002 — Báo cáo thu thập & kiểm định dữ liệu R1

- **Task:** `R1-DATA-002` (`R1-DO-006`)
- **Nhánh nghiên cứu:** `research/r1-xauusd-quant-to-bot` (base `d0c3cc656faedea86fc273b7fbf2fbabe3e74936`)
- **Ngày lập:** 2026-12-14 (Asia/Ho_Chi_Minh)
- **Data Readiness Verdict:** **`DATA_PARTIAL`** *(Chưa mở `R1-DEV-ENGINE-001`)*

---

## 1. Kết quả kết nối MT5 Demo & Availability Probe (Read-only)

- **Terminal:** `MetaTrader 5` Build `6380`, `connected=True`, `maxbars=100000`.
- **Account Guard:** `trade_mode=0` (`DEMO`), `server=OANDA_Global-Demo-1`, `company=OANDA Global Markets Limited`, `currency=USD`.
- **Symbol `XAUUSD.sml`:** `digits=3`, `point=0.001`, `contract_size=100.0`, `volume_min=0.001`, `volume_step=0.001`, `volume_max=30.0`, `stops_level=35`, `calc_mode=0`, `swap_long=-6.51`, `swap_short=2.98`.
- **Availability Probe (`2024-07` .. `2026-12`):**
  - `D1` (`copy_rates_from_pos`): Truy xuất được `500` nến về tới `2025-01-08`.
  - `M1`: Bị giới hạn bởi `terminal_info().maxbars == 100000`, dữ liệu cache cục bộ chỉ lùi tới `2026-09-02T14:20:00` (server time). Mọi truy vấn `copy_rates_from` về `2024-07`, `2024-10`, `2025-01`, `2025-06`, `2025-12` đều chỉ trả về mốc `2026-09-02T14:20:00`.
  - `Real Ticks`: `copy_ticks_from` hoạt động cho dữ liệu live gần nhất (`100` ticks, `(1, 'Success')`), nhưng `copy_ticks_range` / `copy_ticks_from` cho lịch sử 2024–2025 (và `copy_ticks_range` lịch sử 2026 chưa cache) trả về `(-1, 'Terminal: Call failed')` sau timeout đồng bộ.
  - **Kết luận nguyên nhân:** Terminal MT5 của PO hiện đặt `Max bars in chart = 100,000` và chưa tải lịch sử Tick/M1 2024–2025 (không được phép tự ý đổi cấu hình MT5 theo `AGENTS.md`).

---

## 2. Công cụ, Timestamp Authority, Calendar & Tests đã hoàn thiện

1. **Exporter (`tools/r1_mt5_data_export.py`):**
   - Read-only Demo-only guard (`trade_mode == 0`, `OANDA_Global-Demo-1`, `OANDA Global Markets Limited`).
   - Chunking theo ngày UTC nửa mở `[start, end)`, streaming bounded-memory, retry hữu hạn, kiểm tra dung lượng đĩa, resume theo `manifest.json` + SHA-256, cấm ghi đè partition `VERIFIED`.
   - Bảo toàn toàn bộ tick trùng millisecond bằng `seq_idx` (không deduplicate theo timestamp).
   - Quy đổi `GD0_TZ_NY_CLOSE` (`UTC+2` / `UTC+3` US DST, xử lý fold tháng 11), lưu cả `raw_ts_ms` và `utc_ts_ms` (không double-offset).
2. **Validator (`tools/r1_data_validator.py`):**
   - Kiểm tra SHA-256 manifest, quote validity (`bid/ask > 0`, `ask >= bid`), monotonic `(utc_ts_ms, seq_idx)`, warm-up (`>= 100 D1 17:00 America/New_York`, `>= 200 M15`), DEV coverage theo tháng/ngày/giờ, cửa sổ H1/H2/20:00Z, và thẩm quyền lịch kinh tế.
3. **MQL5 Calendar Exporter (`tools/mql5/R1_ExportEconomicCalendar.mq5`):**
   - Kiểm tra `ACCOUNT_TRADE_MODE_DEMO` & `OANDA_Global-Demo-1`, xuất toàn bộ sự kiện USD qua `CalendarValueHistory()` cho `[2024-12-01, 2026-01-05)` kèm `event_id`, `occurrence_id`, `importance`, `raw_ts_server`, `utc_ts`, `time_mode`, `provenance`.
4. **Automated Tests (`tests/test_r1_data_export.py`):**
   - `6/6` tests PASS (`pytest`).
5. **Independent Code Review:**
   - Hoàn tất rà soát độc lập: **NO BLOCKING FINDINGS**; các điểm non-blocking (encoding CSV calendar, exact integer `utc_iso`, kiểm tra bounds khi resume, kiểm tra server trong MQL5) đã được xử lý trước commit.

---

## 3. Thao tác PO còn cần thiết để chuyển sang `DATA_READY_*`

1. Trong MT5 Terminal (`OANDA_Global-Demo-1`): mở `Tools -> Options -> Charts -> Max bars in chart` đặt `Unlimited` (khởi động lại MT5 nếu cần), sau đó vào `View -> Symbols -> XAUUSD.sml -> Ticks` (và `Bars` M1) tải/kiểm tra dữ liệu `[2024-07-01, 2026-01-01)` (và `2026-01..2026-10` nếu cần M1 fallback).
2. Chạy exporter trên máy PO:
   - `python tools/r1_mt5_data_export.py --mode ticks --start-utc 2024-07-01T00:00:00Z --end-utc 2026-01-01T00:00:00Z --out-dir data/mt5/r1_dev_2025`
   - (Nếu OANDA Demo không cấp real ticks 2024–2025, chạy `--mode m1` thay thế và xuất ticks `2026-01..2026-10` cho bảng spread).
3. Compile & chạy `tools/mql5/R1_ExportEconomicCalendar.mq5` trong MetaEditor/MT5 Demo để xuất `Common\Files\R1_CALENDAR_USD_2025.csv`, copy về `data/mt5/r1_dev_2025/R1_CALENDAR_USD_2025.csv`.
4. Chạy `python tools/r1_data_validator.py --data-dir data/mt5/r1_dev_2025 --mode ticks --calendar-csv data/mt5/r1_dev_2025/R1_CALENDAR_USD_2025.csv` và gửi lại `manifest.json` + output kiểm định cho Tech Lead nghiệm thu cổng Data Readiness.
