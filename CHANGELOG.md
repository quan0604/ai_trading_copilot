# CHANGELOG — AI Trading Copilot

Định dạng: mỗi mục ghi ngày, task ID, file đổi, lý do và hash trước/sau (nếu là file đóng băng hoặc baseline).

## [GD0-DATA-002] 2026-11-30 — Contract Integration & Validation R2 (nhánh feature/gd0-data-parity, PR #3)

### Thêm
- `tools/parity_schema.py`, `tools/parity_pine.py`, `tools/parity_ea.py`, `tools/parity_match.py` — tách module theo schema Pine v3.1.1, EA 1.1, khớp trùng lặp, muc giá.
- `tests/parity_helpers.py`, `tests/test_parity_regression.py` (23 regression cho D01–D05).
- `tests/fixtures/synthetic/pine_audit_v311_SYNTHETIC.txt`, `pine_audit_v31_legacy_SYNTHETIC.log`, `ea_csv_SYNTHETIC/*.csv` (9 KIND).
- `.github/workflows/parity-tests.yml` — kiểm tra SHA-256 baseline và unit test; không secret, không upload.
- `docs/guides/GD0-DATA-002_parity_cli.md`, `docs/reviews/GD0-DATA-002_handover.md`.

### Đổi
- `tools/parity.py` — viết lại thành orchestrator mỏng, phiên bản `0.2.0-GD0`; in ket luan một lần.
- `tests/test_parity.py` — 18 test gốc cập nhật sang schema R2; kết quả 41/41 test pass (18 + 23).
- `tests/fixtures/synthetic/make_fixtures.py`, `evidence_SYNTHETIC.csv`, `README.md` — sinh lại kịch bản A, B, C, D, E, F, I.
- `reports/summary/SYNTHETIC_parity_report_V31-A-20261127.{md,csv}` — tạo lại bằng công cụ mới; không có đường dẫn tuyệt đối.
- `.gitignore` — thu hẹp exception (D06): chỉ `tests/fixtures/synthetic/**` và `reports/summary/SYNTHETIC_*`; bỏ exception `.xlsx`. Ghi chú (comment) được viết lại không dấu.
- `.gitattributes` — thêm `tests/fixtures/synthetic/ea_csv_SYNTHETIC/*.csv -text` để giữ CRLF của fixture EA (ngoài danh sách D06; xem handover mục 6.3).
- `CHANGELOG.md` — mục này.

### Xóa
- `tests/fixtures/synthetic/pine_audit_SYNTHETIC.log`, `tests/fixtures/synthetic/tv_list_of_trades_SYNTHETIC.csv` — fixture v3.1 cũ, thay bằng fixture v3.1.1 và legacy.

### Không đổi
- `baseline/pine/03_EMA_9_20_Cross_Pro_v3.1.pine` — SHA-256 `c8401236b913d483e2679917b2c3154f10a85f600cc77deed1d4dce11922f6f4` (không đổi).
- `baseline/mql5/04_EMA920_Pro_v31_Bot_v1.0.mq5` — SHA-256 `55612334122e982e21f741cd071c7ccbbb5f9994b79ff90eb064031bd43bba07` (không đổi).
- `configs/02_CONFIG_PRESETS.json` — SHA-256 `146face21a1d5c827f07035846c5e2a7ff1fe9cbae7c838fd7a76c73cd640f5e` (không đổi).
- Pine, EA (MQL5), preset A/B: không sửa.

### Hash trước / sau (file đã sửa, git blob HEAD và bản làm việc)
| File | Trước (HEAD, 16 ký tự đầu SHA-256) | Sau (16 ký tự đầu SHA-256) |
|---|---|---|
| `tools/parity.py` | 07cf4c12cbc6efef | e72339364f29f5f0 |
| `tests/test_parity.py` | fd0a7100d4f93fdd | dbc77247298f698a |
| `tests/fixtures/synthetic/make_fixtures.py` | 33eba69cee12f338 | b951401c9519a1ea |
| `tests/fixtures/synthetic/evidence_SYNTHETIC.csv` | 336ecc1c0281f9a7 | 984be1c7ea118783 |
| `tests/fixtures/synthetic/README.md` | 12db0127edb9ada0 | 690f8380d363715a |
| `.gitignore` | c571af3691703bc0 | b92f4092848f28ba |
| `.gitattributes` | e9b30f6b4b4ec4ed | 85caf66285b7314c |
| `reports/summary/SYNTHETIC_parity_report_V31-A-20261127.md` | fe5b0133e2513d2d | 60d8201d10e83aa4 |
| `reports/summary/SYNTHETIC_parity_report_V31-A-20261127.csv` | 2c0b7aa674d52dad | 034ea6c0ae996e8e |

Hash "sau" ở bảng trên được tính lại sau lần sửa cuối cùng, trước commit.

## [GD0-INIT-002] 2026-11-30 — Xác minh và đóng băng baseline

### Thêm
- `docs/decisions/GD0-DEC-001.md` — quyết định của PO: repository PUBLIC; cho phép công khai mã chiến lược và preset A/B; MT5/broker PENDING.
- `docs/reviews/GD0-INIT-002_handover.md` — hồ sơ bàn giao GD0-INIT-002.
- `CHANGELOG.md` — file này.

### Đổi
- `AGENTS.md` — bổ sung tóm tắt 7 nguyên tắc bắt buộc; bổ sung yêu cầu changelog và bằng chứng kiểm thử; cập nhật quy tắc Git theo GD0-DEC-001; thêm quy tắc không tự chuyển task khi chưa được nghiệm thu.
- `README.md` — cập nhật trạng thái, thêm `docs/decisions/`, `CHANGELOG.md`, `reports/summary/`, trạng thái broker PENDING.
- `.gitignore` — thu hẹp các mẫu loại trừ để không loại nhầm source code (bỏ mẫu quá rộng như `*secret*`, `credentials*`, `*chat_id*`); cho phép `reports/summary/`; giữ nguyên loại trừ data thô, log, credentials, token, `.ex4`/`.ex5`, cache.
- `docs/reviews/GD0-INIT-001_handover.md` — ẩn đường dẫn cá nhân có tên người dùng.

### Không đổi
- `baseline/pine/03_EMA_9_20_Cross_Pro_v3.1.pine` — SHA-256 `c8401236b913d483e2679917b2c3154f10a85f600cc77deed1d4dce11922f6f4` (không đổi).
- `baseline/mql5/04_EMA920_Pro_v31_Bot_v1.0.mq5` — SHA-256 `55612334122e982e21f741cd071c7ccbbb5f9994b79ff90eb064031bd43bba07` (không đổi).
- `configs/02_CONFIG_PRESETS.json` — SHA-256 `146face21a1d5c827f07035846c5e2a7ff1fe9cbae7c838fd7a76c73cd640f5e` (không đổi).

## [GD0-INIT-001] 2026-11-30 — Khởi tạo môi trường và baseline

### Thêm
- Cấu trúc thư mục dự án (`docs/`, `baseline/`, `src/`, `configs/`, `tools/`, `tests/`, `data/`, `reports/`).
- `baseline/pine/03_EMA_9_20_Cross_Pro_v3.1.pine`, `baseline/mql5/04_EMA920_Pro_v31_Bot_v1.0.mq5`, `configs/02_CONFIG_PRESETS.json` — bản sao nguyên gốc từ `Leader_GD0_package.zip`.
- `docs/requirements/00_PROMPT_LEADER_GD0.md`, `docs/requirements/01_BOI_CANH_DU_AN.md` — tài liệu nguồn.
- `baseline/SHA256SUMS.txt`, `README.md`, `AGENTS.md`, `.gitignore`, `docs/reviews/GD0-INIT-001_handover.md`.
- Repository Git local trên nhánh `main`, remote `origin`.
