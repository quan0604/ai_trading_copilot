# R1-DATA-002-R6 — Báo cáo Session & Decision Boundary Correction

- **Task ID:** `R1-DATA-002-R6` (`R1-DO-013`, Phase `P01`, Priority `P0`)
- **Status:** `READY_FOR_REVIEW`
- **Overall Verdict:** **REMEDIATION_COMPLETE_FOR_QA** *(Data Readiness Gate giữ nguyên `DATA_PARTIAL` / `BLOCKED_DATA_AUTHORITY` — không full acquisition, không mở DEV hoặc HOLDOUT)*
- **Workspace:** `C:\ai-trading-copilot-worktrees\r1-prereg-lock`
- **Branch:** `research/r1-xauusd-quant-to-bot`
- **Base HEAD:** `19dd12d68acf06f910e081fa93bc674ebc188399`
- **Implementation SHA (code + tests):** `a359a263ea0ac774dcdd5c57f1aba9ed33c4c01a`

---

## 1. Bảng giải quyết Finding (`R6-F01` .. `R6-F02`)

| Finding | Vấn đề trên Base `19dd12d` | Biện pháp khắc phục (`a359a26`) | Golden Vectors & Regression | Kết quả |
|---|---|---|---|---|
| **R6-F01** | `_expected_d1_m15_buckets` cắt Thứ Hai tại `00:00Z` (bỏ phiên tối Chủ Nhật `18:00 NY`), không loại partial warm-up bar tại biên `2024-07-01`, và chưa hỗ trợ `early_close_times`. | Tính đúng phiên `17:00 America/New_York` theo NY DST (`18:00 NY` Sunday open -> `17:00 NY` Mon; `18:00 NY` prev -> `17:00 NY` Tue–Fri = `92` M15 bars), hỗ trợ `early_close_times`, và đánh dấu `is_partial_boundary=True` để loại partial warm-up bar khỏi `complete_d1_set` / `ATR(D1,14)`. | `test_r6_f01_golden_vectors_ny_dst_sunday_session_early_close_and_partial_exclusion`, `test_f11_positive_controls_full_synthetic_ticks_and_m1` | PASS |
| **R6-F02** | Calendar PIT chỉ kiểm `H1 W=3` (`lo_dt <= c_dt < lo_dt + 3h`) và nửa mở H2 (`< 17:30Z`), bỏ sót `H1 W=4` (`11:00–12:00Z`) và biên đóng `12:00Z` / `17:30Z`. | Mở rộng H1 PIT sang `[lo_dt, lo_dt + 4h]` (phủ đủ lưới `W ∈ {2, 3, 4}` đóng) và H2 closed `±30m` sang `[06:30Z, 17:30Z]` đóng (`<= 17:30Z`). | `test_r6_f02_calendar_pit_h1_w234_and_h2_closed_30min_boundaries` | PASS |

---

## 2. Changed Files & SHA-256

| File | SHA-256 trước (`19dd12d`) | SHA-256 sau (`a359a26`) |
|---|---|---|
| `tools/r1_data_validator.py` | `8cf484315c0b03f46841fb65a5d06913b41e98e00283b15183ff5af2de29d86e` | `373a6c6fc5c945718255b350a655c5533a49b9a31e8d74e9bd9b4b9737067500` |
| `tests/test_r1_data_export.py` | `7a704ff6f36f66448d05c577b4b9efb827c1ff1061d9a698d6fed45227a8b7a6` | `e657177e0b219c630f2e2131f9f0bfb8e875b286881741a14c8fdc0d26b5f16a` |

**Baseline & Preregistration (không đổi):**
- `baseline/pine/03_EMA_9_20_Cross_Pro_v3.1.pine`: `c8401236b913d483e2679917b2c3154f10a85f600cc77deed1d4dce11922f6f4`
- `baseline/mql5/04_EMA920_Pro_v31_Bot_v1.0.mq5`: `55612334122e982e21f741cd071c7ccbbb5f9994b79ff90eb064031bd43bba07`
- `configs/02_CONFIG_PRESETS.json`: `146face21a1d5c827f07035846c5e2a7ff1fe9cbae7c838fd7a76c73cd640f5e`
- `docs/research/R1_PREREGISTRATION.md`: `45f1b637866fd88531ba9ec6fdbbb14fff6b19c407a8cd451c82898ee6634687`

---

## 3. Test Evidence & Remaining Blockers

- **Lệnh kiểm thử:** `python -B -m pytest -q -p no:cacheprovider tests/`
- **Kết quả:** **`65 passed in 119.59s`** (exit code `0`; chỉ có cảnh báo `atexit` `PermissionError` của pytest khi dọn thư mục temp hệ thống trên Windows).
- **Remaining Blockers:**
  1. Dữ liệu MT5 Demo 2024-H2/2025 thực tế và các authority manifest thật chưa được thu thập (giữ `DATA_PARTIAL` / `BLOCKED_DATA_AUTHORITY`).
  2. `R1_ExportEconomicCalendar.mq5` chưa được compile trên MetaEditor / chạy thực tế trên MT5 Demo của PO.
