# EXP-BATCH-01 — End-to-End Exploratory Research Engine Implementation Report

**Authorization:** `R1-DO-045` — Consolidated Batch Delivery  
**Overall Batch Status:** `PARTIAL_WITH_BLOCKERS` (Live HistData Acquisition `BLOCKED_EVIDENCE`; Software Foundation `READY_FOR_INDEPENDENT_QA`)  
**Repository / Branch:** `quan0604/ai_trading_copilot` / `research/r1-xauusd-quant-to-bot`  
**Worktree:** `C:\ai-trading-copilot-worktrees\r1-prereg-lock`  
**Base HEAD:** `481bddb7a77b600ee43bfbfd923aa1d671eb866e`  
**Candidate Code HEAD:** `7f24a2fda094f5c0c8832cf3629e4de232c880e3`  
**Exploratory Code+Config+Protocol Hash (`compute_exploratory_code_hash()`):** `c4daa5c97ec772afd5ac4becc3c1278e906f875d7c4975428b85f127ee06d67f`  
**Environment:** Windows · Python `3.13.1` · pytest `8.3.4` · `tzdata 2025.3`

---

## 1. Executive Summary

Triển khai trọn gói nền tảng phần mềm nghiên cứu exploratory cho HistData XAUUSD (`EXP-020`, `030`, `050`, `060`, `065`, `070`, và `080` tooling) theo [RESEARCH_PROTOCOL.md](../research/exploratory/RESEARCH_PROTOCOL.md) v1.1 và [R1_PREREGISTRATION.md](../research/R1_PREREGISTRATION.md).

- **Software Foundation (`Phase 1, 2B, 3, 4, 5, 6`):** Hoàn chỉnh, đã qua review độc lập toàn nhánh (`pro` model) và 1 vòng TDD fix pass cho toàn bộ 4 lỗi Critical (`C1`–`C4`) + 5 lỗi Important (`I1`–`I5`). Bộ exploratory đạt **34/34 passed**; toàn bộ repository regression sau commit code cuối (`7f24a2f`) đạt **266 passed, 1 skipped, 1 xfailed**. Trạng thái: **`READY_FOR_INDEPENDENT_QA`**.
- **Live Data Acquisition (`Phase 2A — EXP-020`):** Preflight tại thư mục ngoài repo `C:\histdata_xauusd_external` **PASS** (`57,252,454,400` bytes trống, temp ghi được, hard-link hỗ trợ, exclusive writer lock hoạt động). Tuy nhiên lượt tải pilot `2024-08` dừng sau tối đa 1 controlled retry (2 attempts) với lỗi `"unexpected HTTP content type"` -> **`BLOCKED_EVIDENCE`**. Nguyên nhân kỹ thuật: trang HistData `/get.php` trả về phản hồi không phải ZIP khi `adapter.py` v1.2.1 (đóng băng) POST không kèm session cookie/`Referer`. Không mở 30 tháng và không sửa `adapter.py` hay đổi nguồn theo đúng kỷ luật `R1-DO-045`.

---

## 2. Phase-by-Phase Acceptance Matrix

| Phase | Scope & Mapping | Status | Verification Evidence |
|---|---|---|---|
| **Phase 1 — Foundation** | `contracts.py`, `configs/exploratory/*`, `R1_PROGRAM_STATUS.md` | `PASS` | `test_contracts_and_configs.py` (5/5 passed): strict `Decimal`, canonical JSON/SHA-256, 18 H1 + 18 H2 + 5 orthogonal neighbors, locked `T0`–`T4` + 8 cost cases |
| **Phase 2A — Acquisition (`EXP-020`)** | `acquisition.py`, `tools/histdata_xauusd_acquire.py`, QA-03 controls | `PARTIAL_WITH_BLOCKERS` (`BLOCKED_EVIDENCE` live) | `test_acquisition.py` (6/6 passed); live preflight `C:\histdata_xauusd_external` PASS; pilot `2024-08` stopped cleanly at attempt 2 (`BLOCKED_EVIDENCE`: `"unexpected HTTP content type"`), zero raw ZIPs in Git |
| **Phase 2B — Normalization (`EXP-030`)** | `normalization.py`, `tools/histdata_xauusd_normalize.py` | `PASS` | `test_normalization.py` (3/3 passed) + `test_c1_...`: `TZ-PROVIDER-EST` vs `TZ-NEW-YORK`, spring nonexistent / fall `fold=0`, collision/non-monotonic `NOT_EVALUABLE`, gap inventory, exact `m-1` median spread |
| **Phase 3 — Market Engine (`EXP-050`)** | `market.py` (`EventClock`, session clock, Bid-only OHLC, Wilder ATR, warm-up) | `PASS` | `test_market_engine.py` (5/5 passed): `Europe/London` open, `America/New_York` 17:00 close, Sunday session merge, `>=100 D1 / >=200 M15` warm-up, `ASIA_RANGE_INCOMPLETE`, `close_utc <= decision_utc` |
| **Phase 4 — Strategy & Execution (`EXP-060`, `EXP-065`)** | `strategies.py`, `execution.py` (H1/H2, 18+18 grids, OCO, quote-side R ledger) | `PASS` | `test_strategy_execution.py` (3/3 passed) + `test_r1_t10_all_5_cases_long_and_short`: `NO_TICK_GRID_APPROXIMATION`, H1 LO gap fill vs H2 `ENTRY_INVALIDATED_BY_GAP`, `AMBIGUOUS_EXECUTION`, `INCOMPLETE_POSITION`, no lot/USD accounting |
| **Phase 5 — Metrics & Tooling (`EXP-070`, `EXP-080`)** | `calendars.py`, `metrics.py`, `runner.py`, `tools/histdata_xauusd_run.py`, `tools/histdata_xauusd_report.py` | `PASS` | `test_metrics_cost_and_runner.py` (3/3 passed): Wilson 95% CI, PF, DD, UTC cohorts, best-month tie-break, fixed-Bid spread stress, `m-1` `COST_INPUT_MISSING`, `CAL-RETRO` `RETROSPECTIVE_NON_PIT`, locked 62-run `T0`–`T4`, fail-closed `EXECUTION_BLOCKED_PRE_QA` |
| **Phase 6 — Integration & Self-Review** | E2E synthetic replay, golden H1/H2, adversarial suite, whole-branch review & TDD fixes | `PASS` | `test_e2e_golden_and_adversarial.py` (3/3 passed) + `test_review_fixes.py` (6/6 passed); full exploratory suite 34/34 passed; full repo regression `266 passed, 1 skipped, 1 xfailed` |

---

## 3. Frozen Baseline & Integrity Verification

Toàn bộ các file đóng băng không có bất kỳ thay đổi nào (`git diff --name-only 481bddb..7f24a2f` trả về rỗng cho toàn bộ đường dẫn dưới đây):

| File | Expected LF SHA-256 | Observed LF SHA-256 | Status |
|---|---|---|---|
| `baseline/pine/03_EMA_9_20_Cross_Pro_v3.1.pine` | `c8401236b913d483e2679917b2c3154f10a85f600cc77deed1d4dce11922f6f4` | `c8401236b913d483e2679917b2c3154f10a85f600cc77deed1d4dce11922f6f4` | `UNCHANGED` |
| `baseline/mql5/04_EMA920_Pro_v31_Bot_v1.0.mq5` | `55612334122e982e21f741cd071c7ccbbb5f9994b79ff90eb064031bd43bba07` | `55612334122e982e21f741cd071c7ccbbb5f9994b79ff90eb064031bd43bba07` | `UNCHANGED` |
| `configs/02_CONFIG_PRESETS.json` | `146face21a1d5c827f07035846c5e2a7ff1fe9cbae7c838fd7a76c73cd640f5e` | `146face21a1d5c827f07035846c5e2a7ff1fe9cbae7c838fd7a76c73cd640f5e` | `UNCHANGED` |
| `docs/research/exploratory/RESEARCH_PROTOCOL.md` | `9fbf2ae84e10966fecc9b5c70b86d90847c65d7b6e24743c15c3334662b0b907` | `9fbf2ae84e10966fecc9b5c70b86d90847c65d7b6e24743c15c3334662b0b907` | `UNCHANGED` |
| `docs/research/R1_PREREGISTRATION.md` | `45f1b637866fd88531ba9ec6fdbbb14fff6b19c407a8cd451c82898ee6634687` | `45f1b637866fd88531ba9ec6fdbbb14fff6b19c407a8cd451c82898ee6634687` | `UNCHANGED` |
| `src/exploratory/histdata/adapter.py` | `3b62c1035a2c7ba03a453f0b1c1065d98dffb274b74d30012817dd4fa8752858` | `3b62c1035a2c7ba03a453f0b1c1065d98dffb274b74d30012817dd4fa8752858` | `UNCHANGED` |

---

## 4. Deliverable Inventory (LF SHA-256 at Candidate `7f24a2f`)

| Artifact | LF SHA-256 |
|---|---|
| `src/exploratory/histdata/contracts.py` | `614e2099d111f06d487c7ddb52f607bb8c31e17fe5275c23cda3d7f5d1f9da88` |
| `src/exploratory/histdata/acquisition.py` | `eedbd148bed66b019c8a7ea08af64a86f9c6f97de5f60b8437198f4264fbef0c` |
| `src/exploratory/histdata/normalization.py` | `8dd405ed2a0d81504239c60627db0802769fbc4f73555a39485a49c2dfd30fa4` |
| `src/exploratory/histdata/market.py` | `c5c63c5efdc215c2508fe84c7704a89af26a1787be9b9aa18d3710c9baa72987` |
| `src/exploratory/histdata/strategies.py` | `fab29e98b011dec57a09669b37a97f2a586566ed2e9a8af764d0d860a79994ad` |
| `src/exploratory/histdata/execution.py` | `0c8ef18cded7f45cfb82aecdee5a81cb5a6d3351661b160bee23127f010a4205` |
| `src/exploratory/histdata/calendars.py` | `ed1a0f5ecdea9714ba121754b9f807a5c6594bb08205a5fbb78db6c03091b481` |
| `src/exploratory/histdata/metrics.py` | `ea18a3d03f6648b76960d74b693e721e81d1bb55dddacfe9a60d533fbbf5848d` |
| `src/exploratory/histdata/runner.py` | `f5de2166c44273f4cf8ed521e0c2d8994de36eda70184dd612a4dd72aa1947f9` |
| `configs/exploratory/scenarios.json` | `aba95436b81062eec4ccc36e80ccded8e83f253862f033565608a8d1b823c32f` |
| `configs/exploratory/h1_grid.json` | `6892bae7acfa4ca8d892cfa1d974fabc71b29fdf513a16cdfd8585a84701b94d` |
| `configs/exploratory/h2_grid.json` | `25498088e31d1700df0d1be98714050810fc6e88fc3bb5793775579a3939360a` |
| `configs/exploratory/tier_cost_matrix.json` | `e44a793d550e6cc72da3689df5ad93bb2e46a4ffc5ddf814ecc89d8ff31a3dcd` |
| `tools/histdata_xauusd_acquire.py` | `32d52790bd41492b0eec963eca520982aa07919da7db8a65163880d106037f76` |
| `tools/histdata_xauusd_normalize.py` | `a686392434f11b7959f2b780c7c47aeab248eba80f9384da3e12983b4b0c19b5` |
| `tools/histdata_xauusd_run.py` | `8e82c5b77d06a5fbf3e1a8d8fe6312407f975e7d322d03a8092a02971f3f8fe2` |
| `tools/histdata_xauusd_report.py` | `ac18604819cbc92a2f2dcb62a924773f29aa0cab62d22a65146add52535710ea` |
| `tests/exploratory/test_contracts_and_configs.py` | `92c9e2a6e5b32a3696fe0781f597da8c8062668187e0182d2c163d458f410976` |
| `tests/exploratory/test_acquisition.py` | `f65fb74f116f0f902d71d56fc1c0ed5244c70163a0da2d05ff3145f825b1d65d` |
| `tests/exploratory/test_normalization.py` | `cdd4586051aded10e6b7943932aa2b6c163adbd02ff7dfcb567d71e1748cd177` |
| `tests/exploratory/test_market_engine.py` | `1766b653cef8bfc4c4f44d8f5e538d68430e2edbac0cdb34d336f6e7997a82d3` |
| `tests/exploratory/test_strategy_execution.py` | `08419abf0a8495bc27990ae664f984cfb3f677034d3049fd0e66a4b103171415` |
| `tests/exploratory/test_metrics_cost_and_runner.py` | `ed2f61349c6eeb843a6aa864d402454124ee70eae4b68ecebe34b9936a3f1e61` |
| `tests/exploratory/test_e2e_golden_and_adversarial.py` | `3731fcea3ea80377bb3ce87179ff2b39ba327bae7cc3b5d06d1574e88fbf34ec` |
| `tests/exploratory/test_review_fixes.py` | `3ae6aabf837c693f23ebadf40aa138e3b3e8feaa982d63e8ec9d30a9dc583f28` |
| `docs/superpowers/plans/2026-12-16-exp-batch-01.md` | `6bc54de7db9c946d7e3b951c41b180cee58fdb2a8ae5305121544588c843e723` |

---

## 5. Independent Whole-Branch Review & Resolution Summary

Một subagent reviewer độc lập (model `pro`, read-only trên `481bddb..226a6e5`) đã kiểm tra toàn bộ thay đổi và phát hiện 4 lỗi Critical, 5 lỗi Important và 7 mục Minor:

- **Đã sửa & xác minh bằng TDD (`RED -> GREEN`, commit `7f24a2f`):**
  1. `C1`: Tách các dòng DST `ambiguous`/`nonexistent` trước `EventClock` và `build_bid_bars`, ghi nhận collision khác nguồn giờ gốc vào `NOT_EVALUABLE`, và tự suy `not_evaluable_dates` trong `runner.py`.
  2. `C2`: Tra cứu chi phí `m-1` theo đúng `source_month` của `entry_quote` / `exit_quote` thay vì `day_quotes[0]` vào ngày mùng 1 UTC.
  3. `C3`: Duy trì `h1_active_until` và `h2_active_until` xuyên ngày UTC để chặn mở vị thế song song khi giữ lệnh qua đêm.
  4. `C4`: Gắn `verify_qa_signoff` với `compute_exploratory_code_hash()` (SHA-256 trên toàn bộ mã nguồn + cấu hình + protocol), kiểm `package_id == "EXP-090"` và định dạng 64-hex, sửa CLI `histdata_xauusd_run.py`.
  5. `I1`–`I5`: Giới hạn H2 vào lệnh đúng nến `i+1` (`< signal_utc + 15m`) + news check tại `entry_q`; kiểm path containment cho `.histdata_writer.lock`, `acquisition_batch_report.json` và `--output-summary`; hỗ trợ `coverage_bounds` ở biên archive và chặn `H2-G10` khi `ASIA_RANGE_INCOMPLETE`; yêu cầu `CalendarManifest` hợp lệ cho `CAL-RETRO`; bổ sung đủ 5 ca `R1-T10` Long/Short.
- **Mục Minor ghi nhận hoãn (không thuộc phạm vi fix pass, xử lý trước `EXP-100` nếu cần):**
  - Tối ưu `bisect_left` thay slicing list trong `runner.py`/`execution.py` khi chạy dữ liệu lớn 30 tháng.
  - Tính `holding_seconds` / `overnight` đến quote cuối cùng cho `INCOMPLETE_POSITION`.
  - Bỏ mặc định `tp_r=2.0` khi gọi trực tiếp `simulate_h2_day`.
  - Tính `AMBIGUOUS_EXECUTION` có `net_r is None` vào `incomplete_count` trong `metrics.py`.
  - Tách riêng số ngày bị loại trong warm-up khỏi `excluded_days` của evaluation window.
  - Hỗ trợ cookie/`Referer` cho free download HistData (hiện bị chặn bởi `adapter.py` v1.2.1 đóng băng).
  - Nối bảng `early_close_utc` theo lịch từ `runner.py` vào `execution.py`.

---

## 6. Test Evidence (Post-Fix `7f24a2f`)

- **Exploratory suite:** `python -m pytest tests/exploratory/ -v` → **34 passed** in `16.46s`.
- **Full repository regression:** `python -m pytest -q` → **266 passed, 1 skipped, 1 xfailed** in `308.36s` (1 skipped = test symlink Windows cần đặc quyền admin trong `test_exp010_r1_independent_qa.py`; 1 xfailed = probe race QA-03 trong `test_exp010_r2_final_qa.py`).

---

## 7. Next Steps (Requires Separate Authorization)

1. Mở **`EXP-090`** (Independent Logic QA Sign-off) để reviewer độc lập xác nhận và ký hash `c4daa5c97ec772afd5ac4becc3c1278e906f875d7c4975428b85f127ee06d67f` trước khi cho phép chạy dữ liệu thật.
2. Về **`EXP-020` live acquisition** (`BLOCKED_EVIDENCE` ở pilot `2024-08`): DO/TL xem xét cấp phép riêng một bản vá nhỏ ở `adapter.py` (hỗ trợ cookie/Referer phiên tải miễn phí HistData) hoặc cho phép PO tải thủ công các ZIP hợp lệ vào `C:\histdata_xauusd_external\raw\` rồi chạy `validate_resume` / `build_manifest`.
