# R1-DATA-002-R1 — Báo cáo Remediation Pipeline Dữ liệu

- **Task ID:** `R1-DATA-002-R1` (`R1-DO-007` / `R1-DO-008`, Phase `P01`, Priority `P0`)
- **Status:** `READY_FOR_REVIEW`
- **Overall Verdict:** **REMEDIATION_COMPLETE_FOR_QA** *(Data Readiness Gate giữ nguyên `DATA_PARTIAL` / `BLOCKED_DATA_AUTHORITY` — chưa thu thập full history, chưa mở `R1-DEV-ENGINE-001`)*
- **Workspace:** `C:\ai-trading-copilot-worktrees\r1-prereg-lock`
- **Branch:** `research/r1-xauusd-quant-to-bot`
- **Base HEAD:** `3b6e962f809cf2669a9d137dea5d9bfcd8ec6a26`
- **Implementation Head (code + tests):** `f2f369ceaba2bdaf7ffb0fb8cf39c20b12a79afc`

---

## 1. Bảng đối chiếu Finding → Diff → Test → Output → Giới hạn

| Finding | Phạm vi sửa & Diff chính | Test kiểm chứng | Kết quả | Giới hạn / Lưu ý |
|---|---|---|---|---|
| **F08** (Blocking) | `tools/r1_mt5_data_export.py`, `tools/r1_data_validator.py`: thêm `TIMESTAMP_BASIS`, `datetime_to_utc_ms`, `is_spring_forward_gap_server_ms`, chặn spring-forward gap (`ValueError`), kiểm tra `raw_ts_ms`↔`utc_ts_ms`↔`utc_iso` và `timestamp_basis` trong validator (`d7cdaab`). | `test_f08_spring_forward_gap_rejected_and_validator_detects_double_offset`, `test_timestamp_conversion_winter_summer_and_november_fold` | PASS | Sparse fold không có bước nhảy lùi vẫn cần probe/authority từ terminal thật. |
| **F09** (Blocking) | `tools/r1_mt5_data_export.py`, `tools/r1_data_validator.py`: kiểm tra `last_err[0] == 1` trong `_fetch_with_retry`; tách `EMPTY_UNVERIFIED` khỏi `EMPTY_HOLIDAY` (chỉ Thứ Bảy hoặc có `verified_holidays`); validator chặn `EMPTY_UNVERIFIED` và weekday `EMPTY_HOLIDAY` thiếu `session_authority` (`60f359e`). | `test_f09_api_error_empty_unverified_and_holiday_authority`, `test_retry_empty_resume_and_no_overwrite` | PASS | Yêu cầu PO cung cấp `R1_SESSION_AUTHORITY.json` cho các ngày nghỉ lễ trong tuần. |
| **F10** (Blocking) | `tools/r1_data_validator.py`: thêm `_parse_finite_float`, chặn `NaN`, `±Inf`, giá `<= 0`, unparseable string, `ask < bid` (`negative_spreads == 0` bắt buộc trong `data_ready`) và OHLC M1 bất hợp lệ (`7f60f49`). | `test_f10_blocks_nonfinite_nonpositive_and_negative_spread_quotes` (11 ca), `test_f10_m1_blocks_nonfinite_nonpositive_and_invalid_ohlc` (8 ca) | PASS | Không có. |
| **F11** (Blocking) | `tools/r1_data_validator.py`: kiểm tra đủ 549 partition `[2024-07-01, 2026-01-01)` (`missing_partitions`), warm-up thực (`>= 12` giờ UTC/ngày D1, `prev_close_ready`, `atr_d1_seed_ready`, `atr_m15_seed_ready`), độ phủ phiên DEV 2025 (`>= 245` ngày cho `dev_trading_days`, `h1_window_days`, `h2_window_days`, `exit_20z_days`) và outage giữa phiên (`407d5b5`). | `test_f11_rejects_sparse_12_month_and_sparse_warmup_mocks` (gồm mock 222 dòng), `test_f11_positive_controls_full_synthetic_ticks_and_m1` (`ticks` & `m1`) | PASS | Positive control dùng dữ liệu tổng hợp; dữ liệu MT5 thật chưa được thu thập. |
| **F12** (Blocking) | `tools/r1_data_validator.py`: thay cờ boolean `--calendar-pit-verified` bằng `--calendar-authority-json` (`calendar_authority` manifest với `calendar_sha256`, `source`, `known_at_utc`, `point_in_time_verified`, `verified_no_event_days`); chỉ đếm `usd_cal_days` cho `USD` (`c9116bb`). | `test_f12_calendar_pit_authority_rejects_eur_low_and_hash_mismatch` (gồm ca 250 ngày `EUR LOW`) | PASS | Chờ PO xuất `R1_CALENDAR_USD_2025.csv` và `R1_CALENDAR_AUTHORITY.json`. |
| **F13** (Major) & **PLAN-F03** | `tools/r1_mt5_data_export.py`, `tools/r1_data_validator.py`: khóa `EXPECTED_CURRENCY = "USD"` và `EXPECTED_SYMBOL_SPEC` trong `verify_demo_environment`; kiểm tra `cost_authority` & `symbol_spec_authority` cho kỳ `2025`; với `mode="m1"` yêu cầu `>= 30` mẫu spread cho mọi giờ UTC hoạt động `(0..21, 23)` (`cab7a9f`). | `test_f13_and_plan_f03_reject_wrong_currency_missing_cost_authority_and_insufficient_m1_spread` | PASS | Thông số phí/contract 2025 thật vẫn chờ PO xác nhận từ môi trường Demo. |
| **F14** (Major) | `tools/r1_mt5_data_export.py`, `tools/r1_data_validator.py`: ghi nhận `fetched_count`, `filtered_out_count`, `filter_reasons`, kiểm tra `fetched == filtered + written` và readback CSV sau khi ghi; validator đối chiếu `actual_row_count == manifest row_count` (`a665822`). | `test_f14_row_count_mismatch_rejected_even_with_valid_sha` | PASS | Không có. |
| **F15** (Major) | `tools/r1_mt5_data_export.py`: thêm `ManifestIdentityError`; kiểm tra xung đột `mode`, `symbol`, `server`, `company`, `currency`, `timezone_authority`, `timestamp_basis`, `requested_start_utc`/`end_utc`, `symbol_spec` trước khi ghi `manifest.json` (`a665822`). | `test_f15_resume_identity_conflict_does_not_mutate_manifest` | PASS | Không có. |
| **F16** (Major), **PLAN-F01**, **PLAN-F02**, **PLAN-F04** | `tools/mql5/R1_ExportEconomicCalendar.mq5`, `.gitignore`, `tools/r1_mt5_data_export.py`, `tools/r1_data_validator.py`: sửa `raw_iso_server` không gắn `Z` (`FormatIsoServer` + `server_offset_h`), kiểm tra `FileWrite`, đếm `event_lookup_errors`/`country_lookup_errors`/`write_errors`, đối soát tổng và xóa file lỗi; thêm `*.csv.gz` vào `.gitignore`; thêm `validate_safe_relative_path` (`f2f369c`). | `test_f16_and_plan_f01_f02_f04_hygiene` (static MQL5, `git check-ignore`, path traversal) | PASS | File `.mq5` chỉ kiểm tra tĩnh; compile MetaEditor và chạy thực tế trên MT5 Demo do PO thực hiện. |
| **DO8-F01..04** | Ánh xạ trực tiếp vào bộ remediation R1-DO-008: chuẩn hóa timestamp/DST (`F08`), tách rỗng/lỗi/holiday (`F09`), chặn quote/NaN/Inf/spread âm (`F10`), coverage/warm-up/readback/resume/hygiene (`F11–F16`, `PLAN-F01–04`). | Toàn bộ suite `tests/test_r1_data_export.py` (`36/36`) | PASS | Không có hạng mục nào ngoài phạm vi `R1-DATA-002-R1` được tự mở rộng. |

---

## 2. Phạm vi `PLAN-F01..04` trình Tech Lead phân loại

- **PLAN-F01** (`R1_ExportEconomicCalendar.mq5`): Đã sửa `raw_iso_server` sang `FormatIsoServer(srv_ts, offset_h)` với offset `+02:00`/`+03:00` (không gắn `Z`) và bổ sung cột `server_offset_h`.
- **PLAN-F02** (`R1_ExportEconomicCalendar.mq5`): Đã kiểm tra giá trị trả về của `FileWrite(...) == 0` trước khi tăng `written` và xóa file đầu ra nếu có lỗi ghi hoặc lỗi lookup.
- **PLAN-F03** (`r1_mt5_data_export.py`, `r1_data_validator.py`): Đã khóa `EXPECTED_CURRENCY = "USD"` và đối chiếu đủ 7 thuộc tính `EXPECTED_SYMBOL_SPEC` cho `XAUUSD.sml`.
- **PLAN-F04** (`.gitignore`, `r1_mt5_data_export.py`, `r1_data_validator.py`): Đã thêm `*.csv.gz` (kèm `!tests/fixtures/**/*.csv.gz`) vào `.gitignore` và thêm `validate_safe_relative_path` chặn path traversal.

---

## 3. File thay đổi & Bảo toàn Baseline

| File | SHA-256 trước (`3b6e962`) | SHA-256 sau |
|---|---|---|
| `.gitignore` | `64f3ca99bd232f8563bad7d45387cb7ce911ddea676e6476ed3388043b6d0832` | `5f9ed0d3c06c6a5b02b3c6f065fa9d6fe94286679038d8d2e98243edf3787ca5` |
| `tools/r1_mt5_data_export.py` | `ad09141adae3d39b3b06f72b3c8945c6fe3195daa40f0efb76cf342ae1761585` | `719babe92a981479f25c5aac564b939a9dbedbce0323ea786597241cbfa91e06` |
| `tools/r1_data_validator.py` | `e6be762fb5b5f13c59cd85c2bc781c802c44399ab9577d694a0328260a12bf32` | `582959aab5daf28994f4adc64511c6373e66c46b2f5093a33db569bd9eba161c` |
| `tools/mql5/R1_ExportEconomicCalendar.mq5` | `55482353ef87b1a3cb8c60e560dc2930b4a80c0aa41211a4c8ff8bb75207acb5` | `ca833552d4dd5b0587eb103c3be4dcd9520cede5e859efff2fbdf4b939a6945a` |
| `tests/test_r1_data_export.py` | `6dbad4b01407af805b2febe6b74fcbc130184cf4a85f2c5192fefc0adf988ba0` | `73cc0384d7d4b566d0a5f84930112c74795c0fd870020c106fad9b147577b65f` |

**Baseline & Preregistration (không đổi):**
- `baseline/pine/03_EMA_9_20_Cross_Pro_v3.1.pine`: `c8401236b913d483e2679917b2c3154f10a85f600cc77deed1d4dce11922f6f4`
- `baseline/mql5/04_EMA920_Pro_v31_Bot_v1.0.mq5`: `55612334122e982e21f741cd071c7ccbbb5f9994b79ff90eb064031bd43bba07`
- `configs/02_CONFIG_PRESETS.json`: `146face21a1d5c827f07035846c5e2a7ff1fe9cbae7c838fd7a76c73cd640f5e`
- `docs/research/R1_PREREGISTRATION.md`: `45f1b637866fd88531ba9ec6fdbbb14fff6b19c407a8cd451c82898ee6634687`

---

## 4. Kết quả kiểm thử & Blocker còn lại

- **Lệnh chạy:** `python -B -m pytest -q -p no:cacheprovider tests/`
- **Kết quả:** **`36 passed in 15.32s`** (exit code `0`; chỉ có cảnh báo `atexit` `PermissionError` của pytest khi dọn thư mục temp hệ thống trên Windows).
- **Remaining Blockers:**
  1. Dữ liệu MT5 Demo 2024-H2/2025 thực tế chưa được thu thập (giữ nguyên `DATA_PARTIAL` chờ PO thao tác sau khi QA nghiệm thu).
  2. `R1_ExportEconomicCalendar.mq5` chưa được compile trên MetaEditor / chạy thực tế trên MT5 Demo của PO.
  3. Chưa có authority manifests thực tế năm 2025 (`R1_CALENDAR_AUTHORITY.json`, `R1_HISTORICAL_COST_AUTHORITY.json`, `R1_SYMBOL_SPEC_AUTHORITY.json`, `R1_SESSION_AUTHORITY.json`).
