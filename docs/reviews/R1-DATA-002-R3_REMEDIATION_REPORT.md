# R1-DATA-002-R3 — Báo cáo Data Integrity Remediation

- **Task ID:** `R1-DATA-002-R3` (`R1-DO-010`, Phase `P01`, Priority `P0`)
- **Status:** `READY_FOR_REVIEW`
- **Overall Verdict:** **REMEDIATION_COMPLETE_FOR_QA** *(Data Readiness Gate giữ nguyên `DATA_PARTIAL` / `BLOCKED_DATA_AUTHORITY` — không full acquisition, không tự cấp phép M1, không mở DEV hoặc HOLDOUT)*
- **Workspace:** `C:\ai-trading-copilot-worktrees\r1-prereg-lock`
- **Branch:** `research/r1-xauusd-quant-to-bot`
- **Base HEAD:** `8929014d54865dfa56d84dc37bd279b9c1dfe66e`
- **Implementation SHA (code + tests):** `a935197529e7a29f2c9668ac026acb3486e74d40`

---

## 1. Bảng giải quyết Finding (`R3-F01` .. `R3-F06`)

| Finding | Vấn đề trên Base `8929014` | Biện pháp khắc phục (`a935197`) | Test kiểm chứng | Kết quả |
|---|---|---|---|---|
| **R3-F01** | `mode="m1"` chỉ kiểm tra M5/M15 bucket presence, cho phép dữ liệu M1 thưa 5 phút/lần đi qua. | Bổ sung kiểm tra `h1_asian_m1_buckets` (`420`/`480`), `h1_exec_m1_buckets` (`180`), `h2_m1_buckets` (`600`), `exit_20z_m1_exact`, và `warmup_m15_m1_counts == 15` cho mọi M15 warm-up bar trong `mode="m1"`; nâng positive control `m1` lên lưới 1-phút thực (`1,260` bar/ngày). | `test_r3_f01_m1_mode_rejects_5min_sparse_bars_missing_minutes`, `test_f11_positive_controls_full_synthetic_ticks_and_m1` | PASS |
| **R3-F02** | Warm-up chỉ cần bất kỳ 101 ngày D1, không đối chiếu đủ mọi ngày giao dịch theo `session_authority` và không neo `prevClose` vào ngày giao dịch cuối cùng trước `2025-01-01Z`. | Kiểm tra mọi weekday trong `[2024-07-01, 2025-01-01)` không thuộc `verified_holidays` phải có complete D1 bar; neo `warmup_prev_close` vào `latest_expected_warmup_day` ngay trước `DEV_START`. | `test_r3_f02_warmup_requires_all_expected_sessions_and_latest_prev_close` | PASS |
| **R3-F03** | Row lịch USD thiếu `known_at_utc` bị bỏ qua âm thầm; `verified_no_event_days` không đòi hỏi hash chứng cứ; chỉ yêu cầu 250/365 ngày. | Bắt buộc mọi USD row có `known_at_utc <= scheduled_utc` (thiếu -> `BLOCKED_DATA_AUTHORITY`); yêu cầu `no_event_evidence_sha256` khi có `verified_no_event_days`; yêu cầu phủ đủ `365` ngày năm 2025. | `test_r3_f03_calendar_rejects_missing_row_known_at_unbacked_no_event_and_partial_year`, `test_f12_*` | PASS |
| **R3-F04** | Hash authority chỉ kiểm độ dài 64 ký tự (chuỗi giả `"c"*64` qua được) và M1 auth chỉ kiểm chuỗi bất kỳ. | Thêm `_verify_evidence_file_hash` đối chiếu `sha256_file(evidence_path) == sha256` trên đĩa cho session/cost/spec authority; với `mode="m1"` bắt buộc kiểm `do_decision_path` + `do_decision_sha256` khớp file quyết định DO JSON xác nhận `m1_fallback_authorized=True` cho `XAUUSD.sml`. | `test_r3_f04_authority_hashes_verified_against_evidence_files_and_do_decision_for_m1`, `test_f13_*` | PASS |
| **R3-F05** | `R1_ExportEconomicCalendar.mq5` vẫn ghi dòng và thoát bình thường khi gặp `DST_FOLD_AMBIGUOUS`. | Thêm `dst_ambiguity_errors`, fail closed (`continue`, tăng `dst_ambiguity_errors`, ghi `INCOMPLETE` và xóa file đầu ra) khi `dst_status == "DST_FOLD_AMBIGUOUS"`. | `test_r3_f05_mql5_calendar_fails_closed_on_unresolved_dst_ambiguity` | PASS |
| **R3-F06** | Validator không đối chiếu `requested_start_utc`/`requested_end_utc` phủ `[2024-07-01, 2026-01-01)`, không đối chiếu `authority_refs`, và không phân biệt synthetic readiness vs broker readiness. | Kiểm tra `requested_start_utc/end_utc` phủ `[2024-07-01Z, 2026-01-01Z)`, đối chiếu `authority_refs` với hash của các authority truyền vào, và thêm `ValidationReport.readiness_scope` (`SYNTHETIC_OR_UNVERIFIED_PROVENANCE` vs `BROKER_EVIDENCE_VERIFIED`). | `test_r3_f06_binds_requested_bounds_authority_refs_and_readiness_scope`, `test_f11_positive_controls_*` | PASS |

---

## 2. Changed Files & SHA-256

| File | SHA-256 trước (`8929014`) | SHA-256 sau (`a935197`) |
|---|---|---|
| `tools/r1_data_validator.py` | `d13f77404b4e2fb0dedd2c3faab8dff678f95d817fdeada17fe2c1a08fbcadd3` | `33bee20ce0d5d8d01787c8ea80667309cd6a92b5e090e9d04ba0577789584e00` |
| `tools/mql5/R1_ExportEconomicCalendar.mq5` | `bb2f518a6548acd374c2646d557204c9e06f3a799b278c7c04d49a73e539e68b` | `a09b9128521230840ccf8d5ff4b62b730e05758a457e54d32d7b045d401ed98c` |
| `tests/test_r1_data_export.py` | `84cdfc87416c8a9b4b167ce98509eff1f7196de765d61d6cddfd3791b73e755c` | `94f72706db50199e23dae38cbcf5af839b2ac17e1c8a0e2c71b0e4c261accc28` |

**Baseline & Preregistration (không đổi):**
- `baseline/pine/03_EMA_9_20_Cross_Pro_v3.1.pine`: `c8401236b913d483e2679917b2c3154f10a85f600cc77deed1d4dce11922f6f4`
- `baseline/mql5/04_EMA920_Pro_v31_Bot_v1.0.mq5`: `55612334122e982e21f741cd071c7ccbbb5f9994b79ff90eb064031bd43bba07`
- `configs/02_CONFIG_PRESETS.json`: `146face21a1d5c827f07035846c5e2a7ff1fe9cbae7c838fd7a76c73cd640f5e`
- `docs/research/R1_PREREGISTRATION.md`: `45f1b637866fd88531ba9ec6fdbbb14fff6b19c407a8cd451c82898ee6634687`

---

## 3. Test Evidence & Remaining Blockers

- **Lệnh kiểm thử:** `python -B -m pytest -q -p no:cacheprovider tests/`
- **Kết quả:** **`52 passed in 90.73s`** (exit code `0`; chỉ có cảnh báo `atexit` `PermissionError` của pytest khi dọn thư mục temp hệ thống trên Windows).
- **Remaining Blockers:**
  1. Dữ liệu MT5 Demo 2024-H2/2025 thực tế chưa được thu thập (giữ `DATA_PARTIAL`; mọi positive control hiện ở mức `readiness_scope == "SYNTHETIC_OR_UNVERIFIED_PROVENANCE"`).
  2. `R1_ExportEconomicCalendar.mq5` mới kiểm tra tĩnh; cần PO compile trên MetaEditor và chạy thực tế trên MT5 Demo.
  3. Các authority manifest thực tế năm 2025 và file quyết định DO (nếu cần M1 fallback) chờ PO/DO cung cấp sau khi QA nghiệm thu remediation.
