# R1_CALENDAR_MANIFEST — Hồ sơ thẩm quyền lịch kinh tế R1

- **Task:** `R1-DATA-002` (`R1-DO-006`, kế thừa `R1-DATA-001`)
- **Ngày cập nhật:** 2026-12-14 (Asia/Ho_Chi_Minh)
- **Trạng thái hiện tại:** **`BLOCKED_DATA_AUTHORITY`** *(Đã chuẩn bị script `tools/mql5/R1_ExportEconomicCalendar.mq5`; chờ PO compile & chạy trong MT5 Demo để xuất `Common\Files\R1_CALENDAR_USD_2025.csv` và xác minh point-in-time authority)*
- **Quyết định áp dụng:** `R1-AMB-012`, `R1-AMB-015`

---

## 1. Kiểm kê hiện trạng

- `Common\Files\copilot_calendar.csv`: **không tồn tại** (`False`).
- `data/`: **không có** file lịch kinh tế lịch sử năm 2025.
- **Kết luận:** Chưa có nguồn lịch kinh tế miễn phí cho `[2025-01-01T00:00:00Z, 2026-01-01T00:00:00Z)`. Theo `R1-AMB-012`, không được âm thầm bỏ bộ lọc tin đỏ hoặc mua API khi chưa có PO duyệt.

---

## 2. Yêu cầu bắt buộc khi PO xuất / cung cấp lịch 2025

- **Nguồn chính miễn phí đề xuất:** **MQL5 Economic Calendar** tích hợp sẵn trong terminal MT5 của PO (qua `CalendarValueHistory()` cho `2025-01-01..2026-01-01`) — miễn phí, có `event_id`, `currency`, `importance`, `time` cố định.
- **Schema tối thiểu cần có:** `event_id`, `currency` (lọc `USD`), `impact_level` / `importance` (lọc `HIGH` / "Red" theo taxonomy cố định), `event_name`, `scheduled_utc`, `source_timezone`, `point_in_time_note` (xác nhận không sửa giờ hồi tố).
- **Nghiệm thu khi nhận file:** Băm `SHA-256`, kiểm tra phủ đủ `365` ngày năm 2025 UTC, phân biệt rõ ngày xác minh `0` tin đỏ vs ngày thiếu dữ liệu lịch.
