# R1-COST-001 — Historical Cost & Contract Authority

**Ủy quyền:** `R1-DO-027` · **Pha:** `P02` · **Ưu tiên:** `P0`  
**Trạng thái:** `BLOCKED_DATA_AUTHORITY`  
**Ngày kiểm tra:** 2026-12-15 (UTC)  
**Repository:** `quan0604/ai_trading_copilot` · **Branch:** `research/r1-xauusd-quant-to-bot`  
**Base HEAD:** `5c72c9d8beb8092f91c306b36810a62da85c8e0f`  
**Environment:** Codex Cloud / Linux (`Python 3.12.16`, `pytest 9.2.0`)

## Kết luận

Không tìm được nguồn chính thức hoặc archive công khai nào của **OANDA Global Markets Limited** xác minh đầy đủ **commission, fee, swap** và **MT5 contract specification** có hiệu lực trong năm **2025** (`[2025-01-01T00:00:00Z, 2026-01-01T00:00:00Z)`) cho symbol **`XAUUSD.sml`** trên server **`OANDA_Global-Demo-1`** (tài khoản `USD`).

Theo giới hạn nhiệm vụ, **không** dùng thông số hiện tại (năm 2026) để suy diễn cho năm 2025, **không** mặc định chi phí bằng `0`, **không** tạo authority giả và **không** tự cấp phép M1 fallback. Hai hồ sơ [R1_HISTORICAL_COST_AUTHORITY.json](R1_HISTORICAL_COST_AUTHORITY.json) và [R1_SYMBOL_SPEC_AUTHORITY.json](R1_SYMBOL_SPEC_AUTHORITY.json) được lập ở trạng thái `DRAFT/BLOCKED` (`BLOCKED_DATA_AUTHORITY`).

## Đối chiếu danh tính và validator contract

Kiểm tra đối chiếu với `tools/r1_mt5_data_export.py` và `tools/r1_data_validator.py`:

| Trường / Contract | Giá trị yêu cầu | Trạng thái 2025 | Ghi chú |
|---|---|---|---|
| Broker (`EXPECTED_COMPANY`) | `OANDA Global Markets Limited` | Xác nhận thực thể pháp lý BVI FSC (`SIBA/L/20/1130`) | Công bố trên `oanda.com/bvi-en/` |
| Server (`EXPECTED_SERVER`) | `OANDA_Global-Demo-1` | Xác nhận trên Demo probe 2026 | Chưa có log/archive 2025 |
| Symbol (`EXPECTED_SYMBOL`) | `XAUUSD.sml` | Chưa có spec archive 2025 | Trang web chỉ nêu CFD `Gold` chung |
| Currency (`EXPECTED_CURRENCY`) | `USD` | Xác nhận trên Demo probe 2026 | Chưa có statement/spec 2025 |
| Effective period | `[2025-01-01T00:00:00Z, 2026-01-01T00:00:00Z)` | **BLOCKED** | Không có tài liệu công khai khóa hiệu lực năm 2025 |
| `symbol_spec_authority` | `digits=3`, `point=0.001`, `contract_size=100.0`, `volume_min=0.001`, `volume_step=0.001`, `stops_level=35`, `calc_mode=0` | **BLOCKED** | Thông số probe 2026 khớp 7 giá trị này nhưng không được suy diễn cho 2025 |
| `cost_authority` | `commission_usd`, `fee_usd`, `swap_long`, `swap_short` + `evidence_path` + `sha256` | **BLOCKED** | Thiếu bằng chứng 2025 trên `OANDA_Global-Demo-1` |
| `m1_spread_ok` (chế độ `m1`) | Bảng spread `2026-01..2026-10`, mỗi giờ `(0..21, 23)` có `>= 30` mẫu bid/ask + `source_sequence` + hash trong registry DO | **BLOCKED** | Chưa cấp phép M1; bảng `11/2026` hiện có không hợp lệ |

## Nguồn chính thức OANDA Global Markets đã khảo sát

| Nguồn | Nội dung thu được | Giới hạn đối với R1 2025 |
|---|---|---|
| [Our Pricing](https://www.oanda.com/bvi-en/cfds/our-pricing/) | Mô tả 2 mô hình giá: `Spread-only` (commission gộp trong spread) và `Commission + core spread pricing`. | Không công bố bảng commission/fee lịch sử năm 2025 cho tài khoản Demo `OANDA_Global-Demo-1` hay `XAUUSD.sml`. |
| [Our Charges](https://www.oanda.com/bvi-en/cfds/our-charges/) | Phí nạp/rút (wire `$20`), phí không hoạt động (`$20/tháng` sau 12 tháng), rollover tại `5pm ET`. | Không có lịch sử commission/swap theo mã giao dịch năm 2025. |
| [Financing Costs](https://www.oanda.com/bvi-en/cfds/financing-costs/) | Công thức `size * funding_rate / DAYS` (`DAYS = 365` cho MT5), thanh toán T+2 (triple swap vào thứ Tư), cắt ngày `5pm ET`; có widget lịch sử 2020–2029 cho `Gold` (10 units). | Widget JS tương tác hiển thị `Gold` chung (10 units), không xuất được `swap_long`/`swap_short` lịch sử có chứng thực cho `XAUUSD.sml` trên `OANDA_Global-Demo-1` năm 2025. |
| [MT5 Platform](https://www.oanda.com/bvi-en/cfds/platforms/metatrader-5/), [Trade Gold](https://www.oanda.com/bvi-en/cfds/instruments/xau-usd/), [MT5 Order Guide](https://www.oanda.com/bvi-en/skills-and-insights/education/platforms-and-tools/metatrader5/mastering-mt5-optimal-order-placement-strategies/) | Bài viết hướng dẫn MT5 (03/2024) ghi nhận 1 lot Gold = 100 units. | Không có bảng MT5 specification (`digits`, `point`, `volume_min`, `volume_step`, `stops_level`, `calc_mode`) theo từng năm cho `XAUUSD.sml`. |
| [Legal Hub](https://www.oanda.com/bvi-en/legal/) | Terms of Business và chính sách pháp lý của OANDA Global Markets Ltd (`SIBA/L/20/1130`). | Không chứa archive thông số kỹ thuật hay biểu phí MT5 năm 2025. |

## Tham chiếu 2026 hiện có trong repo (không dùng cho 2025)

- `docs/reviews/R1_DATA_PROBE_SUMMARY.json` (2026-12-15, SHA-256 `3a5a11aee143810267b52ba816f9d8790b30eadd489b1dcf2ec41de7152e7d8f`): ghi nhận thông số hiện tại trên `OANDA_Global-Demo-1` (`digits=3`, `point=0.001`, `trade_contract_size=100.0`, `volume_min=0.001`, `volume_step=0.001`, `volume_max=30.0`, `trade_stops_level=35`, `trade_calc_mode=0`).
- `docs/research/R1_SYMBOL_SPECIFICATION.md` & `docs/research/R1_COST_MODEL_MANIFEST.md` (2026-12-14): ghi nhận `commission=0`, `fee=0` trên `3,536` deals GD1 (2026) và probe `swap_long=-6.51`, `swap_short=2.98` (lệnh intraday đóng `<= 20:00 UTC` trước `17:00 America/New_York`). Tất cả các số liệu này **chỉ là tham chiếu 2026**, bị cấm suy diễn cho năm 2025.

## Khảo sát khả năng thu thập nguồn spread 01–10/2026 (nếu M1 fallback)

1. **Dữ liệu hiện có trong repo không đạt contract:** Bảng spread trong `docs/research/R1_COST_MODEL_MANIFEST.md` (`EMA920_v11_spreaddiag`) chỉ phủ `2026-11-01..2026-11-27` (24 ngày tháng 11/2026), là bảng tổng hợp M5 chứ không phải raw bid/ask kèm `source_sequence`, nên bị `_verify_spread_measurements` từ chối (sai kỳ `2026-01..2026-10`, thiếu 10 tháng `1..10/2026`).
2. **Nguồn bên thứ ba miễn phí:** Không đại diện cho `OANDA_Global-Demo-1` / `XAUUSD.sml`, không thể dùng trực tiếp nếu không có quyết định ngoại lệ của DO.
3. **Khả năng thu thập miễn phí từ MT5 Demo của PO:** Trong `R1_DATA_PROBE_SUMMARY.json` đã thấy M1 bar tại `2026-09-03T08:34:00Z`, nhưng chưa probe tick `01–10/2026`. Nếu server `OANDA_Global-Demo-1` còn lưu tick cho `01–10/2026`, PO có thể chạy probe/export chỉ đọc trên Windows để lấy tối thiểu `>= 30` mẫu bid/ask cho mỗi giờ UTC `(0..21, 23)` rải đều cả 10 tháng `1..10/2026`.
4. **Quyền M1 fallback:** Hiện vẫn bị khóa; `REPO_APPROVED_M1_DECISION_SHA256S` và `REPO_APPROVED_SPREAD_SOURCE_SHA256S` trong `tools/r1_data_validator.py` đều rỗng.

## Kiểm thử và xác minh validator contract

Bằng chứng chi tiết lưu tại [R1_COST_TEST_EVIDENCE.json](R1_COST_TEST_EVIDENCE.json):

- `python3 -m py_compile tools/r1_data_validator.py tools/r1_mt5_data_export.py` → `exit 0` (`PASS`).
- `pytest -q tests/test_r1_data_export.py` (Python `3.12.16`, pytest `9.2.0`, không cần cài thêm package) → `66 passed in 119.41s (0:01:59)` (`PASS`).
- Kiểm tra trực tiếp `_verify_symbol_spec_authority` và `_verify_cost_authority` với 2 file `DRAFT/BLOCKED`: validator từ chối đúng theo thiết kế (9 lỗi với `symbol_spec`, 7 lỗi với `cost_ticks`, 11 lỗi với `cost_m1`), không bypass validator.
- Không chạy DEV, HOLDOUT, backtest hoặc MT5 runtime.

## Toàn vẹn baseline

| File | SHA-256 |
|---|---|
| `baseline/pine/03_EMA_9_20_Cross_Pro_v3.1.pine` | `c8401236b913d483e2679917b2c3154f10a85f600cc77deed1d4dce11922f6f4` |
| `baseline/mql5/04_EMA920_Pro_v31_Bot_v1.0.mq5` | `55612334122e982e21f741cd071c7ccbbb5f9994b79ff90eb064031bd43bba07` |
| `configs/02_CONFIG_PRESETS.json` | `146face21a1d5c827f07035846c5e2a7ff1fe9cbae7c838fd7a76c73cd640f5e` |
| `docs/research/R1_PREREGISTRATION.md` | `45f1b637866fd88531ba9ec6fdbbb14fff6b19c407a8cd451c82898ee6634687` |

## PO_ACTION_REQUIRED

MT5 Terminal/MetaEditor trên Windows không có trong Codex Cloud Linux. Để mở blocker `BLOCKED_DATA_AUTHORITY`, PO cần thực hiện trên máy Windows (chỉ đọc trên đúng tài khoản Demo `OANDA_Global-Demo-1`, không gửi credentials, số tài khoản hoặc đường dẫn cá nhân):

1. **Bằng chứng Contract Spec 2025 (`XAUUSD.sml`):** Cung cấp log/báo cáo Strategy Tester hoặc tài liệu/xác nhận từ OANDA Global Markets chứng minh các thông số `digits`, `point`, `contract_size`, `volume_min`, `volume_step`, `stops_level`, `calc_mode` có hiệu lực trong `[2025-01-01T00:00:00Z, 2026-01-01T00:00:00Z)` kèm SHA-256.
2. **Bằng chứng Cost 2025 (`commission`, `fee`, `swap`):** Cung cấp lịch sử deal/statement 2025 (đã ẩn danh) hoặc biểu phí/swap chính thức năm 2025 cho `XAUUSD.sml` trên `OANDA_Global-Demo-1` kèm SHA-256.
3. **Nếu DO xem xét M1 fallback:** Chạy probe/export chỉ đọc trên MT5 Windows cho `XAUUSD.sml` giai đoạn `2026-01-01..2026-10-31` để kiểm tra khả năng lấy đủ `>= 30` tick bid/ask cho mỗi giờ UTC `(0..21, 23)` trên cả 10 tháng `1..10/2026`, rồi trình DO phê duyệt vào registry.
