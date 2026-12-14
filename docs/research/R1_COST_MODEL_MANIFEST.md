# R1_COST_MODEL_MANIFEST — Hồ sơ chi phí thực thi R1

- **Task:** `R1-DATA-002` (`R1-DO-006`, kế thừa `R1-DATA-001`)
- **Ngày cập nhật:** 2026-12-14 (Asia/Ho_Chi_Minh)
- **Quyết định áp dụng:** `R1-AMB-005`, `R1-AMB-006`, `R1-AMB-007`, `R1-AMB-014`
- **Cập nhật probe 2026-12-14 (`OANDA_Global-Demo-1`):** Xác nhận thông số live `swap_long = -6.51`, `swap_short = 2.98` trên `XAUUSD.sml` (lệnh intraday đóng `<= 20:00 UTC` vẫn giữ `swap = 0`). Commission năm 2025 chưa thể mặc định bằng `0` chỉ từ dữ liệu 2026; giữ trạng thái chờ xác nhận cùng bộ dữ liệu 2025. Chưa có đủ raw ticks `01–10/2026` để thay thế bảng spread sơ bộ `11/2026` nếu phải fallback M1.

---

## 1. Hai chế độ chi phí DEV (tách biệt tuyệt đối)

| Thành phần | Chế độ ưu tiên: Real Ticks DEV 2025 | Chế độ dự phòng: M1 Fallback DEV 2025 |
|---|---|---|
| **Giá vào/ra** | Bid/Ask thực tế từ tick broker (`Long entry/Short exit = Ask`, `Short entry/Long exit = Bid`). | Bid OHLC + `Ask = Bid + median_spread_2026[hour_utc] * 1.25`. |
| **Tránh trùng spread** | Không trừ thêm spread mô hình. | Không trừ thêm spread mô hình. |
| **Modeled slippage** | **`0R`** (không cộng slippage mô hình). | **`0.02R`** (`0.02 * Initial_Risk_USD`) cho mỗi lần khớp Stop/Market (TP Limit = `0R`). Không dịch giá fill đồng thời. |
| **Commission & Fee** | Theo lịch sử/biểu phí broker xác minh (`0 USD` quan sát tại OANDA `XAUUSD.sml` Demo GĐ1; kiểm chứng lại cho 2025). | Theo biểu phí broker (`0 USD` nếu xác nhận tương đương OANDA Demo). |
| **Swap** | `0 USD` dự kiến cho lệnh intraday đóng tại `<= 20:00 UTC` (vẫn đối soát trường `swap` nếu phát sinh). | `0 USD` cho lệnh intraday `<= 20:00 UTC`. |

---

## 2. Bảng Spread 2026 hiện có theo giờ UTC (từ `EMA920_v11_spreaddiag` 11/2026 — Sơ bộ)

*Lưu ý: Bảng dưới đây trích từ `24` ngày `2026-11-01..2026-11-27` (`OANDA_Global-Demo-1`, `XAUUSD.sml`, `1 pt = $0.001`). Chỉ mang tính tham chiếu sơ bộ; nếu DEV dùng M1 fallback mà cần đại diện đủ cả năm 2026 thì phải bổ sung mẫu `01–10/2026` theo `R1-AMB-005`.*

| Giờ UTC | Số bar M5 | Median (pts) | P25 (pts) | P75 (pts) | P95 (pts) | Modeled `× 1.25` (USD) |
|---|---:|---:|---:|---:|---:|---:|
| `00` | 240 | 430.0 | 380.0 | 500.0 | 600.0 | $0.5375 |
| `01` | 240 | 445.0 | 390.0 | 500.0 | 680.0 | $0.5563 |
| `02` | 240 | 390.0 | 340.0 | 440.0 | 530.0 | $0.4875 |
| `03` | 240 | 370.0 | 320.0 | 430.0 | 520.0 | $0.4625 |
| `04` | 240 | 340.0 | 310.0 | 410.0 | 470.0 | $0.4250 |
| `05` | 240 | 395.0 | 350.0 | 440.0 | 510.0 | $0.4938 |
| `06` | 240 | 387.5 | 330.0 | 430.0 | 510.0 | $0.4844 |
| `07` | 240 | 350.0 | 310.0 | 390.0 | 450.0 | $0.4375 |
| `08` | 240 | 340.0 | 300.0 | 370.0 | 450.0 | $0.4250 |
| `09` | 240 | 320.0 | 280.0 | 360.0 | 420.0 | $0.4000 |
| `10` | 240 | 310.0 | 280.0 | 350.0 | 410.0 | $0.3875 |
| `11` | 240 | 300.0 | 260.0 | 330.0 | 400.0 | $0.3750 |
| `12` | 240 | 330.0 | 280.0 | 380.0 | 440.0 | $0.4125 |
| `13` | 240 | 350.0 | 320.0 | 410.0 | 520.0 | $0.4375 |
| `14` | 240 | 350.0 | 320.0 | 410.0 | 510.0 | $0.4375 |
| `15` | 240 | 360.0 | 320.0 | 400.0 | 490.0 | $0.4500 |
| `16` | 240 | 340.0 | 300.0 | 380.0 | 470.0 | $0.4250 |
| `17` | 240 | 315.0 | 280.0 | 350.0 | 450.0 | $0.3938 |
| `18` | 240 | 310.0 | 260.0 | 360.0 | 510.0 | $0.3875 |
| `19` | 230 | 320.0 | 280.0 | 370.0 | 480.0 | $0.4000 |
| `20` | 216 | 335.0 | 290.0 | 390.0 | 460.0 | $0.4188 |
| `21` | 216 | 360.0 | 310.0 | 440.0 | 520.0 | $0.4500 |
| `22` | 0 | MISSING | - | - | - | `SPREAD_DATA_INSUFFICIENT` (nghỉ rollover) |
| `23` | 220 | 475.0 | 420.0 | 550.0 | 690.0 | $0.5938 |
