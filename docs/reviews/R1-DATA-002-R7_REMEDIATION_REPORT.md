# R1-DATA-002-R7 — Báo cáo Independent QA Findings Remediation

- **Task ID:** `R1-DATA-002-R7` (`R1-DO-015`, Phase `P01`, Priority `P0`)
- **Status:** `READY_FOR_REVIEW`
- **Overall Verdict:** **REMEDIATION_COMPLETE_FOR_QA_REREVIEW** *(Data Readiness Gate giữ nguyên `DATA_PARTIAL` / `BLOCKED_DATA_AUTHORITY` — không tự nghiệm thu Independent QA, không tự tạo authority thực tế, không mở DEV/HOLDOUT)*
- **Workspace:** `C:\ai-trading-copilot-worktrees\r1-prereg-lock`
- **Branch:** `research/r1-xauusd-quant-to-bot`
- **Base HEAD:** `10b3fecf58e77ed6c0fcfbfc442d5747f737d2b2`
- **Implementation SHA (code + tests):** `e24e3b78480e38e833520700238cd97b640ae236`

---

## 1. Bảng giải quyết 7 QA Findings (`QA-F01` .. `QA-F07`)

| Finding | Biện pháp khắc phục (`e24e3b7`) | Test chuyển từ `xfail` / bổ sung | Kết quả |
|---|---|---|---|
| **QA-F01** | `_verify_session_authority` ràng buộc `sunday_open_ny_hour`, `rollover_ny_hour`, `early_close_days`, `early_close_times` với file evidence (`evidence_path`); DEV chỉ miễn coverage khi `sess_ok=True` và ngày nằm trong `early_close_days` + `early_close_times` đã xác minh. | `test_session_schedule_must_match_evidence`, `test_early_close_exemption_requires_evidence`, `test_unproven_early_close_cannot_bypass_dev_coverage` | PASS (3/3) |
| **QA-F02** | Thêm `_is_in_active_ny_session` và `out_of_session_rows`; mọi row ngoài phiên (kể cả `17:30 NY` break) tăng `out_of_session_rows`, ghi `coverage_errors`, bị loại khỏi OHLC D1/M15 & ATR seed, và chặn `data_ready`. | `test_outside_session_tick_cannot_change_warmup_atr` | PASS |
| **QA-F03** | `_verify_symbol_spec_authority` và `_verify_cost_authority` đối chiếu thêm `period`, `effective_from_utc`/`effective_to_utc`, `symbol`, `currency` trực tiếp từ nội dung file evidence. | `test_cost_evidence_must_cover_claimed_historical_period` | PASS |
| **QA-F04** | Validator đối chiếu `fetched_count == filtered_out_count + actual_rows` và tổng `filter_reasons` cho cả `VERIFIED` và `EMPTY_*` trên mọi partition có khai báo fetch accounting. | `test_manifest_fetch_accounting_must_reconcile` | PASS |
| **QA-F05** | Khóa `REPO_TRUSTED_AUTHORITY_ROOT = docs/decisions` và `REPO_APPROVED_BROKER_PROBE_SHA256S`; mọi `trusted_authority_root` tự tạo hoặc probe không nằm trong registry DO đều fail closed (`DATA_PARTIAL`). | `test_caller_supplied_root_cannot_authenticate_fabricated_broker_probe` | PASS |
| **QA-F06** | Chế độ `m1` bắt buộc `spread_table_path` + `spread_table_sha256` khớp file nguồn, kiểm `symbol`, `unit` (`points`\|`USD`), `period`, và `hourly_spread_samples` >= 30 cho mọi giờ `(0..21, 23)`. | `test_m1_spread_requires_source_evidence_not_just_counts` | PASS |
| **QA-F07** | Bổ sung `--session-authority-json`, `--calendar-authority-json`, `--cost-authority-json`, `--symbol-spec-authority-json` vào CLI exporter (`tools/r1_mt5_data_export.py`) để truyền `verified_holidays` và `authority_refs` vào `run_export`. | `test_qa_f07_exporter_cli_accepts_session_and_authority_refs` | PASS |

---

## 2. Changed Files & SHA-256

| File | SHA-256 trước (`10b3fec`) | SHA-256 sau (`e24e3b7`) |
|---|---|---|
| `tools/r1_data_validator.py` | `373a6c6fc5c945718255b350a655c5533a49b9a31e8d74e9bd9b4b9737067500` | `02193443b7b32a46d545b3e8ec1734d3db4dbda53fefc16deb8984217e274b21` |
| `tools/r1_mt5_data_export.py` | `aecb66dbb8a445e63bf0fca1f7b2fe908b7ac47ad4ba2080bcc7bb871484c6f7` | `8cc32a8e199d2255adba40faf8160978a0b7dc45af19284401d5a9b78823ceb2` |
| `tests/test_r1_data_r6_independent_qa.py` | `4126e56b1f8e250cd0bca1f4ec543158bfb43f9af75a849b0a38025fb3e40f02` | `4220b1749398d34de1219de1d9dfc8ac0fff95b51cdda010dcbce0d86ee61b1d` |
| `tests/test_r1_data_export.py` | `e657177e0b219c630f2e2131f9f0bfb8e875b286881741a14c8fdc0d26b5f16a` | `0b77289521f88f76e7fc2dc1cb28fe7acee61c87e8f4d2610d7b94eba7b17da9` |

**Baseline & Preregistration (không đổi):**
- `baseline/pine/03_EMA_9_20_Cross_Pro_v3.1.pine`: `c8401236b913d483e2679917b2c3154f10a85f600cc77deed1d4dce11922f6f4`
- `baseline/mql5/04_EMA920_Pro_v31_Bot_v1.0.mq5`: `55612334122e982e21f741cd071c7ccbbb5f9994b79ff90eb064031bd43bba07`
- `configs/02_CONFIG_PRESETS.json`: `146face21a1d5c827f07035846c5e2a7ff1fe9cbae7c838fd7a76c73cd640f5e`
- `docs/research/R1_PREREGISTRATION.md`: `45f1b637866fd88531ba9ec6fdbbb14fff6b19c407a8cd451c82898ee6634687`

---

## 3. Test Evidence & Remaining Blockers

- **Lệnh kiểm thử:** `python -B -m pytest -q -p no:cacheprovider tests/`
- **Kết quả:** **`87 passed in 210.54s`** (`0 failed`, `0 xfailed`, exit code `0`; chỉ có cảnh báo `atexit` `PermissionError` của pytest khi dọn thư mục temp hệ thống trên Windows).
- **Remaining Blockers:**
  1. Dữ liệu MT5 Demo 2024-H2/2025 thực tế và các authority manifest thật chưa được thu thập (giữ `DATA_PARTIAL` / `BLOCKED_DATA_AUTHORITY`).
  2. `R1_ExportEconomicCalendar.mq5` chưa được compile trên MetaEditor / chạy thực tế trên MT5 Demo của PO.
  3. Chờ Decision Owner giao Independent QA re-review trên commit mới.
