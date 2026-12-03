# CHANGELOG — AI Trading Copilot

Định dạng: mỗi mục ghi ngày, task ID, file đổi, lý do và hash trước/sau (nếu là file đóng băng hoặc baseline).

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

## [GD1-POSTMORTEM-001] 2026-12-03 — Hoàn tất hồ sơ quyết định DỪNG

- Ghi nguyên văn quyết định PO, đối chiếu sáu lượt lưu sẵn, kết luận K1 và lưu Đề xuất 1. PR #1 và PR #2 xác nhận Draft. Phạm vi commit chỉ gồm tài liệu đóng kỳ và ba hồ sơ đối soát/checklist trực tiếp.
- Kiểm 884 vị thế, 3.536 deal, khóa SIGNAL/BAR và ATR, 30 ô tháng, hai phương pháp điều chỉnh chi phí và ba hash baseline.
- `docs/DECISIONS.md` SHA-256 `323daf230b3a5a1b31cf8c00553168e36453b189332b2f052b25f6e4be438f93`.
- `docs/TASKS.md` SHA-256 `609919d39088f8ab80ae64b40926d7faabf87681de7c27b6c57f39f4bb75fe68`.
- `docs/gates/GD1_GATE_1.md` SHA-256 `d01773f8d7fd94e131be077f3939523a60e880a1ac9168d9b3fe08987bb114b2`.
- `docs/gates/GD1_POSTMORTEM.md` SHA-256 `8ae004d27608c70d10a1ff607f58d424af85d57fdf28a7c55a1b59c5a7cf44e5`.
- `docs/proposals/MANUAL_TRADING_RISK_JOURNAL.md` SHA-256 `ed79ceb82b70b1e6d866383b5aca12d68a5ab6858c4c195939ec460cf2856b3e`.
