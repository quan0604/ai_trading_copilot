# R1_DATA_MANIFEST — Hồ sơ dữ liệu nghiên cứu R1

- **Dataset ID:** `R1-DEV-XAUUSD-SML-2025` (kèm warm-up `2024-H2`)
- **Task:** `R1-DATA-002` (`R1-DO-006`, kế thừa `R1-DATA-001`)
- **Ngày cập nhật:** 2026-12-14 (Asia/Ho_Chi_Minh)
- **Data Readiness Verdict:** **`DATA_PARTIAL`** *(Đã xác minh kết nối MT5 Demo read-only và hoàn thiện pipeline/tests; thiếu dữ liệu 2024-H2/2025 do terminal `maxbars=100000` & chưa đồng bộ lịch sử/tick trên máy PO)*

---

## 1. Nguồn, phạm vi thời gian và ranh giới

| Hạng mục | Giá trị | Trạng thái |
|---|---|---|
| **Broker / Server** | `OANDA Global Markets Limited` / `OANDA_Global-Demo-1` (DEMO) | Đã xác minh qua `GD0_RETRY_SPEC_2026120201.csv` |
| **Symbol thực tế** | `XAUUSD.sml` (`Standard\Bullion\Bullion.sml\XAUUSD.sml`) | Đã xác minh qua `GD0_*_SPEC.csv` |
| **Cửa sổ DEV bắt buộc** | `[2025-01-01T00:00:00Z, 2026-01-01T00:00:00Z)` | Chờ PO xuất từ MT5 |
| **Warm-up bắt buộc** | `>= 100` nến D1 (`17:00 America/New_York`) và `>= 200` nến M15 đóng trước `2025-01-01T00:00:00Z` (khuyến nghị xuất từ `2024-07-01T00:00:00Z`) | Chờ PO xuất từ MT5 |
| **Timestamp mapping** | `GD0_TZ_NY_CLOSE`: `server = UTC+3` khi US DST có hiệu lực (2nd Sun Mar `07:00Z` → 1st Sun Nov `06:00Z`), ngược lại `UTC+2` | Đã xác minh quy tắc trong `GD0_RETRY_SPEC_2026120201.csv` |
| **Vị trí lưu dữ liệu thô** | `data/mt5/` (ngoài Git) và `%APPDATA%\MetaQuotes\Terminal\Common\Files\` | Chưa có file 2025 |

---

## 2. Kiểm kê tài sản dữ liệu & công cụ hiện có

| Thành phần | Vị trí / Ref | Dung lượng / Phạm vi | Trạng thái cho R1 DEV |
|---|---|---|---|
| **Tick check & spec 2026** | `Common\Files\GD0_FEED_XAUUSD_sml_2026120108592301_SPEC.csv`, `GD0_RETRY_SPEC_2026120201.csv` | `1,127 B` & `1,766 B`; `2026-01-01` → `2026-11-28Z` | Chỉ dùng tham chiếu broker/spec; **không** chứa dữ liệu 2025. |
| **Spread diag 11/2026** | `Common\Files\EMA920_v11_spreaddiag_V31-*.csv` | `636,998 B` × 3 + `604,346 B`; `2026-11-01` → `2026-11-27` (`24` ngày) | Chỉ phủ 24 ngày tháng 11/2026; chưa đủ đại diện cả năm 2026 nếu cần M1 fallback. |
| **GĐ1 Deals/Orders 2026** | `Common\Files\GD1_DEALS_*.csv`, `GD1_ORDERS_*.csv` | `01–10/2026` & `11/2026` | Chỉ dùng tham chiếu chi phí GĐ1 (`commission=0, fee=0`); **không** dùng đánh giá H1/H2. |
| **Bộ công cụ GĐ0/GĐ1** | Worktree `b433394` (`tools/tick_inventory.py`, `tools/feed_inspector.py`, `tools/spread_diag_join.py`, `tools/parity.py`) | Đã kiểm thử GĐ0/GĐ1 | Sẵn sàng tái sử dụng khi nhận file xuất 2025. |
| **Real ticks / M1 2025 + Warm-up 2024** | Chưa có | Cần `[2024-07-01Z, 2026-01-01Z)` | **THIẾU — Cần PO xuất trên MT5.** |
| **Lịch kinh tế USD 2025** | Chưa có | Cần `[2025-01-01Z, 2026-01-01Z)` | **THIẾU — Cần PO xuất từ MT5 Calendar hoặc snapshot miễn phí.** |

---

## 3. Schema dự kiến, biến đổi và giới hạn đã biết

- **Schema tick chuẩn (`R1-DEV-XAUUSD-SML-2025`):** `utc_ts_ms`, `bid`, `ask`, `flags`, `volume`, `seq_idx` (nguồn MT5 `CopyTicksRange(COPY_TICKS_ALL)` đã quy đổi về UTC).
- **Schema bar tái lập:** M1, M5 (cho H1 Asian Range `[00:00Z, LO_utc)`), M15 (cho H2 `07:00–16:45Z`), D1 (`17:00 America/New_York`).
- **Biến đổi cho phép:** Chỉ quy đổi `t_server → t_utc` theo `GD0_TZ_NY_CLOSE`; cấm forward-fill giá qua outage; cấm tự ý xóa outlier giá/spread.
- **Giới hạn đã biết:** Dữ liệu tick/M1 năm 2025 chưa tồn tại trên ổ đĩa local; SHA-256 dữ liệu thô sẽ được cập nhật ngay khi PO bàn giao file xuất.
