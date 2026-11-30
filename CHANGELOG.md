# CHANGELOG — AI Trading Copilot

Định dạng: mỗi mục ghi ngày, task ID, file đổi, lý do và hash trước/sau (nếu là file đóng băng hoặc baseline).

## [GD0-QUANT-002] 2026-11-30 — Pine Compile Hotfix

### Đổi
- `src/pine/EMA_9_20_Cross_Pro_v3.1.1.pine` — bỏ một dấu `)` thừa sau `configId` ở dòng AUDIT2,META và một dấu `)` thừa sau `configId` ở dòng AUDIT2,POSITION. Không đổi logic giao dịch, preset/CONFIG_ID, schema AUDIT2 hoặc baseline.
- `docs/reviews/GD0-QUANT-002_handover.md` — ghi lại diff, kiểm tra delimiter/qualifier, baseline SHA-256 và compile status chờ PO.
- Rà soát tĩnh delimiter trên toàn file: trước sửa có dấu `)` unmatched tại 520 và 645; sau sửa không còn delimiter mất cân bằng. Qualifier giữ `//@version=6`. TradingView compile thực tế vẫn chờ PO.

### SHA-256 file Pine trước/sau

| Nội dung được hash | Trước | Sau |
|---|---|---|
| Bản trong worktree Windows (CRLF) | `d59fcd5adcf2f8005074a03e2bdfe19b480705f82298db636bbea965332ae682` | `de6476d3c5d7b38003eebecf399266039bd36c6028d973e1f6d53e2e9c1b7ea2` |
| Nội dung chuẩn hóa trong Git / RAW (LF) | `29a4c7fc3d366aa27944ee6685753a7472c118f01ed2de3d946877d96e7911c9` | `a920f7d7945ac94788a85b77761c3af975d14a3c20e866811dbbf9ffd88a7b12` |
| `docs/reviews/GD0-QUANT-002_handover.md` | — | `c21bf8fa3b6dd4ff1949ab9f2362ac9fd3ec7095e6a0aca4b3ad5ca004aa729f` |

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
