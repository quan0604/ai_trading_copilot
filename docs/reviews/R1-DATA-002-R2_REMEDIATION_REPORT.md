# R1-DATA-002-R2 — Báo cáo Critical Data Remediation

- **Task ID:** `R1-DATA-002-R2` (`R1-DO-009`, Phase `P01`, Priority `P0`)
- **Status:** `READY_FOR_REVIEW`
- **Overall Verdict:** **REMEDIATION_COMPLETE_FOR_QA** *(Data Readiness Gate giữ nguyên `DATA_PARTIAL` / `BLOCKED_DATA_AUTHORITY` — không full acquisition, không chỉnh MT5 settings, không tự duyệt M1 fallback, không mở DEV hoặc HOLDOUT)*
- **Workspace:** `C:\ai-trading-copilot-worktrees\r1-prereg-lock`
- **Branch:** `research/r1-xauusd-quant-to-bot`
- **Base HEAD:** `3f7932a2ac9205ac490d0059dc834afb8b9ac519`
- **Implementation SHA (code + tests):** `eb44f1d99208d44e9ba39b8e17cfc73a47c343ac`

---

## 1. Bảng giải quyết Finding (`R2-F01` .. `R2-F08`)

| Finding | Vấn đề trên Base `3f7932a` | Biện pháp khắc phục (`eb44f1d`) | Test kiểm chứng | Kết quả |
|---|---|---|---|---|
| **R2-F01** | Python `MetaTrader5` API bị shift `utc_ms_to_server_epoch_ms` (+2h/+3h) khi query và `server_epoch_ms_to_utc_ms` (-2h/-3h) khi đọc tick/M1. | Đặt `TIMESTAMP_BASIS = "PYTHON_MT5_UTC_EPOCH"`, truyền `chunk_start`/`chunk_end` UTC trực tiếp vào `copy_ticks_range`/`copy_rates_range`, lưu `utc_ts_ms = raw_ts_ms`, `server_offset_h = 0`; giữ riêng helper server wall-time cho MQL5; validator kiểm `raw_ms == utc_ms` & `offset_h == 0`. | `test_r2_f01_python_mt5_uses_true_utc_without_server_offset`, `test_f08_*` | PASS |
| **R2-F02** | Validator dùng `MIN_DEV_TRADING_DAYS = 245` và bucket presence (`>= 1` bucket); positive control chỉ có 15 rows/ngày và không tính thực `prevClose`/`ATR`. | Bỏ ngưỡng 245; kiểm tra mọi weekday không thuộc `verified_holidays` phải có đủ closed bars (`84` hoặc `96` M5 H1 Asian theo `Europe/London`, `36` M5 H1 exec, `40` M15 H2, `20:00Z` exit); tính thực `warmup_prev_close`, `warmup_atr_d1_seed`, `warmup_atr_m15_seed` (`Wilder 14 > 0`); nâng cấp positive control lên 252 rows/ngày. | `test_r2_f02_rejects_15_row_per_day_sparse_coverage_and_computes_real_atr_seeds`, `test_f11_positive_controls_full_synthetic_ticks_and_m1` | PASS |
| **R2-F03** | Calendar PIT chấp nhận `known_at_utc` hồi tố (`>= DEV_END`), chấp nhận `verified_no_event_days` dạng `int` trơ, và chấp nhận Boolean-only không có `pit_method`/`evidence_ref`. | Chặn `known_at_utc >= DEV_END` và row `known_at_utc > scheduled_utc`; từ chối `verified_no_event_days` dạng `int` (bắt buộc danh sách `YYYY-MM-DD` hợp lệ trong 2025); bắt buộc `pit_method` hoặc `evidence_ref`; chỉ cộng `verified_no_event_days` khi `auth_ok=True`. | `test_r2_f03_calendar_pit_rejects_retrospective_known_at_bare_int_no_event_and_boolean_only`, `test_f12_*` | PASS |
| **R2-F04** | `symbol_spec_authority` và `cost_authority` thiếu kiểm tra provenance/hash/effective period; `cost_authority` thiếu giá trị thực (`commission_usd`, `fee_usd`, `swap_long`, `swap_short`) và thiếu ủy quyền DO cho M1 (`m1_fallback_authorized`, `m1_authorization_ref`). | Bổ sung `_verify_effective_period_and_provenance` (`source`/`provenance`, 64-char `sha256`, `[effective_from_utc, effective_to_utc)` phủ DEV 2025), kiểm giá trị thực finite cho 4 trường phí, và bắt buộc `m1_fallback_authorized=True` + `m1_authorization_ref` khi `mode="m1"`. | `test_r2_f04_cost_and_spec_require_real_values_provenance_hash_effective_period_and_m1_auth`, `test_f13_*` | PASS |
| **R2-F05** | Validator chỉ kiểm `timestamp_basis`, bỏ qua `dataset_id`/`mode`/`symbol`/`server`/`company`/`currency`/`tz_mapping_hash`, `session_authority`, partition `mode`, exact day bounds, overlap và extra partitions. | Kiểm tra đầy đủ metadata identity, `_verify_session_authority` bắt buộc cho `DATA_READY`, kiểm `rec["mode"] == mode`, exact `[day 00:00Z, next_day 00:00Z)` bounds, `prev_part_end_ms` overlap, và `extra_partitions == 0`. | `test_r2_f05_rejects_identity_mismatch_partition_mode_overlap_and_extra_partitions` | PASS |
| **R2-F06** | `verify_demo_environment` cho phép đổi `--symbol`; `R1_ExportEconomicCalendar.mq5` thiếu guard `ACCOUNT_COMPANY`/`ACCOUNT_CURRENCY` và không đánh dấu DST fold ambiguity / spring-forward gap. | Khóa cứng `symbol == EXPECTED_SYMBOL` (`XAUUSD.sml`) trong exporter; thêm `ACCOUNT_COMPANY` (`OANDA Global Markets Limited`) + `ACCOUNT_CURRENCY` (`USD`) guard và `ServerToUtcWithStatus` (`dst_status`, `DST_FOLD_AMBIGUOUS`, `DST_FOLD_SECOND_PASS`, `DST_SPRING_FORWARD_GAP`, `dst_gap_errors`) trong MQL5 script. | `test_r2_f06_exporter_locks_symbol_to_xauusd_sml`, `test_r2_f06_mql5_calendar_company_currency_guard_and_dst_ambiguity` | PASS |
| **R2-F07** | Exporter CLI `main()` trả `0` khi có `EMPTY_UNVERIFIED`; Validator CLI thiếu `--session-authority-json`. | Exporter `main()` trả `2` khi `failed > 0 or empty_unverified > 0`; Validator `main()` thêm `--session-authority-json` truyền vào `validate_dataset(..., session_authority=sess_auth)`. | `test_r2_f07_exporter_cli_returns_nonzero_on_empty_unverified`, `test_r2_f07_validator_cli_accepts_session_authority_json` | PASS |
| **R2-F08** | `run_export` metadata thiếu `dataset_id`, `tz_mapping_hash`, `authority_refs` và kiểm tra trước khi resume. | Thêm `DATASET_ID`, `TZ_MAPPING_HASH`, `authority_refs` vào `manifest["metadata"]` và kiểm tra bất biến trước khi ghi `manifest.json`. | `test_r2_f08_immutable_dataset_identity_mapping_hash_and_authority_refs_on_resume` | PASS |

---

## 2. Changed Files & SHA-256

| File | SHA-256 trước (`3f7932a`) | SHA-256 sau (`eb44f1d`) |
|---|---|---|
| `tools/r1_mt5_data_export.py` | `719babe92a981479f25c5aac564b939a9dbedbce0323ea786597241cbfa91e06` | `aecb66dbb8a445e63bf0fca1f7b2fe908b7ac47ad4ba2080bcc7bb871484c6f7` |
| `tools/r1_data_validator.py` | `582959aab5daf28994f4adc64511c6373e66c46b2f5093a33db569bd9eba161c` | `d13f77404b4e2fb0dedd2c3faab8dff678f95d817fdeada17fe2c1a08fbcadd3` |
| `tools/mql5/R1_ExportEconomicCalendar.mq5` | `ca833552d4dd5b0587eb103c3be4dcd9520cede5e859efff2fbdf4b939a6945a` | `bb2f518a6548acd374c2646d557204c9e06f3a799b278c7c04d49a73e539e68b` |
| `tests/test_r1_data_export.py` | `73cc0384d7d4b566d0a5f84930112c74795c0fd870020c106fad9b147577b65f` | `84cdfc87416c8a9b4b167ce98509eff1f7196de765d61d6cddfd3791b73e755c` |

**Baseline & Preregistration (không đổi):**
- `baseline/pine/03_EMA_9_20_Cross_Pro_v3.1.pine`: `c8401236b913d483e2679917b2c3154f10a85f600cc77deed1d4dce11922f6f4`
- `baseline/mql5/04_EMA920_Pro_v31_Bot_v1.0.mq5`: `55612334122e982e21f741cd071c7ccbbb5f9994b79ff90eb064031bd43bba07`
- `configs/02_CONFIG_PRESETS.json`: `146face21a1d5c827f07035846c5e2a7ff1fe9cbae7c838fd7a76c73cd640f5e`
- `docs/research/R1_PREREGISTRATION.md`: `45f1b637866fd88531ba9ec6fdbbb14fff6b19c407a8cd451c82898ee6634687`

---

## 3. Test Evidence & Remaining Blockers

- **Lệnh kiểm thử:** `python -B -m pytest -q -p no:cacheprovider tests/`
- **Kết quả:** **`46 passed in 43.41s`** (exit code `0`; chỉ có cảnh báo `atexit` `PermissionError` của pytest khi dọn thư mục temp hệ thống trên Windows).
- **Remaining Blockers:**
  1. Dữ liệu MT5 Demo 2024-H2/2025 thực tế chưa được thu thập (giữ `DATA_PARTIAL`).
  2. `R1_ExportEconomicCalendar.mq5` mới được kiểm tra tĩnh; cần PO compile trong MetaEditor và chạy thực tế trên MT5 Demo.
  3. Các authority manifest thực tế cho năm 2025 (`session`, `calendar`, `cost`, `symbol_spec`) chờ PO/Data cung cấp sau khi QA nghiệm thu remediation.
