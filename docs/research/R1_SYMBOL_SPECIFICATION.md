# R1_SYMBOL_SPECIFICATION — Đặc tả Symbol XAUUSD.sml

- **Task:** `R1-DATA-002` (`R1-DO-006`, kế thừa `R1-DATA-001`)
- **Ngày cập nhật:** 2026-12-14 (Asia/Ho_Chi_Minh)
- **Nguồn xác minh trực tiếp:**
  - Probe read-only trực tiếp `OANDA_Global-Demo-1` ngày 2026-12-14 (MT5 Build `6380`, `trade_mode=0` DEMO, `maxbars=100000`, `swap_long=-6.51`, `swap_short=2.98`)
  - `Common\Files\GD0_FEED_XAUUSD_sml_2026120108592301_SPEC.csv`
  - `Common\Files\GD0_RETRY_SPEC_2026120201.csv`
  - `docs/gates/GD1_POSTMORTEM.md` §2

---

## 1. Bảng thông số kỹ thuật đã xác minh (`OANDA_Global-Demo-1`)

| Thuộc tính | Giá trị xác minh | Ghi chú |
|---|---|---|
| **Broker / Server** | `OANDA Global Markets Limited` / `OANDA_Global-Demo-1` | Tài khoản `DEMO` |
| **Symbol** | `XAUUSD.sml` | `Standard\Bullion\Bullion.sml\XAUUSD.sml` |
| **Base / Profit / Account Ccy** | `XAU` / `USD` / `USD` | Trùng tiền tệ tài khoản `2,500 USD` |
| **Digits / Point / Tick Size** | `3` / `0.001` / `0.001` | 1 point = `$0.001` |
| **Contract Size** | `100` oz/lot | `Tick Value = $0.10` / point / 1.00 lot (khi `USD`) |
| **Volume Min / Step / Max** | `0.001` / `0.001` / `30.000` lots | Làm tròn xuống theo bước `0.001` |
| **Stops Level** | `35` points (`$0.035`) | Khoảng cách tối thiểu Entry–SL/TP khi đặt/sửa lệnh |
| **Trade Calc Mode** | `0` (`SYMBOL_CALC_MODE_FOREX`) | Khớp công thức `vol * dist * contract_size` |
| **Server TZ Rule** | `GD0_TZ_NY_CLOSE` (`UTC+2` / `UTC+3` US DST) | US DST: 2nd Sun Mar `07:00Z` → 1st Sun Nov `06:00Z` |
| **Trading Sessions** | `24/5` nghỉ rollover quanh `22:00 UTC` | Quan sát `H22 = 0` bar trong `spreaddiag` |
| **Commission / Fee (2026)** | `0 USD` / `0 USD` | Quan sát trên `3,536` deal GĐ1 (`GD1_POSTMORTEM.md` §2) |
| **Swap (intraday <= 20:00Z)** | `0 USD` | Lệnh đóng trước rollover; vẫn đối soát nếu giữ qua đêm |

---

## 2. Phân biệt thông số hiện hành vs lịch sử 2025 & Kiểm tra Sizing

- **Giới hạn lịch sử:** Thông số trên được trích xuất từ `OANDA_Global-Demo-1` ở giai đoạn **2026**. Giá trị `stops_level = 35`, `volume_min = 0.001`, và `commission = 0` trong năm **2025** hiện chưa có log Tester 2025 trực tiếp (tạm giả định không đổi theo cùng tài khoản Demo OANDA và sẽ xác nhận lại khi PO chạy/xuất từ MT5).
- **Đối chiếu công thức Sizing (`OrderCalcProfit` equivalent — fixture không gửi lệnh):**
  - Với `equity = 2,500 USD`, `risk = 0.5%` → `budget = 12.50 USD`.
  - Ví dụ kiểm chuẩn: `Entry = 2650.500`, `SL = 2645.000` (`dist = 5.500 USD >= 0.035 USD`), `loss_per_lot = 5.500 * 100 = 550.00 USD/lot` → `lot_raw = 12.50 / 550.00 = 0.022727` → làm tròn xuống bước `0.001` = **`0.022` lot** (`planned_risk = 12.10 USD <= 12.50 USD`).
