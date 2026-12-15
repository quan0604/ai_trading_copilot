# R1-DATA-002-R5 — Báo cáo Data Readiness Contract

- **Task ID:** `R1-DATA-002-R5` (`R1-DO-012`, Phase `P01`, Priority `P0`)
- **Status:** `READY_FOR_REVIEW`
- **Overall Verdict:** **REMEDIATION_COMPLETE_FOR_QA** *(Data Readiness Gate giữ nguyên `DATA_PARTIAL` / `BLOCKED_DATA_AUTHORITY` — không full acquisition, không tự cấp phép M1, không mở DEV hoặc HOLDOUT)*
- **Workspace:** `C:\ai-trading-copilot-worktrees\r1-prereg-lock`
- **Branch:** `research/r1-xauusd-quant-to-bot`
- **Base HEAD:** `c4441ae0699adbda90376d75b6c9459a88567774`
- **Implementation SHA (code + tests):** `f4a94e74a803e22e25b2a52d2bb2b18fabda1ab1`

---

## 1. Thiết kế Data Readiness Contract & Acceptance Matrix (`R5-F01` .. `R5-F05`)

| Finding | Yêu cầu Contract (`R1-DO-012`) | Triển khai (`f4a94e7`) | Test kiểm chứng | Kết quả |
|---|---|---|---|---|
| **R5-F01** | Ràng buộc broker acquisition evidence với dataset identity, partition hashes và acquisition scope. | `_verify_broker_probe_evidence` kiểm `trusted_authority_root` ngoài `data_dir`, `sha256` file probe, `account_trade_mode==0`, `server`/`company`/`currency`/`symbol`/`dataset_id`/`mode`, `acquisition_start_utc/end_utc` phủ `[2024-07-01Z, 2026-01-01Z)`, `manifest_sha256` khớp file `manifest.json`, và `partition_hashes` khớp toàn bộ partition `VERIFIED`. | `test_r5_f01_broker_probe_must_bind_dataset_manifest_sha_and_partition_hashes` | PASS |
| **R5-F02** | Hoàn thiện end-to-end CLI và tất cả authority inputs. | Thêm `--trusted-authority-root`, `--broker-probe-json`, `--validation-mode` (`broker` \| `synthetic`) vào `main()`; exit `0` chỉ khi `DATA_READY_*` (mode `broker`) hoặc `SYNTHETIC_VALIDATED_*` (mode `synthetic`). | `test_r5_f02_cli_supports_trusted_root_broker_probe_and_validation_mode`, `test_r5_e2e_cli_synthetic_passes_and_broker_without_probe_fails_closed` | PASS |
| **R5-F03** | Kiểm tra calendar PIT tại decision windows H1/H2. | Với USD event trong H1 `[LO_utc, LO_utc+3h)` yêu cầu `known_at_utc <= LO_utc`; trong H2 `[06:30Z, 17:30Z)` yêu cầu `known_at_utc <= c_dt - 30m`. | `test_r5_f03_calendar_pit_enforces_h1_h2_decision_window_cutoffs` | PASS |
| **R5-F04** | Xác minh complete bars theo session authority, loại bỏ heuristic đếm giờ. | Thêm `_expected_d1_m15_buckets(d1_day, rollover_utc_hour)` tính đúng toàn bộ M15 bucket trong phiên `17:00 America/New_York` (loại trừ giờ rollover) và kiểm tra đủ 100% bucket (cộng thêm `15` M1/bucket khi `mode="m1"`). | `test_r5_f04_d1_completeness_rejects_sparse_hourly_ticks_missing_m15_bars` | PASS |
| **R5-F05** | Ràng buộc M1 authorization với nguồn quyết định DO được phê duyệt độc lập. | Bắt buộc file quyết định DO trong `trusted_authority_root` ngoài `data_dir` có `authorized_by == "DECISION_OWNER"`, `status == "APPROVED"`, `m1_fallback_authorized == True`, `symbol == EXPECTED_SYMBOL`, `decision_id == m1_authorization_ref`, và `dataset_id`/`scope == DATASET_ID`. | `test_r5_f05_m1_do_decision_requires_explicit_do_approval_fields` | PASS |

---

## 2. Changed Files & SHA-256

| File | SHA-256 trước (`c4441ae`) | SHA-256 sau (`f4a94e7`) |
|---|---|---|
| `tools/r1_data_validator.py` | `08666cb4451076861c67f6c65bdad12ae8df4cdd057394fb9039baeaa67f293b` | `8cf484315c0b03f46841fb65a5d06913b41e98e00283b15183ff5af2de29d86e` |
| `tests/test_r1_data_export.py` | `e9414c0b6ccc4b78871a2f2c84c0a09784f96aa7d507f0d987d0dd9f81d0ff0e` | `7a704ff6f36f66448d05c577b4b9efb827c1ff1061d9a698d6fed45227a8b7a6` |

**Baseline & Preregistration (không đổi):**
- `baseline/pine/03_EMA_9_20_Cross_Pro_v3.1.pine`: `c8401236b913d483e2679917b2c3154f10a85f600cc77deed1d4dce11922f6f4`
- `baseline/mql5/04_EMA920_Pro_v31_Bot_v1.0.mq5`: `55612334122e982e21f741cd071c7ccbbb5f9994b79ff90eb064031bd43bba07`
- `configs/02_CONFIG_PRESETS.json`: `146face21a1d5c827f07035846c5e2a7ff1fe9cbae7c838fd7a76c73cd640f5e`
- `docs/research/R1_PREREGISTRATION.md`: `45f1b637866fd88531ba9ec6fdbbb14fff6b19c407a8cd451c82898ee6634687`

---

## 3. Test Evidence & Remaining Blockers

- **Lệnh kiểm thử:** `python -B -m pytest -q -p no:cacheprovider tests/`
- **Kết quả:** **`63 passed in 111.76s`** (exit code `0`; chỉ có cảnh báo `atexit` `PermissionError` của pytest khi dọn thư mục temp hệ thống trên Windows).
- **Remaining Blockers:**
  1. Dữ liệu MT5 Demo 2024-H2/2025 thực tế chưa được thu thập (giữ `DATA_PARTIAL` / `BLOCKED_DATA_AUTHORITY`).
  2. Chưa có `broker_probe_evidence`, `session_authority`, `calendar_authority`, `cost_authority`, `symbol_spec_authority` và file quyết định DO thực tế (nếu dùng M1 fallback).
  3. `R1_ExportEconomicCalendar.mq5` chưa được compile trên MetaEditor / chạy thực tế trên MT5 Demo của PO.
