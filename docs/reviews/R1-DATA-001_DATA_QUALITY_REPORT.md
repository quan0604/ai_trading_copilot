# R1-DATA-001 — Báo cáo kiểm định chất lượng dữ liệu (Data Quality Audit)

- **Task:** `R1-DATA-001` (`R1-DO-004`)
- **Ngày lập:** 2026-12-13 (Asia/Ho_Chi_Minh)
- **Verdict tổng thể:** **`DATA_PARTIAL`**

---

## 1. Tóm tắt kiểm định 4 trụ cột

| Hạng mục | Kết quả hiện tại | Chi tiết quan sát |
|---|---|---|
| **1. Coverage DEV 2025 (`[2025-01-01Z, 2026-01-01Z)`)** | **MISSING (0/12 tháng)** | Không có file tick hoặc M1 năm 2025 trong `data/` hoặc `Common\Files\`. Chưa thể tính coverage theo ngày/tháng, cửa sổ H1/H2 hay `20:00 UTC` trên dữ liệu 2025. |
| **2. Warm-up (`2024-H2`, `>= 100 D1`, `>= 200 M15`)** | **MISSING** | Không có file lịch sử 2024 trước `2025-01-01T00:00:00Z`. |
| **3. Integrity & Bar Construction** | **PENDING_EXPORT** | Quy tắc kiểm định đã chốt (parse UTC, thứ tự monotonic, duplicate, negative spread, Bid/Ask thiếu, outage vs ngày nghỉ, M1/M5/M15/D1 `17:00 NY`, phiên Chủ nhật, early close). Chưa chạy được do thiếu file nguồn 2025. |
| **4. Spread 2026 & Symbol Spec** | **PARTIAL** | `XAUUSD.sml` spec đã xác minh đầy đủ (`GD0_*_SPEC.csv`). `spreaddiag` 2026 hiện có `24` ngày (`2026-11-01`..`2026-11-27`); giờ `H22` có `0` bar (nghỉ rollover), `H00..H20` đủ `216–240` bar M5/giờ nhưng chỉ đại diện tháng 11/2026. |

---

## 2. Phân tích dữ liệu Spread 2026 hiện có (`EMA920_v11_spreaddiag_V31-A-20261127_2026110100000003.csv`)

Kiểm tra trực tiếp file `spreaddiag` (chỉ trích xuất phân phối spread theo giờ UTC, **không** chạy backtest hay đánh giá hiệu suất H1/H2):
- **Phạm vi:** `24` ngày dương lịch (`2026-11-01` đến `2026-11-27`).
- **Giờ `H00`..`H20` UTC (phủ toàn bộ H1 `[00:00Z, 20:00Z]` và H2 `[07:00Z, 20:00Z]`):** mỗi giờ có `216–240` nến M5 hợp lệ (`tick_valid_n > 0`). Median spread dao động từ **`300` pts (`$0.300`)** lúc `11:00 UTC` đến **`445` pts (`$0.445`)** lúc `01:00 UTC`; nhân hệ số `1.25` tương ứng **`$0.375` – `$0.556`**.
- **Giờ `H22` UTC:** `0` nến (`MISSING` — trùng giờ nghỉ bảo trì hàng ngày của OANDA `XAUUSD.sml`). Không ảnh hưởng cửa sổ H1/H2 (`<= 20:00 UTC`).
- **Hạn chế:** Vì `spreaddiag` chỉ phủ 24 ngày tháng 11/2026 (chưa phủ `01–10/2026`), nếu dữ liệu 2025 buộc phải dùng **M1 fallback**, cần xuất thêm bảng spread theo giờ từ tick `01–10/2026` để bảo đảm tính đại diện cả năm theo `R1-AMB-005` (hoặc ưu tiên xuất trực tiếp **2025 real ticks** để không cần M1 fallback).

---

## 3. Kết luận và điều kiện mở `R1-DEV-ENGINE-001`

Chưa đạt điều kiện mở `R1-DEV-ENGINE-001`. Cần PO thực hiện checklist xuất dữ liệu 2025 (+ warm-up 2024) và lịch tin 2025 trên MT5 Demo `OANDA_Global-Demo-1`, sau đó chạy lại bộ kiểm định Coverage, Integrity và Bar Construction.
