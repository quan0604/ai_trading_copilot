# R1-DATA-002-R4 — Báo cáo Evidence & Readiness Gate Hardening

- **Task ID:** `R1-DATA-002-R4` (`R1-DO-011`, Phase `P01`, Priority `P0`)
- **Status:** `READY_FOR_REVIEW`
- **Overall Verdict:** **REMEDIATION_COMPLETE_FOR_QA** *(Data Readiness Gate giữ nguyên `DATA_PARTIAL` / `BLOCKED_DATA_AUTHORITY` — không tự tạo authority thực tế, không full acquisition, không mở DEV hoặc HOLDOUT)*
- **Workspace:** `C:\ai-trading-copilot-worktrees\r1-prereg-lock`
- **Branch:** `research/r1-xauusd-quant-to-bot`
- **Base HEAD:** `01b2d915294ad49a091be9d095f1579e6ec87591`
- **Implementation SHA (code + tests):** `f573f59a395a94cf6584f97902fc2e9db1c94dd0`

---

## 1. Bảng giải quyết Finding (`R4-F01` .. `R4-F05`)

| Finding | Vấn đề trên Base `01b2d91` | Biện pháp khắc phục (`f573f59`) | Test adversarial & regression | Kết quả |
|---|---|---|---|---|
| **R4-F01** | Metadata tự khai báo `provenance_tier="BROKER_REAL"` có thể nâng `readiness_scope` lên `BROKER_EVIDENCE_VERIFIED` và trả `DATA_READY_*` trên dữ liệu synthetic. | Tách `validation_mode` (`"broker"` \| `"synthetic"`). Bỏ hoàn toàn tự khai báo `provenance_tier`; ở `"synthetic"` verdict tối đa là `SYNTHETIC_VALIDATED_*` (`readiness_scope="SYNTHETIC_ONLY"`); ở `"broker"` nếu thiếu `broker_probe_evidence` xác thực trong `trusted_authority_root` thì giữ `DATA_PARTIAL` (`SYNTHETIC_OR_UNVERIFIED_PROVENANCE`). | `test_r4_f01_synthetic_cannot_self_declare_broker_provenance`, `test_f11_positive_controls_full_synthetic_ticks_and_m1` | PASS |
| **R4-F02** | `no_event_evidence_sha256` không đối chiếu file thật trên đĩa và nội dung ngày không tin. | Bắt buộc `no_event_evidence_path` + `no_event_evidence_sha256` khớp `sha256_file` và nội dung JSON chứa đủ các ngày `verified_no_event_days` đã khai báo. | `test_r4_f02_calendar_no_event_requires_real_evidence_file_and_content`, `test_f12_*` | PASS |
| **R4-F03** | D1 completeness dùng heuristic `12 giờ / 48 buckets`, cho phép ngày thiếu biên phiên `17:00 America/New_York` đi qua. | Thay thế bằng kiểm tra biên phiên NY (`18`/`19` NY open cho T3–T6, `18`/`19`/`20` NY open cho T2, `16` NY close và `>= 19`/`20` NY hours); dữ liệu thiếu biên đóng/mở bị loại. | `test_r4_f03_d1_completeness_checks_ny_session_boundaries_not_12h_heuristic` | PASS |
| **R4-F04** | `do_decision_path` cho M1 fallback nằm trong `data_dir` (tự tạo trong dataset). | Bắt buộc `trusted_authority_root` nằm ngoài `data_dir`, từ chối mọi `do_decision_path` phân giải vào trong `data_dir`, đối chiếu `do_decision_sha256` và `decision_id == m1_authorization_ref`. | `test_r4_f04_m1_rejects_self_authored_do_decision_inside_dataset_dir`, `test_f13_*` | PASS |
| **R4-F05** | `authority_refs` có thể bỏ trống và hash evidence không kiểm tra nội dung file khớp với authority manifest. | Bắt buộc đủ 4 khóa `authority_refs` (`session_sha256`, `calendar_sha256`, `cost_sha256`, `symbol_spec_sha256`) và bổ sung `_load_json_evidence` đối chiếu nội dung file evidence với giá trị trong `session_authority`, `symbol_spec_authority`, `cost_authority`. | `test_r4_f05_requires_authority_refs_and_evidence_content_match` | PASS |

---

## 2. Changed Files & SHA-256

| File | SHA-256 trước (`01b2d91`) | SHA-256 sau (`f573f59`) |
|---|---|---|
| `tools/r1_data_validator.py` | `33bee20ce0d5d8d01787c8ea80667309cd6a92b5e090e9d04ba0577789584e00` | `08666cb4451076861c67f6c65bdad12ae8df4cdd057394fb9039baeaa67f293b` |
| `tests/test_r1_data_export.py` | `94f72706db50199e23dae38cbcf5af839b2ac17e1c8a0e2c71b0e4c261accc28` | `e9414c0b6ccc4b78871a2f2c84c0a09784f96aa7d507f0d987d0dd9f81d0ff0e` |

**Baseline & Preregistration (không đổi):**
- `baseline/pine/03_EMA_9_20_Cross_Pro_v3.1.pine`: `c8401236b913d483e2679917b2c3154f10a85f600cc77deed1d4dce11922f6f4`
- `baseline/mql5/04_EMA920_Pro_v31_Bot_v1.0.mq5`: `55612334122e982e21f741cd071c7ccbbb5f9994b79ff90eb064031bd43bba07`
- `configs/02_CONFIG_PRESETS.json`: `146face21a1d5c827f07035846c5e2a7ff1fe9cbae7c838fd7a76c73cd640f5e`
- `docs/research/R1_PREREGISTRATION.md`: `45f1b637866fd88531ba9ec6fdbbb14fff6b19c407a8cd451c82898ee6634687`

---

## 3. Regression Evidence & Remaining Blockers

- **Lệnh kiểm thử:** `python -B -m pytest -q -p no:cacheprovider tests/`
- **Kết quả:** **`57 passed in 122.69s`** (exit code `0`; chỉ có cảnh báo `atexit` `PermissionError` của pytest khi dọn thư mục temp hệ thống trên Windows).
- **Remaining Blockers:**
  1. Dữ liệu MT5 Demo 2024-H2/2025 thực tế chưa được thu thập (giữ `DATA_PARTIAL` / `BLOCKED_DATA_AUTHORITY`).
  2. Chưa có `broker_probe_evidence`, `session_authority`, `calendar_authority`, `cost_authority`, `symbol_spec_authority` và file quyết định DO thực tế (nếu dùng M1 fallback).
  3. `R1_ExportEconomicCalendar.mq5` chưa được compile trên MetaEditor / chạy thực tế trên MT5 Demo của PO.
